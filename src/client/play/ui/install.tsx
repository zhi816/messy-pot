import { useState } from 'preact/hooks';
import { browserLegacyCopy } from '../../platform/invite.ts';
import { closeGuide, device, guiding, installNow, oneTap } from '../install.ts';
import { homeGuide, type ShareAt } from '../model/install.ts';
import { screen } from '../screen.ts';
import type { Store } from '../store.ts';
import { Button, Icon } from './parts.tsx';

/** 每一步的示意圖：一支畫出來的手機，要按的地方用綠色圈起來、手指指著 */
const PHONE = 'M9 3h46a7 7 0 017 7v80a7 7 0 01-7 7H9a7 7 0 01-7-7V10a7 7 0 017-7z';
const SHARE = 'M0-1.5v-8M-3-6.6L0-9.6l3 3M-4.4-3.4h-1.4v9h11.6v-9H4.4';

const Finger = ({ x, y }: { x: number; y: number }) => (
  <g class="finger" transform={`translate(${x} ${y})`}>
    <circle r="8.5" />
    <path d="M-1.8 13V2.2a2 2 0 014 0V9l5 1.4q2.4.8 2 3.4l-1 6.2H-.4l-5-6q1-2.6 3.6-1z" />
  </g>
);

/** 分享在瀏覽器的哪裡 */
function PicShare({ from, top }: { from: ShareAt; top: boolean }) {
  if (from === 'bar' && top) {
    return (
      <svg viewBox="0 0 64 100" aria-hidden="true">
        <path class="case" d={PHONE} />
        <path class="shop" d="M7 26h50v64H7z" />
        <path class="bar" d="M7 12h50v14H7z" />
        <path class="line" d="M14 19h20" />
        <path class="line" d={SHARE} transform="translate(47 21.5) scale(.85)" />
        <Finger x={47} y={19} />
      </svg>
    );
  }
  if (from === 'bar') {
    return (
      <svg viewBox="0 0 64 100" aria-hidden="true">
        <path class="case" d={PHONE} />
        <path class="shop" d="M7 12h50v62H7z" />
        <path class="bar" d="M7 78h50v12H7z" />
        <path class="line" d={SHARE} transform="translate(32 86) scale(.85)" />
        <Finger x={32} y={84} />
      </svg>
    );
  }
  const left = from === 'menu';
  return (
    <svg viewBox="0 0 64 100" aria-hidden="true">
      <path class="case" d={PHONE} />
      <path class="shop" d="M7 12h50v62H7z" />
      <rect class="bar" x="7" y="79" width="50" height="11" rx="5.5" />
      <path class="line" d="M24 84.5h16" />
      {left ? (
        <path class="line" d="M11.5 82h6M11.5 84.5h6M11.5 87h4" />
      ) : (
        <path class="line dots" d="M48 84.5h.1M51 84.5h.1M54 84.5h.1" />
      )}
      <rect class="sheet" x={left ? 10 : 26} y="50" width="28" height="20" rx="4" />
      <path class="line" d={SHARE} transform={`translate(${left ? 24 : 40} 62) scale(.95)`} />
      <Finger x={left ? 14.5 : 51} y={84.5} />
    </svg>
  );
}

const PicList = () => (
  <svg viewBox="0 0 64 100" aria-hidden="true">
    <path class="case" d={PHONE} />
    <path class="shop" d="M7 12h50v30H7z" />
    <path class="sheet" d="M7 40q0-6 6-6h38q6 0 6 6v50H7z" />
    <path class="line soft" d="M13 45h24M13 55h18" />
    <rect class="pick" x="10" y="62" width="44" height="13" rx="4" />
    <path class="line" d="M15 65.5h6v6h-6zM18 67v3M16.5 68.5h3M26 68.5h20" />
    <Finger x={44} y={70} />
  </svg>
);

const PicAdd = () => (
  <svg viewBox="0 0 64 100" aria-hidden="true">
    <path class="case" d={PHONE} />
    <path class="sheet" d="M7 12h50v78H7z" />
    <rect class="pick" x="40" y="15" width="15" height="9" rx="4.5" />
    <path class="line" d="M44 19.5h7M12 19.5h5" />
    <image href="/icon-192.png" x="11" y="31" width="14" height="14" />
    <path class="line soft" d="M30 35h20M30 41h13" />
    <path class="line soft" d="M12 60h22" />
    <rect class="on" x="40" y="55.5" width="14" height="9" rx="4.5" />
    <circle class="knob" cx="49.5" cy="60" r="3.4" />
    <Finger x={48} y={20} />
  </svg>
);

const PicOpen = () => (
  <svg viewBox="0 0 64 100" aria-hidden="true">
    <path class="case" d={PHONE} />
    <path class="shop" d="M7 12h50v78H7z" />
    <g class="apps">
      {[0, 1, 2, 3, 4].map((i) => (
        <rect key={i} x={12 + (i % 3) * 15} y={20 + Math.floor(i / 3) * 17} width="10" height="10" rx="2.8" />
      ))}
    </g>
    <image href="/icon-192.png" x="39" y="34" width="16" height="16" />
    <Finger x={47} y={44} />
  </svg>
);

