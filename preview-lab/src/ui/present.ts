import { icons } from './icons.ts';

/** One dock button: its icon, its name, and the key that does the same. Upright phones show the icon alone. */
export function dockButtonMarkup(icon: string, label: string, key = ''): string {
  const hint = key ? `<kbd class="v-dock-key" aria-hidden="true">${key}</kbd>` : '';
  return `${icon}<span class="v-dock-label">${label}</span>${hint}`;
}

export function playButtonMarkup(playing: boolean): string {
  return dockButtonMarkup(playing ? icons.pause(24) : icons.play(24), playing ? 'Pause' : 'Play', 'Space');
}

/** Keep keyboard activation of focused controls native, including Space on buttons. */
export function presentShortcut(event: KeyboardEvent, presenting: boolean, hasClip: boolean) {
  const target = event.target as HTMLElement | null;
  if (event.defaultPrevented || event.isComposing || event.ctrlKey || event.altKey || event.metaKey
      || target?.isContentEditable || target?.matches?.('input, textarea, select')) return null;
  if (presenting && event.key.toLowerCase() === 'q') return event.repeat ? 'ignore' : 'qr';
  if (presenting && event.key.toLowerCase() === 'l') return event.repeat ? 'ignore' : 'ping';
  if (event.key.toLowerCase() === 'p' || (presenting && event.key === 'Escape')) {
    return event.repeat ? 'ignore' : 'present';
  }
  if (presenting && event.key === ' ' && hasClip && !target?.closest?.('button, a, [role="button"]')) {
    return event.repeat ? 'ignore' : 'play';
  }
  return null;
}

export function syncPresentDock(root: HTMLElement, presenting: boolean, hasClip: boolean, playing: boolean) {
  root.dataset.present = String(presenting);
  const dock = root.querySelector<HTMLElement>('[data-present-dock]')!;
  dock.hidden = !presenting;
  const play = dock.querySelector<HTMLButtonElement>('[data-act="play"]')!;
  play.hidden = !hasClip;
  if (play.dataset.playing !== String(playing)) {
    play.dataset.playing = String(playing);
    play.innerHTML = playButtonMarkup(playing);
  }
}

/**
 * What Present asks of the browser's full screen. Starting takes it unless the page already has it.
 * Stopping gives it back only when Present was the one that took it, so a full screen the viewer
 * entered on its own is left as it was.
 */
export function presentFullscreenAction(
  presenting: boolean,
  inFullscreen: boolean,
  presentTookIt: boolean
): 'enter' | 'exit' | 'none' {
  if (presenting) return inFullscreen ? 'none' : 'enter';
  return presentTookIt && inFullscreen ? 'exit' : 'none';
}

export function nextPingState(presenting: boolean, pinging: boolean, action: 'ping' | 'present') {
  return presenting && action === 'ping' && !pinging;
}
