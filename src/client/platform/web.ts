import { batch, signal } from '@preact/signals';
import { normalizeRoomCode } from '../../shared/codes.ts';
import { parseLogin } from '../../shared/login.ts';
import { parseLook } from '../../shared/look.ts';
import { parseName } from '../../shared/name.ts';
import type { LevelRecord, Platform, Profile, SignInAnswer, SignInResult } from '../contract.ts';
import { browserPage, browserTimers, type Page, type Timers } from '../net/env.ts';
import { apiOrigin } from '../net/origin.ts';
import { type Api, type ApiResult, createApi } from './api.ts';
import { browserLegacyCopy, createInvite, type InviteParts } from './invite.ts';
import {
  browserBytes,
  DEFAULT_NAME,
  freshGuest,
  loadProfile,
  parseProfile,
  type RandomBytes,
  saveProfile,
} from './profile.ts';
import { mergeRecords, parseRecords } from './records.ts';
import { readJson, type Store, safeStore } from './storage.ts';

export interface WebParts {
  store: Store;
  bytes: RandomBytes;
  api: Api;
  timers: Timers;
  page: Page;
  invite: InviteParts;
}

/**
 * 一次同步的結果。again：途中又有新的改動；retry：離線或忙線，晚點再試；
 * stop：內容有問題，重試也不會變好。
 */
type Outcome = 'ok' | 'again' | 'retry' | 'stop';
type Records = ReadonlyMap<string, LevelRecord>;

/** 背景同步的重試間隔；用完後停在最後一個，網路恢復時會立刻再試 */
const RETRY_MS = [2000, 5000, 15_000, 60_000];
/** 連續調整外觀時，停手這麼久才上傳一次。挑造型常常一秒多按一下，太短就變成每按必傳 */
export const SETTLE_MS = 3000;

const browserParts = (): WebParts => ({
  store: safeStore(() => localStorage),
  bytes: browserBytes,
  api: createApi(apiOrigin, (...args) => fetch(...args)),
  timers: browserTimers,
  page: browserPage,
  invite: {
    location: () => location,
    replaceUrl: (url) => history.replaceState(history.state, '', url),
    navigator: () => navigator,
    legacyCopy: browserLegacyCopy,
  },
});

/**
 * 網頁版的平台實作（ADR-0007）。原則是本機優先：身分、暱稱、星數都先讀寫本機，
 * 馬上就能用；和伺服器的同步在背景進行，失敗就晚點再試，不擋畫面。
 * 沒有登入 ID 的訪客也會在背景登記，成績才有地方存。
 */