/** 這一頁最下面的綠色按鈕 */
const PicTap = () => (
  <svg viewBox="0 0 64 100" aria-hidden="true">
    <path class="case" d={PHONE} />
    <path class="shop" d="M7 12h50v78H7z" />
    <path class="line soft" d="M15 24h34M15 32h22" />
    <rect class="sheet" x="12" y="41" width="18" height="20" rx="4" />
    <rect class="sheet" x="34" y="41" width="18" height="20" rx="4" />
    <rect class="key" x="11" y="68" width="42" height="14" rx="5" />
    <path class="line on-key" d="M24 71.5v5.5M21.4 74.6l2.6 2.6 2.6-2.6M20.8 79.2h6.4M32 75.4h12" />
    <Finger x={44} y={76} />
  </svg>
);

/** App 內建瀏覽器的選單 → 換到真正的瀏覽器 */
const PicMove = () => (
  <svg viewBox="0 0 64 100" aria-hidden="true">
    <path class="case" d={PHONE} />
    <path class="shop" d="M7 24h50v66H7z" />
    <path class="bar" d="M7 12h50v12H7z" />
    <path class="line dots" d="M47 18h.1M50 18h.1M53 18h.1" />
    <rect class="sheet" x="18" y="30" width="36" height="26" rx="4" />
    <path class="line soft" d="M23 37h20" />
    <path class="line" d="M23 48h26" />
    <Finger x={50} y={18} />
  </svg>
);

const FROM: Record<ShareAt, string> = {
  menu: '點網址左邊的三條線，再點「分享」',
  more: '點右下角的三個點，再點「分享」',
  bar: '點「分享」：方框加往上的箭頭',
};

/**
 * 第一次來時跳一次，轉向提示那裡也能再打開。直的橫的都能看，不強制。
 * 從圖示打開是另一份空白的紀錄，所以被邀請的人要記得房號
 */
export function HomeGuide({ store }: { store: Store }) {
  const { safe, portrait, turned } = screen.value;
  const [copied, setCopied] = useState(false);
  const guide = homeGuide(device, portrait);
  if (!guiding.value || guide.how === 'none') return null;
  const code = store.code.value ?? store.platform.invite.roomFromUrl();
  const steps =
    guide.how === 'apple'
      ? [
          { pic: <PicShare from={guide.from} top={!portrait} />, text: FROM[guide.from] },
          { pic: <PicList />, text: '往下找「加入主畫面」，沒看到就先點「更多」' },
          { pic: <PicAdd />, text: '「以網頁 App 打開」不要關，按「加入」' },
          { pic: <PicOpen />, text: '以後從這個圖示打開' },
        ]
      : guide.how === 'move'
        ? [
            { pic: <PicMove />, text: `點角落的選單，選「在瀏覽器開啟」或 ${guide.to}` },
            { pic: <PicOpen />, text: `到 ${guide.to} 會再教你加到主畫面` },
          ]
        : oneTap.value
          ? [
              { pic: <PicTap />, text: '按下面的「一鍵加入」' },
              { pic: <PicOpen />, text: '以後從這個圖示打開' },
            ]
          : [
              { pic: <PicMove />, text: '點瀏覽器右上角的三個點' },
              { pic: <PicList />, text: '選「加到主畫面」或「安裝」' },
              { pic: <PicOpen />, text: '以後從這個圖示打開' },
            ];
  const copy = async () => {
    const url = code ? store.platform.invite.link(code) : `${location.origin}/`;
    const ok = await navigator.clipboard?.writeText(url).then(
      () => true,
      () => false,
    );
    setCopied(ok || browserLegacyCopy(url));
  };
  return (
    <div
      class={portrait && !turned ? 'guide tall' : 'guide'}
      role="dialog"
      aria-modal="true"
      aria-label="加到主畫面"
      style={{ padding: `${safe.top}px ${safe.right}px ${safe.bottom}px ${safe.left}px` }}
    >
      <header>
        <img src="/icon-192.png" alt="" draggable={false} />
        <div>
          <h2>{guide.how === 'move' ? `先換到 ${guide.to} 打開` : '加到主畫面，畫面才會滿版'}</h2>
          <p>
            {guide.how === 'move'
              ? '這個 App 裡的瀏覽器不能加到主畫面'
              : guide.how === 'apple'
                ? '用網頁玩，網址列會一直佔著一塊'
                : '像 App 一樣，點一下就能玩'}
          </p>
        </div>
      </header>
      {code && (
        <p class="room">
          朋友的房號 <b>{code}</b>
          <span>從圖示打開後，輸入這 4 碼就能進去</span>
        </p>
      )}
      <ol>
        {steps.map((s, i) => (
          <li key={s.text}>
            <b>{i + 1}</b>
            {s.pic}
            <p>{s.text}</p>
          </li>
        ))}
      </ol>
      <footer>
        {guide.how === 'move' && (
          <Button store={store} kind="main" onClick={() => void copy()}>
            {copied ? '複製好了' : '複製網址'}
          </Button>
        )}
        {guide.how === 'android' && oneTap.value && (
          <Button store={store} kind="main" onClick={() => void installNow()}>
            <Icon name="down" />
            一鍵加入
          </Button>
        )}
        <Button store={store} kind="soft" onClick={closeGuide}>
          先用網頁玩
        </Button>
      </footer>
    </div>
  );
}
