import { MUSIC_ON } from '../../audio/index.ts';
import type { Store } from '../store.ts';
import { Button, Dialog, Icon } from './parts.tsx';

/** 音樂開關：首頁、大廳、暫停都看得到，按一下就開或關。開著是綠底音符，關著是劃掉的音符 */
export function MusicSwitch({ store }: { store: Store }) {
  const on = store.audio.settings.value.music > 0;
  return (
    <Button
      store={store}
      kind={on ? 'main' : 'soft'}
      class="tune"
      label={on ? '關掉音樂' : '打開音樂'}
      onClick={() => store.audio.set({ music: on ? 0 : MUSIC_ON })}
    >
      <Icon name={on ? 'music' : 'musicOff'} />
      <small>音樂</small>
    </Button>
  );
}

/** 兩條音量。預設都開著；多半是邊通話邊玩，所以隨時關得掉 */
export function SoundRows({ store }: { store: Store }) {
  const { settings } = store.audio;
  const { sfx, music } = settings.value;
  const slider = (title: string, key: 'sfx' | 'music') => (
    <input
      type="range"
      min={0}
      max={1}
      step={0.05}
      value={settings.value[key]}
      aria-label={`${title}音量`}
      onInput={(e) => store.audio.set({ [key]: Number(e.currentTarget.value) })}
      onChange={() => store.audio.ui('tap')}
    />
  );
  return (
    <>
      <div class="volume">
        <Button
          store={store}
          kind="quiet"
          icon={sfx > 0 ? 'sound' : 'mute'}
          label={sfx > 0 ? '關掉音效' : '打開音效'}
          onClick={() => store.audio.set({ sfx: sfx > 0 ? 0 : 0.6 })}
        />
        <span>音效</span>
        {slider('音效', 'sfx')}
      </div>
      <div class="volume">
        <MusicSwitch store={store} />
        <span>{music > 0 ? '開著' : '關著'}</span>
        {slider('音樂', 'music')}
      </div>
    </>
  );
}

export function Sound({ store }: { store: Store }) {
  const close = () => {
    store.sheet.value = null;
  };
  return (
    <Dialog title="聲音" onClose={close}>
      <SoundRows store={store} />
      <div class="row">
        <Button store={store} kind="main" onClick={close}>
          好
        </Button>
      </div>
    </Dialog>
  );
}
