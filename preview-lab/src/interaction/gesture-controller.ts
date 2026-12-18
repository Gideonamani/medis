export interface GestureConfig {
  /** Maximum pointer travel (px) for a mouse press to still count as a click rather than a drag. */
  mouseMoveThresholdPx: number;
  /** Maximum pointer travel (px) for a touch press to still count as a tap rather than a drag. */
  touchMoveThresholdPx: number;
  /** Maximum time (ms) between consecutive taps/clicks in a multi-tap sequence. */
  multiTapWindowMs: number;
  /** Grace delay (ms) after a 2nd tap before committing double-tap, so a 3rd tap cancels it cleanly. */
  tripleTapGraceMs: number;
  /** Maximum distance (px) between consecutive taps in a multi-tap sequence. */
  multiTapDistancePx: number;
  /** Stationary hold duration (ms) for touch long-press context action. */
  longPressMs: number;
}

/** The viewers' double tap: a second tap within this time hides a part, or brings the last one back. */
export const DOUBLE_TAP_MS = 300;

export const DEFAULT_GESTURE_CONFIG: Readonly<GestureConfig> = Object.freeze({
  mouseMoveThresholdPx: 7,
  touchMoveThresholdPx: 14,
  multiTapWindowMs: 360,
  tripleTapGraceMs: 260,
  multiTapDistancePx: 26,
  longPressMs: 520,
});

export interface GesturePoint {
  clientX: number;
  clientY: number;
  pointerType: string;
}

export interface GestureCallbacks {
  onSingleTap?: (point: GesturePoint) => void;
  onDoubleTap?: (point: GesturePoint) => void;
  onTripleTap?: (point: GesturePoint) => void;
  onContextAction?: (point: GesturePoint) => void;
}

interface ActivePointer {
  id: number;
  pointerType: string;
  button: number;
  startX: number;
  startY: number;
  lastX: number;
  lastY: number;
  maxDist: number;
  downAt: number;
}

export interface TimerAdapter {
  setTimeout: (fn: () => void, ms: number) => number;
  clearTimeout: (id: number) => void;
  now: () => number;
}

const DEFAULT_TIMERS: TimerAdapter = {
  setTimeout: (fn, ms) => globalThis.setTimeout(fn, ms) as unknown as number,
  clearTimeout: (id) => globalThis.clearTimeout(id),
  now: () => Date.now(),
};

/**
 * Pure state-machine gesture recognizer that works identically in the browser
 * and under headless Node unit tests.
 *
 * Guarantees:
 * - Dragging, orbiting, panning, wheel zooming, or multi-touch pinching never emits a tap.
 * - Single tap fires immediately for snappy selection feedback.
 * - With an `onTripleTap` callback, double tap waits `tripleTapGraceMs` so a triple-tap ALWAYS
 *   cancels the pending action. Without one, double tap fires at once.
 * - Right-click without drag (desktop) and stationary long-press (touch) emit `onContextAction`.
 * - Pointer cancellation, window blur, or multi-touch interruption cleanly resets state.
 */
export class GestureRecognizer {
  readonly config: GestureConfig;
  private readonly callbacks: GestureCallbacks;
  private readonly timers: TimerAdapter;

  private readonly activePointers = new Map<number, ActivePointer>();
  private multiTouchActive = false;
  private wheelMovedRecentlyAt = 0;

  private longPressTimer: number | null = null;
  private longPressFired = false;

  private tapCount = 0;
  private lastTapAt = 0;
  private lastTapPoint: GesturePoint | null = null;
  private pendingDoubleTapTimer: number | null = null;

  constructor(
    callbacks: GestureCallbacks,
    config: Partial<GestureConfig> = {},
    timers: TimerAdapter = DEFAULT_TIMERS
  ) {
    this.callbacks = callbacks;
    this.config = { ...DEFAULT_GESTURE_CONFIG, ...config };
    this.timers = timers;
  }

