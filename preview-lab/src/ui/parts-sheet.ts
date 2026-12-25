import { capturePointer, dragHeight } from './resize-drag.ts';
import { reduceMotion } from './preferences.ts';

/** One row, half the drawing's height, or all of it. A phone on its side has no half: the table stands beside the drawing. */
export type SheetStop = 'row' | 'half' | 'full';

export interface SheetSpace {
  /** Height of the space the drawing, the table and the explode bar share. */
  stage: number;
  /** Height of the explode bar. */
  explode: number;
  /** The table is a column on the right instead of a sheet at the bottom. */
  side: boolean;
  /** Width of that column. */
  column: number;
}

/** The handle and one row, on an upright phone. */
const ROW_HEIGHT = 81;

/** Heights the sheet rests at, lowest first. On its side a phone's closed row is level with the explode bar. */
export function sheetStops({ stage, explode, side }: SheetSpace): { stop: SheetStop; height: number }[] {
  if (side) return [{ stop: 'row', height: explode }, { stop: 'full', height: Math.max(explode, stage) }];
  const full = Math.max(ROW_HEIGHT, stage);
  return [
    { stop: 'row', height: ROW_HEIGHT },
    { stop: 'half', height: Math.min(full, Math.max(ROW_HEIGHT, Math.round(stage * 0.5))) },
    { stop: 'full', height: full },
  ];
}

/** Where a released sheet comes to rest: the nearest stop to where its speed (px/ms, up is positive) carries it. */
export function restingStop(space: SheetSpace, height: number, speed = 0): SheetStop {
  const reach = height + speed * 160;
  return sheetStops(space).reduce((a, b) => (Math.abs(b.height - reach) < Math.abs(a.height - reach) ? b : a)).stop;
}

/**
 * What a sheet of this height leaves for the drawing. Past half height an upright sheet slides over the drawing
 * and the explode bar rather than squeezing them to nothing.
 */
export function sheetLayout(space: SheetSpace, height: number): { bottom: number; stageBottom: number; stageRight: number } {
  const stops = sheetStops(space);
  const full = stops[stops.length - 1].height;
  const share = (from: number) => (full > from ? Math.max(0, Math.min(1, (height - from) / (full - from))) : 0);
  if (space.side) {
    return { bottom: 0, stageBottom: space.explode, stageRight: Math.round(space.column * share(stops[0].height)) };
  }
  const half = stops[1].height;
  return {
    bottom: Math.round(space.explode * (1 - share(half))),
    stageBottom: Math.round(Math.min(height, half) + space.explode),
    stageRight: 0,
  };
}

export const isNarrow = () => window.matchMedia('(max-width: 960px)').matches;
const isSideways = () => window.matchMedia('(max-width: 960px) and (orientation: landscape) and (max-height: 520px)').matches;

/** The parts table on a phone: a sheet the reader pulls up over the drawing by its top row. */
export class PartsSheet {
  private readonly shell: HTMLElement;
  private readonly stage: HTMLElement;
  private readonly pane: HTMLElement;
  private readonly grip: HTMLElement;
  private readonly explodeBar: HTMLElement;
  private readonly onRest: (stop: SheetStop) => void;
  private readonly observer: ResizeObserver;
  private readonly listeners = new AbortController();
  private height = 0;
  private current: SheetStop = 'row';
  private frame = 0;
  private drag: { id: number; y: number; from: number; lastY: number; lastTime: number; speed: number; moved: boolean } | null = null;
  /** The click that follows a drag is not a tap. */
  private swallowClick = false;

  constructor(shell: HTMLElement, onRest: (stop: SheetStop) => void) {
    this.shell = shell;
    this.onRest = onRest;
    this.stage = shell.querySelector<HTMLElement>('.ipc-split')!;
    this.pane = shell.querySelector<HTMLElement>('.ipc-table-pane')!;
    this.grip = shell.querySelector<HTMLElement>('.ipc-sheet-grip')!;
    this.explodeBar = shell.querySelector<HTMLElement>('.ipc-bottom')!;
    this.observer = new ResizeObserver(() => this.settle());
    this.observer.observe(this.stage);
    this.observer.observe(this.explodeBar);

    const { signal } = this.listeners;
    this.grip.addEventListener('pointerdown', (event) => this.begin(event), { signal });
    this.grip.addEventListener('pointermove', (event) => this.move(event), { signal });
    for (const type of ['pointerup', 'pointercancel'] as const) {
      this.grip.addEventListener(type, (event) => this.end(event), { signal });
    }
    this.grip.addEventListener('click', (event) => {
      if (!this.swallowClick) return;
      this.swallowClick = false;
      event.stopPropagation();
      event.preventDefault();
    }, { signal, capture: true });
    const handle = this.grip.querySelector<HTMLElement>('.ipc-sheet-handle')!;
    handle.addEventListener('click', () => this.go(this.current === 'row' ? 'half' : 'row'), { signal });
    handle.addEventListener('keydown', (event) => {
      const by = { ArrowUp: 1, ArrowDown: -1 }[event.key];
      if (!by) return;
      event.preventDefault();
      const stops = sheetStops(this.space());
      const next = stops[stops.findIndex((s) => s.stop === this.current) + by];
      if (next) this.go(next.stop);
    }, { signal });
    this.settle();
  }

