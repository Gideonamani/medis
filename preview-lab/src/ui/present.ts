/** Keep keyboard activation of focused controls native, including Space on buttons. */
export function presentShortcut(event: KeyboardEvent, presenting: boolean, hasClip: boolean) {
  const target = event.target as HTMLElement | null;
  if (event.defaultPrevented || event.isComposing || event.ctrlKey || event.altKey || event.metaKey
      || target?.isContentEditable || target?.matches?.('input, textarea, select')) return null;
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