  handlePointerDown(ev: {
    pointerId: number;
    pointerType: string;
    button: number;
    clientX: number;
    clientY: number;
  }): void {
    const now = this.timers.now();
    this.activePointers.set(ev.pointerId, {
      id: ev.pointerId,
      pointerType: ev.pointerType,
      button: ev.button,
      startX: ev.clientX,
      startY: ev.clientY,
      lastX: ev.clientX,
      lastY: ev.clientY,
      maxDist: 0,
      downAt: now,
    });

    // Multi-touch (pinch / two-finger pan): immediately cancel tap/long-press pipelines.
    if (this.activePointers.size > 1) {
      this.multiTouchActive = true;
      this.cancelLongPress();
      this.cancelPendingTapSequence();
      return;
    }

    // Touch long-press detection for mobile contextual actions.
    this.longPressFired = false;
    this.cancelLongPress();
    if (ev.pointerType === 'touch') {
      const point: GesturePoint = {
        clientX: ev.clientX,
        clientY: ev.clientY,
        pointerType: ev.pointerType,
      };
      this.longPressTimer = this.timers.setTimeout(() => {
        this.longPressTimer = null;
        const active = this.activePointers.get(ev.pointerId);
        if (
          active &&
          !this.multiTouchActive &&
          active.maxDist <= this.config.touchMoveThresholdPx
        ) {
          this.longPressFired = true;
          this.cancelPendingTapSequence();
          this.callbacks.onContextAction?.(point);
        }
      }, this.config.longPressMs);
    }
  }

  handlePointerMove(ev: {
    pointerId: number;
    clientX: number;
    clientY: number;
  }): void {
    const rec = this.activePointers.get(ev.pointerId);
    if (!rec) return;

    rec.lastX = ev.clientX;
    rec.lastY = ev.clientY;
    const dist = Math.hypot(ev.clientX - rec.startX, ev.clientY - rec.startY);
    if (dist > rec.maxDist) {
      rec.maxDist = dist;
    }

    const threshold = this.thresholdFor(rec.pointerType);
    if (rec.maxDist > threshold) {
      this.cancelLongPress();
      // If user started dragging after an earlier tap, abort multi-tap chain.
      if (this.pendingDoubleTapTimer !== null) {
        this.cancelPendingTapSequence();
      }
    }
  }

  handlePointerUp(ev: {
    pointerId: number;
    pointerType: string;
    button: number;
    clientX: number;
    clientY: number;
    timeStamp?: number;
  }): void {
    const rec = this.activePointers.get(ev.pointerId);
    this.activePointers.delete(ev.pointerId);
    this.cancelLongPress();

    if (this.multiTouchActive) {
      if (this.activePointers.size === 0) {
        this.multiTouchActive = false;
      }
      return;
    }

    if (!rec) return;

    // Update final movement distance.
    const finalDist = Math.max(
      rec.maxDist,
      Math.hypot(ev.clientX - rec.startX, ev.clientY - rec.startY)
    );
    const threshold = this.thresholdFor(rec.pointerType);
    if (finalDist > threshold) {
      this.cancelPendingTapSequence();
      return;
    }

    if (this.longPressFired) {
      this.longPressFired = false;
      return;
    }

    const now = typeof ev.timeStamp === 'number' && Number.isFinite(ev.timeStamp)
      ? ev.timeStamp
      : this.timers.now();
    // Ignore accidental tap right after wheel zoom.
    if (now - this.wheelMovedRecentlyAt < 120) {
      return;
    }

    const point: GesturePoint = {
      clientX: ev.clientX,
      clientY: ev.clientY,
      pointerType: rec.pointerType,
    };

    // Desktop right-click without drag -> contextual actions menu.
    if (rec.pointerType !== 'touch' && rec.button === 2) {
      this.cancelPendingTapSequence();
      this.callbacks.onContextAction?.(point);
      return;
    }

    // Only primary mouse button (0) or touch counts as tap/click.
    if (rec.pointerType !== 'touch' && rec.button !== 0) {
      return;
    }

    this.registerPrimaryTap(point, now);
  }

  handlePointerCancel(ev: { pointerId: number }): void {
    this.activePointers.delete(ev.pointerId);
    this.cancelLongPress();
    this.cancelPendingTapSequence();
    if (this.activePointers.size === 0) {
      this.multiTouchActive = false;
    }
  }

  handleWheel(timeStamp?: number): void {
    this.wheelMovedRecentlyAt =
      typeof timeStamp === 'number' && Number.isFinite(timeStamp)
        ? timeStamp
        : this.timers.now();
    this.cancelLongPress();
    this.cancelPendingTapSequence();
  }

  reset(): void {
    this.activePointers.clear();
    this.multiTouchActive = false;
    this.longPressFired = false;
    this.cancelLongPress();
    this.cancelPendingTapSequence();
  }

