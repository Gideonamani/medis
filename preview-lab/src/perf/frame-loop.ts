/**
 * On-demand frame loop with at most one frame ever waiting.
 *
 * A frame can ask for another redraw while it is running: `OrbitControls.update()` emits `change`
 * from inside the frame whenever the camera is still moving. That request must not schedule a
 * second callback next to the one the frame schedules when it ends. Each extra callback did the
 * same again, so a drag doubled the renders every frame: hundreds of full renders in one frame,
 * and a page frozen for seconds.
 */
export class FrameLoop {
  private pending: number | null = null;
  private running = false;

  private readonly frame: (now: number) => boolean;
  private readonly onWake: () => void;
  private readonly schedule: (callback: (now: number) => void) => number;
  private readonly unschedule: (id: number) => void;

  /**
   * `frame` draws one frame and says whether another is needed; `onWake` is called when the loop
   * starts again after standing still. The last two stand in for requestAnimationFrame in tests.
   */
  constructor(
    frame: (now: number) => boolean,
    onWake: () => void = () => {},
    schedule: (callback: (now: number) => void) => number = (callback) => requestAnimationFrame(callback),
    unschedule: (id: number) => void = (id) => cancelAnimationFrame(id)
  ) {
    this.frame = frame;
    this.onWake = onWake;
    this.schedule = schedule;
    this.unschedule = unschedule;
  }

  /** Asks for a frame. During a frame this does nothing: what the frame returns decides. */
  request(): void {
    if (this.running || this.pending !== null) return;
    this.onWake();
    this.pending = this.schedule(this.run);
  }

  stop(): void {
    if (this.pending !== null) this.unschedule(this.pending);
    this.pending = null;
  }

  private readonly run = (now: number): void => {
    this.pending = null;
    this.running = true;
    let again = false;
    try {
      again = this.frame(now);
    } finally {
      this.running = false;
    }
    if (again) this.pending = this.schedule(this.run);
  };
}
