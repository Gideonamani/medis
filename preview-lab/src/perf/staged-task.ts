/**
 * Work done in small steps, one per turn of the browser (an animation frame), so the page stays
 * responsive between them. Only one run is alive at a time: starting another, or calling `cancel`,
 * ends the one in progress for good, so a late step can never act on what has since changed.
 */
export class StagedTask {
  private readonly schedule: (turn: () => void) => number;
  private readonly unschedule: (handle: number) => void;
  private handle: number | null = null;
  private generation = 0;

  constructor(schedule: (turn: () => void) => number, unschedule: (handle: number) => void) {
    this.schedule = schedule;
    this.unschedule = unschedule;
  }

  get running(): boolean {
    return this.handle !== null;
  }

  /** Calls `step` on each turn, the first on the next one, until it returns true. */
  run(step: () => boolean): void {
    this.cancel();
    const generation = this.generation;
    const turn = (): void => {
      this.handle = null;
      if (generation !== this.generation) return;
      if (!step()) this.handle = this.schedule(turn);
    };
    this.handle = this.schedule(turn);
  }

  cancel(): void {
    this.generation += 1;
    if (this.handle !== null) this.unschedule(this.handle);
    this.handle = null;
  }
}
