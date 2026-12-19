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
  play.textContent = playing ? 'Pause' : 'Play';
}

export function nextPingState(presenting: boolean, pinging: boolean, action: 'ping' | 'present') {
  return presenting && action === 'ping' && !pinging;
}
