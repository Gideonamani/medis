// Dragging a sheet's handle to change its height.

export interface ResizeLimits {
  min: number;
  max: () => number;
  /** The height a tap on the handle opens it to. */
  tall: () => number;
}

/** The height after a drag: the handle moving up makes the sheet taller. */
export function dragHeight(startHeight: number, startY: number, y: number, min: number, max: number): number {
  return Math.round(Math.max(min, Math.min(max, startHeight + (startY - y))));
}

/** A tap that did not drag: short sheets open tall, and tall ones come back to their usual height. */
export function tappedHeight(current: number, tall: number): number | null {
  return current >= tall * 0.95 ? null : tall;
}

/** Keeps a drag on its handle when the pointer leaves it. A pointer that has just ended cannot be captured: that is no reason to stop. */
export function capturePointer(element: Element, id: number): void {
  try {
    element.setPointerCapture(id);
  } catch {
    /* the drag still follows the pointer through the page */
  }
}

export class ResizeDrag {
  private readonly element: HTMLElement;
  private readonly limits: ResizeLimits;
  private startY = 0;
  private startHeight = 0;
  private moved = false;
  private id = -1;

  constructor(element: HTMLElement, limits: ResizeLimits) {
    this.element = element;
    this.limits = limits;
  }

  begin(event: PointerEvent): void {
    this.startY = event.clientY;
    this.startHeight = this.element.getBoundingClientRect().height;
    this.moved = false;
    this.id = event.pointerId;
  }

  move(event: PointerEvent): void {
    if (event.pointerId !== this.id) return;
    if (!this.moved && Math.abs(event.clientY - this.startY) < 4) return;
    this.moved = true;
    // A sheet that opened taller than the usual limit is never made shorter by being pulled up.
    const max = Math.max(this.limits.max(), this.startHeight);
    this.set(dragHeight(this.startHeight, this.startY, event.clientY, Math.min(this.limits.min, this.startHeight), max));
  }

  /** Ends the drag. Returns the height now set, or null where the sheet is back to its usual height. */
  finish(event: PointerEvent): number | null {
    if (event.pointerId !== this.id) return this.current();
    this.id = -1;
    if (this.moved) return this.current();
    const next = tappedHeight(this.startHeight, Math.max(this.limits.tall(), this.startHeight));
    if (next === null) {
      this.element.style.height = '';
      this.element.style.maxHeight = '';
      return null;
    }
    this.set(next);
    return next;
  }

  private current(): number | null {
    return this.element.style.height ? Math.round(this.element.getBoundingClientRect().height) : null;
  }

  private set(height: number): void {
    this.element.style.height = `${height}px`;
    this.element.style.maxHeight = 'none';
  }
}

/**
 * Limits that suit a phone held upright: some model always shows above the sheet. `leave` is the strip
 * of screen kept clear: lists keep more of the model in view than a sheet of settings does.
 */
export function phoneLimits(leave = 140, min = 200): ResizeLimits {
  return {
    min,
    max: () => Math.min(window.innerHeight * 0.92, window.innerHeight - leave),
    tall: () => Math.min(window.innerHeight * 0.85, window.innerHeight - leave - 20),
  };
}
