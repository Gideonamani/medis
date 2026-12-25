/** How long each hero view stays up. The bar on the view's button fills in the same time (home.css reads it). */
export const VIEW_MS = 4000;

/**
 * Steps through the hero's views by itself. Pressing a view holds it; a press anywhere else lets it go on.
 * With reduced motion it never moves by itself, and the views still answer to a press.
 */
export class HomeCarousel {
  index = 0;
  held = false;
  private timer: ReturnType<typeof setTimeout> | undefined;
  private readonly count: number;
  private readonly still: () => boolean;
  private readonly show: (carousel: HomeCarousel) => void;

  constructor(count: number, still: () => boolean, show: (carousel: HomeCarousel) => void) {
    this.count = count;
    this.still = still;
    this.show = show;
  }

  /** Whether the views are changing by themselves now. */
  get moving(): boolean {
    return this.timer !== undefined;
  }

  /** Shows the present view and, unless it is held, counts its time from the start. */
  start(): void {
    this.stop();
    if (!this.held && !this.still()) {
      this.timer = setTimeout(() => {
        // Reduced motion can be switched on from the settings sheet while this page is open.
        if (!this.still()) this.index = (this.index + 1) % this.count;
        this.start();
      }, VIEW_MS);
    }
    this.show(this);
  }

  stop(): void {
    clearTimeout(this.timer);
    this.timer = undefined;
  }

  hold(index: number): void {
    this.index = index;
    this.held = true;
    this.start();
  }

  release(): void {
    if (!this.held) return;
    this.held = false;
    this.start();
  }
}