  private registerPrimaryTap(point: GesturePoint, now: number): void {
    const withinWindow =
      this.lastTapPoint !== null &&
      now - this.lastTapAt <= this.config.multiTapWindowMs &&
      Math.hypot(
        point.clientX - this.lastTapPoint.clientX,
        point.clientY - this.lastTapPoint.clientY
      ) <= this.config.multiTapDistancePx;

    if (!withinWindow) {
      this.cancelPendingDoubleTapTimer();
      this.tapCount = 1;
      this.lastTapAt = now;
      this.lastTapPoint = point;
      this.callbacks.onSingleTap?.(point);
      return;
    }

    this.tapCount += 1;
    this.lastTapAt = now;
    this.lastTapPoint = point;

    if (this.tapCount === 2 && this.callbacks.onDoubleTap && !this.callbacks.onTripleTap) {
      // Nothing to wait for: act at once.
      this.tapCount = 0;
      this.lastTapPoint = null;
      this.callbacks.onDoubleTap(point);
      return;
    }

    if (this.tapCount === 2) {
      // Defer double-tap hide until the triple-tap grace window expires.
      this.cancelPendingDoubleTapTimer();
      this.pendingDoubleTapTimer = this.timers.setTimeout(() => {
        this.pendingDoubleTapTimer = null;
        this.tapCount = 0;
        this.lastTapPoint = null;
        this.callbacks.onDoubleTap?.(point);
      }, this.config.tripleTapGraceMs);
      return;
    }

    if (this.tapCount >= 3) {
      // Cancel pending double-tap so hiding NEVER fires on triple-click/tap!
      this.cancelPendingDoubleTapTimer();
      this.tapCount = 0;
      this.lastTapPoint = null;
      this.callbacks.onTripleTap?.(point);
    }
  }

  private thresholdFor(pointerType: string): number {
    return pointerType === 'touch'
      ? this.config.touchMoveThresholdPx
      : this.config.mouseMoveThresholdPx;
  }

  private cancelLongPress(): void {
    if (this.longPressTimer !== null) {
      this.timers.clearTimeout(this.longPressTimer);
      this.longPressTimer = null;
    }
  }

  private cancelPendingDoubleTapTimer(): void {
    if (this.pendingDoubleTapTimer !== null) {
      this.timers.clearTimeout(this.pendingDoubleTapTimer);
      this.pendingDoubleTapTimer = null;
    }
  }

  private cancelPendingTapSequence(): void {
    this.cancelPendingDoubleTapTimer();
    this.tapCount = 0;
    this.lastTapPoint = null;
  }
}

/**
 * Attaches a `GestureRecognizer` to a canvas DOM element while suppressing
 * native context menus and browser touch callouts inside the viewport.
 */
export function attachCanvasGestures(
  canvas: HTMLElement,
  callbacks: GestureCallbacks,
  config: Partial<GestureConfig> = {}
): { recognizer: GestureRecognizer; dispose: () => void } {
  const recognizer = new GestureRecognizer(callbacks, config);

  const onDown = (e: PointerEvent) => recognizer.handlePointerDown(e);
  const onMove = (e: PointerEvent) => recognizer.handlePointerMove(e);
  const onUp = (e: PointerEvent) => recognizer.handlePointerUp(e);
  const onCancel = (e: PointerEvent) => recognizer.handlePointerCancel(e);
  const onWheel = (e: WheelEvent) => recognizer.handleWheel(e.timeStamp);
  const onContextMenu = (e: MouseEvent) => {
    e.preventDefault();
  };
  const onBlur = () => recognizer.reset();

  canvas.addEventListener('pointerdown', onDown, { passive: true });
  window.addEventListener('pointermove', onMove, { passive: true });
  window.addEventListener('pointerup', onUp, { passive: true });
  window.addEventListener('pointercancel', onCancel, { passive: true });
  canvas.addEventListener('wheel', onWheel, { passive: true });
  canvas.addEventListener('contextmenu', onContextMenu);
  window.addEventListener('blur', onBlur);

  return {
    recognizer,
    dispose: () => {
      recognizer.reset();
      canvas.removeEventListener('pointerdown', onDown);
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerup', onUp);
      window.removeEventListener('pointercancel', onCancel);
      canvas.removeEventListener('wheel', onWheel);
      canvas.removeEventListener('contextmenu', onContextMenu);
      window.removeEventListener('blur', onBlur);
    },
  };
}