export function createWebPlatform(overrides: Partial<WebParts> = {}): Platform {
  const { store, bytes, api, timers, page, invite } = { ...browserParts(), ...overrides };

  const saved = loadProfile(store, bytes);
  const profile = signal<Profile>(saved.profile);
  const named = signal(saved.named);
  const records = signal<Records>(mergeRecords(new Map(), parseRecords(readJson(store, 'records'))));
  const login = signal<string | null>(parseLogin(store.get('login')));
  let dirty = saved.dirty;
  let own = saved.own === true;
  let failures = 0;
  let timer: unknown = null;
  let syncing: Promise<Outcome> | null = null;
  /** 登入進行中。這時送出的登記若晚一步才到，會把那個登入 ID 的暱稱改成訪客的，所以同步先等它 */
  let signing: Promise<SignInResult> | null = null;
  /** 換過一次身分還是被拒絕，問題就不在身分，不要一直換 */
  let recovered = false;
  /** 已登入時想換另一個 ID，用來登入的新訪客；登入成功前不動目前的身分 */
  let spare: Profile | null = null;

  // ───────── 本機狀態 ─────────

  const persist = () => saveProfile(store, { profile: profile.peek(), named: named.peek(), dirty, own });

  const setRecords = (next: Records) => {
    if (next === records.peek()) return;
    records.value = next;
    store.set('records', JSON.stringify([...next.values()]));
  };
  const setLogin = (value: unknown) => {
    login.value = parseLogin(value);
    store.set('login', login.peek() ?? '');
  };

  /**
   * 建了 ID 卻沒取過暱稱：拿 ID 當暱稱，朋友在房間裡才認得出來。
   * 自己打的名字永遠不動，就算剛好打了預設的那個。
   */
  const nameAfterLogin = () => {
    const id = login.peek();
    const mine = profile.peek();
    const name = id && !own && mine.name === DEFAULT_NAME ? parseName(id) : null;
    if (!name) return;
    profile.value = { ...mine, name };
    named.value = true;
    dirty = true;
  };

  /** 換成全新的訪客，名字與外觀留著；借 ID 來用的暱稱跟著那個 ID 走，不留 */
  const reset = () => {
    const { name: old, look } = profile.peek();
    const borrowed = !own && old === login.peek();
    const name = borrowed ? DEFAULT_NAME : old;
    batch(() => {
      if (borrowed) named.value = false;
      profile.value = freshGuest(bytes, name, look);
      setRecords(new Map());
      setLogin(null);
    });
    dirty = true;
    persist();
  };

  // ───────── 背景同步 ─────────

  const register = (who: Profile): Promise<ApiResult> =>
    api('PUT', '/api/me', who, { name: who.name, look: who.look });

  /** 來回一次：有改動就上傳，沒有就下載 */
  const exchange = async (): Promise<Outcome> => {
    const mine = profile.peek();
    const sending = dirty;
    let res = await (sending ? register(mine) : api('GET', '/api/me', mine));
    // 伺服器不認得我（資料庫重建過）：重新登記
    if (!sending && !res.ok && res.status === 401) res = await register(mine);
    // 等待期間換成了另一個身分：這份回應是別人的
    if (profile.peek().id !== mine.id) return dirty ? 'again' : 'ok';
    if (!res.ok) {
      if (res.status === 401 && !recovered) {
        // 登記也被拒絕：這個 ID 是別把鑰匙的，永遠不會好。換一個新的才能繼續玩
        recovered = true;
        reset();
        return 'again';
      }
      return res.status >= 400 && res.status < 500 && res.status !== 429 ? 'stop' : 'retry';
    }
    const { body } = res;
    batch(() => {
      setLogin(body.login);
      setRecords(mergeRecords(records.peek(), parseRecords(body.records)));
      const untouched = profile.peek() === mine;
      if (sending && untouched) dirty = false;
      else if (!dirty && untouched) {
        // 別台裝置改過暱稱或外觀
        const name = parseName(body.name) ?? mine.name;
        const look = parseLook(body.look);
        if (name !== mine.name || JSON.stringify(look) !== JSON.stringify(mine.look)) {
          if (name !== mine.name) own = false;
          profile.value = { ...mine, name, look };
        }
      }
      nameAfterLogin();
    });
    persist();
    return dirty ? 'again' : 'ok';
  };

  const later = (ms: number) => {
    timers.clear(timer);
    timer = timers.set(() => void sync(), ms);
  };

  const sync = (): Promise<Outcome> => {
    timers.clear(timer);
    if (signing) return signing.then(sync);
    syncing ??= exchange().then((outcome) => {
      syncing = null;
      if (outcome === 'retry') {
        const wait = RETRY_MS[Math.min(failures++, RETRY_MS.length - 1)]!;
        later(wait * (0.8 + timers.random() * 0.4));
      } else {
        failures = 0;
        if (outcome === 'again') later(SETTLE_MS);
      }
      return outcome;
    });
    return syncing;
  };

  // ───────── 登入 ID ─────────

  const signIn = async (wanted: string, answer?: SignInAnswer): Promise<SignInResult> => {
    let who = profile.peek();
    const sure = answer === 'mine' ? { mine: true } : answer === 'new' ? { create: true } : {};
    // 每一步都可能要先補一件事（換新訪客、登記），補完再試
    for (let step = 0; step < 4; step++) {
      const res = await api('POST', '/api/login', who, { login: wanted, ...sure });
      if (res.ok) return adopt(res.body, who) ? 'ok' : 'offline';
      if (res.status === 400) return 'invalid';
      if (res.status === 429) return 'rate-limit';
      if (res.status === 409 && res.error === 'new') return { ask: 'new' };
      if (res.status === 409 && res.error === 'taken') {
        const { stars, login: shown } = res.body ?? {};
        return {
          ask: 'mine',
          login: parseLogin(shown) ?? wanted,
          stars: typeof stars === 'number' ? stars : 0,
        };
      }
      if (res.status === 409 && res.error === 'signed-in') {
        // 目前的身分已經有登入 ID：用新訪客去登入。成功才換過去，問「這是你嗎？」時按取消就什麼都沒變
        if (who === spare) return 'offline';
        spare ??= freshGuest(bytes, who.name, who.look);
        who = spare;
      } else if (res.status === 401) {
        const done = await register(who);
        if (!done.ok && done.status === 401 && who !== spare && !recovered) {
          recovered = true;
          reset();
          who = profile.peek();
        } else if (!done.ok) return done.status === 429 ? 'rate-limit' : 'offline';
      } else return 'offline';
    }
    return 'offline';
  };

  /** 換成伺服器回的身分。who = 用哪個身分登入的 */
  const adopt = (body: Record<string, unknown>, who: Profile): boolean => {
    const next = parseProfile(body);
    if (!next) return false;
    const now = profile.peek();
    // 訪客的紀錄跟著走；從另一個登入 ID 換過來的，紀錄屬於那個 ID，不能帶過去
    const carry = next.id === now.id || (who.id === now.id && login.peek() === null);
    const kept: Records = carry ? records.peek() : new Map();
    // 同一個身分只是取了 ID：剛改的名字可能還沒上傳，以本機為準
    const unsent = dirty && next.id === now.id;
    timers.clear(timer);
    batch(() => {
      profile.value = unsent ? { ...next, name: now.name, look: now.look } : next;
      named.value = true;
      setLogin(body.login);
      setRecords(mergeRecords(kept, parseRecords(body.records)));
      dirty = unsent;
      if (!unsent) own = false;
      nameAfterLogin();
    });
    spare = null;
    persist();
    return true;
  };

  // 以前建的 ID 沒有順便改暱稱，開起來就補上
  batch(nameAfterLogin);
  if (dirty) persist();
  void sync();
  page.listen((e) => {
    if ((e === 'online' || e === 'visible') && (dirty || failures > 0)) void sync();
  });

  return {
    identity: {
      profile,
      named,
      update(patch) {
        const old = profile.peek();
        const name = patch.name === undefined ? null : parseName(patch.name);
        const look = patch.look === undefined ? old.look : parseLook(patch.look);
        batch(() => {
          profile.value = { ...old, name: name ?? old.name, look };
          if (name) named.value = true;
        });
        if (name) own = true;
        dirty = true;
        persist();
        later(SETTLE_MS);
      },
    },

    saves: {
      records,
      login,
      async refresh() {
        // 正在進行的那次可能是在這局結束前送出的，等它完再抓一次
        if (syncing) await syncing;
        await sync();
      },
      async signIn(input, answer) {
        const wanted = parseLogin(input);
        if (!wanted) return 'invalid';
        while (syncing || signing) await (syncing ?? signing);
        signing = signIn(wanted, answer);
        try {
          return await signing;
        } finally {
          signing = null;
          if (dirty) later(SETTLE_MS);
        }
      },
      signOut() {
        spare = null;
        reset();
        later(0);
      },
    },

    rooms: {
      async create() {
        const res = await api('POST', '/api/rooms', profile.peek());
        const room = res.ok && typeof res.body.code === 'string' ? normalizeRoomCode(res.body.code) : null;
        if (room) return { ok: true, code: room };
        return { ok: false, why: !res.ok && res.status === 429 ? 'rate-limit' : 'offline' };
      },
    },

    invite: createInvite(invite),
  };
}
