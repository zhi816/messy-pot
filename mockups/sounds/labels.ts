import type { SfxName } from '../../src/client/audio/sfx.ts';

export type SoundGroupId = 'guest' | 'kitchen' | 'station' | 'checkout' | 'level' | 'menu';

export interface SoundGroupDef {
  id: SoundGroupId;
  title: string;
  desc: string;
}

export interface SoundMeta {
  group: SoundGroupId;
  label: string;
  when: string;
}

export const SOUND_GROUPS: readonly SoundGroupDef[] = [
  { id: 'guest', title: '客人', desc: '客人進門、講話、點單與離開' },
  { id: 'kitchen', title: '廚房', desc: '拿放、切菜、沾粉、裝盤、洗碗與動作回饋' },
  { id: 'station', title: '設備', desc: '烹煮、煮好、快燒焦、飲料機、冰淇淋櫃與自助餐檯' },
  { id: 'checkout', title: '結帳', desc: '點餐、出餐、小費、指名與收錢' },
  { id: 'level', title: '關卡', desc: '倒數、開工、半場、最後 30 秒與結算' },
  { id: 'menu', title: '選單', desc: '按鈕、進出房、準備與表情' },
] as const;

export const SOUND_LABELS: Record<SfxName, SoundMeta> = {
  // 客人
  door: { group: 'guest', label: '推門進來', when: '門打開、新客人開始走進來' },
  chatter: { group: 'guest', label: '客人講話', when: '門聲後 0.18 秒的嘰哩咕嚕聲（可下方換客人）' },
  order: { group: 'guest', label: '亮出訂單', when: '客人入座或到櫃檯顯示訂單' },
  pick: { group: 'guest', label: '客人夾菜', when: '自助餐客人自己從餐檯夾菜（保持很小聲）' },
  miss: { group: 'guest', label: '客人氣走', when: '等不到而離開並扣分' },
  impatient: { group: 'guest', label: '客人快離開', when: '耐心進入低點紅區時提醒一次（避開快燒焦）' },
  leave: {
    group: 'guest',
    label: '客人出門關門',
    when: '客人付完錢走出門，或隊友斷線多出的客人離開（輕輕關門聲）',
  },

  // 廚房
  take: { group: 'kitchen', label: '拿起', when: '拿起食材、器具或從檯面拿飲料／冰淇淋' },
  put: { group: 'kitchen', label: '放下', when: '把物品放到檯面或桌面' },
  step: { group: 'kitchen', label: '走路腳步', when: '自己角色移動時的極輕腳步聲（只聽自己的，左右腳交替）' },
  chop: { group: 'kitchen', label: '切菜（單下）', when: '切菜進行中重複觸發的一下音效' },
  cut: { group: 'kitchen', label: '切好', when: '一份食材切完' },
  bread: { group: 'kitchen', label: '沾粉', when: '雞腿／蝦子在沾粉碗沾粉完成' },
  plate: { group: 'kitchen', label: '裝盤', when: '把部分食材放進容器' },
  dish: { group: 'kitchen', label: '湊成一道菜', when: '食材剛好湊成完整一道菜' },
  washed: { group: 'kitchen', label: '洗好盤子', when: '髒盤子洗乾淨' },
  trash: { group: 'kitchen', label: '丟垃圾', when: '把東西丟進垃圾桶' },
  nope: { group: 'kitchen', label: '不能做', when: '拿錯、沒空位、還沒開放或材料不足' },

  // 設備
  cook: { group: 'station', label: '開始煮（平底鍋）', when: '食材放進平底鍋、炒鍋、湯鍋或舊飲料機' },
  cookOven: { group: 'station', label: '烤爐開始烤', when: '披薩放進烤爐開始烘烤' },
  cookFryer: { group: 'station', label: '炸鍋下油鍋', when: '食材放進炸鍋開始油炸' },
  cooked: { group: 'station', label: '煮好（平底鍋）', when: '平底鍋、炒鍋或湯鍋烹煮進度滿' },
  cookedOven: { group: 'station', label: '烤爐烤好', when: '披薩烤爐烘烤完成出爐' },
  cookedFryer: { group: 'station', label: '炸鍋炸好', when: '炸鍋油炸完成起鍋' },
  warn: { group: 'station', label: '快燒焦', when: '煮好後進入燒焦倒數警告' },
  burnt: { group: 'station', label: '燒焦', when: '食物燒焦並扣分' },
  fire: { group: 'station', label: '著火', when: '爐子起火' },
  out: { group: 'station', label: '滅火', when: '火焰被滅掉' },
  drink: { group: 'station', label: '飲料機', when: '從飲料機取得可樂等飲料' },
  iceCream: { group: 'station', label: '冰淇淋櫃', when: '從冰淇淋櫃取得冰淇淋' },
  pizzaBox: { group: 'station', label: '包披薩盒', when: '把烤好的披薩裝進外帶披薩盒' },
  stock: { group: 'station', label: '自助餐補菜', when: '把做好的菜補上自助餐檯' },

  // 結帳
  ask: { group: 'checkout', label: '桌邊點餐', when: '走到桌邊幫客人點好餐' },
  serveGreen: { group: 'checkout', label: '出餐（綠區）', when: '客人耐心充足時完成出餐' },
  serveYellow: { group: 'checkout', label: '出餐（黃區）', when: '客人耐心普通時完成出餐' },
  serveRed: { group: 'checkout', label: '出餐（紅區）', when: '客人快沒耐心時完成出餐' },
  tip: { group: 'checkout', label: '收小費', when: '收到桌上小費，或同單先上其中一道菜' },
  call: { group: 'checkout', label: '指名結帳', when: '客人指定某位玩家去收錢（雙響鈴）' },
  collect: { group: 'checkout', label: '結帳收錢', when: '被指名的人收完錢' },

  // 關卡
  count: { group: 'level', label: '倒數', when: '開局 3、2、1' },
  go: { group: 'level', label: '開工', when: '倒數結束開始營業' },
  half: { group: 'level', label: '半場換菜', when: '關卡一半換菜單或開新區' },
  rush: { group: 'level', label: '最後 30 秒', when: '進入衝刺階段並加速音樂' },
  end: { group: 'level', label: '時間到', when: '關卡結束' },
  star: { group: 'level', label: '亮星星', when: '結算畫面逐顆點亮星星' },
  record: { group: 'level', label: '新紀錄', when: '破個人最佳星數或分數' },

  // 選單
  tap: { group: 'menu', label: '按鈕', when: '點選一般選單按鈕' },
  back: { group: 'menu', label: '返回', when: '點選返回或關閉' },
  ready: { group: 'menu', label: '準備就緒', when: '在大廳按準備' },
  join: { group: 'menu', label: '朋友進房', when: '有人加入房間' },
  gone: { group: 'menu', label: '朋友離房', when: '有人離開房間' },
  emote: { group: 'menu', label: '表情', when: '玩家送出表情符號' },
};
