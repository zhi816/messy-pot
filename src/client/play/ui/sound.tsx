import { MUSIC_ON } from '../../audio/index.ts';
import type { Store } from '../store.ts';
import { Button, Dialog } from './parts.tsx';

/** 兩條音量。音樂預設關，多半是邊通話邊玩 */
export function SoundRows({ store }: { store: Store }) {
  const { settings } = store.audio;
  const row = (title: string, key: 'sfx' | 'music', usual: number) => {
    const v = settings.value[key];
    return (
      <div class="volume">
        <Button
          store={store}
          kind="quiet"
          icon={v > 0 ? 'sound' : 'mute'}
          label={v > 0 ? `關掉${title}` : `打開${title}`}
          onClick={() => store.audio.set({ [key]: v > 0 ? 0 : usual })}
        />
        <span>{title}</span>
        <input
          type="range"
          min={0}
          max={1}
          step={0.05}
          value={v}
          aria-label={`${title}音量`}
          onInput={(e) => store.audio.set({ [key]: Number(e.currentTarget.value) })}
          onChange={() => store.audio.ui('tap')}
        />
      </div>
    );
  };
  return (
    <>
      {row('音效', 'sfx', 0.6)}
      {row('音樂', 'music', MUSIC_ON)}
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
