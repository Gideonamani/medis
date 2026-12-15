/** What the reader is working with, so help can open on it. */
export type InputKind = 'touch' | 'mouse' | 'touchpad';

interface WheelLike {
  deltaX: number;
  deltaY: number;
  deltaMode: number;
  shiftKey: boolean;
}

/**
 * The first event of a scroll: a mouse wheel moves in big upright steps, a touchpad starts gently
 * and can go sideways. Browsers do not say which it was, so this is a good guess.
 */
export function wheelKind(event: WheelLike): 'mouse' | 'touchpad' {
  if (event.deltaMode !== 0 || event.shiftKey) return 'mouse';
  return event.deltaX !== 0 || Math.abs(event.deltaY) < 40 ? 'touchpad' : 'mouse';
}

/** Gap that ends one scroll and starts the next. */
const SCROLL_GAP_MS = 250;

export class InputTracker {
  private kind: InputKind | null = null;
  private lastWheel = -Infinity;

  press(pointerType: string): void {
    if (pointerType !== 'mouse') this.kind = 'touch';
    // A touchpad's clicks look like a mouse's, so they do not overrule its scrolling.
    else if (this.kind !== 'touchpad') this.kind = 'mouse';
  }

  wheel(event: WheelLike & { timeStamp: number }): void {
    // A swipe speeds up as it goes, so only its start tells the two apart.
    if (event.timeStamp - this.lastWheel > SCROLL_GAP_MS) this.kind = wheelKind(event);
    this.lastWheel = event.timeStamp;
  }

  /** The kind used last, or what the device is mainly for if nothing has been used yet. */
  current(coarsePointer: boolean): InputKind {
    return this.kind ?? (coarsePointer ? 'touch' : 'mouse');
  }
}

export const inputTracker = new InputTracker();

export function watchInput(): void {
  window.addEventListener('pointerdown', (event) => inputTracker.press(event.pointerType), true);
  window.addEventListener('wheel', (event) => inputTracker.wheel(event), { capture: true, passive: true });
}