  get stop(): SheetStop {
    return this.current;
  }

  /** Moves to a stop; sideways, half means open. */
  go(stop: SheetStop): void {
    if (!isNarrow()) return;
    const stops = sheetStops(this.space());
    const target = stops.find((s) => s.stop === stop) ?? stops[stops.length - 1];
    this.current = target.stop;
    cancelAnimationFrame(this.frame);
    // By time, not by frame, so a slow phone takes no longer over it.
    let last = performance.now();
    const step = () => {
      const now = performance.now();
      const share = 1 - Math.exp(-(now - last) / 60);
      last = now;
      const left = target.height - this.height;
      if (Math.abs(left) < 1 || reduceMotion()) {
        this.place(target.height);
        this.onRest(this.current);
        return;
      }
      this.place(this.height + left * share);
      this.frame = requestAnimationFrame(step);
    };
    step();
  }

  dispose(): void {
    cancelAnimationFrame(this.frame);
    this.observer.disconnect();
    this.listeners.abort();
  }

  private space(): SheetSpace {
    return {
      stage: this.stage.clientHeight,
      explode: this.explodeBar.offsetHeight,
      side: isSideways(),
      column: this.pane.offsetWidth,
    };
  }

  /** After a turn of the phone or a change of size: the same stop, at its new height. */
  private settle(): void {
    if (!isNarrow()) {
      for (const name of ['--sheet-height', '--sheet-bottom', '--stage-bottom', '--stage-right']) this.stage.style.removeProperty(name);
      return;
    }
    if (this.drag) return;
    cancelAnimationFrame(this.frame);
    const stops = sheetStops(this.space());
    // Open stays open: a phone turned upright shows half the table, and turned on its side all of it.
    const wasSide = this.shell.dataset.sheetSide === 'true';
    if (this.current !== 'row' && wasSide !== isSideways()) this.current = isSideways() ? 'full' : 'half';
    this.place((stops.find((s) => s.stop === this.current) ?? stops[0]).height);
    this.onRest(this.current);
  }

  private place(height: number): void {
    this.height = height;
    const space = this.space();
    const { bottom, stageBottom, stageRight } = sheetLayout(space, height);
    const set = (name: string, px: number) => this.stage.style.setProperty(name, `${px}px`);
    set('--sheet-height', Math.round(height));
    set('--sheet-bottom', bottom);
    set('--stage-bottom', stageBottom);
    set('--stage-right', stageRight);
    const open = height > sheetStops(space)[0].height + 30;
    this.shell.dataset.sheet = this.current;
    this.shell.dataset.sheetSide = String(space.side);
    this.shell.toggleAttribute('data-sheet-open', open);
    this.grip.querySelector('.ipc-sheet-handle')!.setAttribute('aria-expanded', String(open));
  }

  private begin(event: PointerEvent): void {
    if (this.drag || !isNarrow()) return;
    this.swallowClick = false;
    this.drag = {
      id: event.pointerId, y: event.clientY, from: this.height,
      lastY: event.clientY, lastTime: event.timeStamp, speed: 0, moved: false,
    };
  }

  private move(event: PointerEvent): void {
    const drag = this.drag;
    if (!drag || drag.id !== event.pointerId) return;
    if (!drag.moved) {
      if (Math.abs(event.clientY - drag.y) < 6) return;
      drag.moved = true;
      cancelAnimationFrame(this.frame);
      capturePointer(this.grip, event.pointerId);
    }
    const elapsed = Math.max(1, event.timeStamp - drag.lastTime);
    drag.speed = 0.7 * drag.speed + (0.3 * (drag.lastY - event.clientY)) / elapsed;
    drag.lastY = event.clientY;
    drag.lastTime = event.timeStamp;
    const stops = sheetStops(this.space());
    this.place(dragHeight(drag.from, drag.y, event.clientY, stops[0].height, stops[stops.length - 1].height));
  }

  private end(event: PointerEvent): void {
    const drag = this.drag;
    if (!drag || drag.id !== event.pointerId) return;
    this.drag = null;
    if (!drag.moved) return;
    this.swallowClick = event.type === 'pointerup';
    this.go(restingStop(this.space(), this.height, drag.speed));
  }
}
