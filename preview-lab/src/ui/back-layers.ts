// Lets the Back button close the viewer's layers, one at a time, before it leaves the page.

type Close = () => void;
type Host = Pick<Window, 'history' | 'location' | 'addEventListener' | 'removeEventListener'>;

/**
 * While anything is open, one extra history entry with the same address sits on top. Back takes it
 * off, the top layer closes, and the entry is put back if something is still open.
 */
export class BackLayers {
  private readonly top: () => Close | null;
  private readonly host: Host;
  private armed: boolean;
  /** The address the extra entry was made for. */
  private address: string;
  /** History steps this class asked for, whose events are not the reader's Back. */
  private own = 0;
  private readonly onPop = () => this.pop();

  /** `top` says what closes the top layer now, or null when nothing is open. */
  constructor(top: () => Close | null, host: Host = window) {
    this.top = top;
    this.host = host;
    this.address = host.location.href;
    // A reload keeps the extra entry, so it is taken over rather than left to swallow a Back.
    this.armed = (host.history.state as { medisLayer?: string } | null)?.medisLayer === this.address;
    host.addEventListener('popstate', this.onPop);
  }

  /** Call whenever a layer may have opened or closed. */
  sync(): void {
    const open = this.top() !== null;
    if (open === this.armed) return;
    this.armed = open;
    if (open) {
      this.address = this.host.location.href;
      this.host.history.pushState({ medisLayer: this.address }, '');
    } else {
      this.own++;
      this.host.history.back();
    }
  }

  /**
   * True once when the extra entry is on top and the caller is about to leave: it should then
   * replace that entry with the new address, not stack on it.
   */
  release(): boolean {
    const armed = this.armed;
    this.armed = false;
    return armed;
  }

  dispose(): void {
    this.host.removeEventListener('popstate', this.onPop);
  }

  private pop(): void {
    if (this.own) {
      this.own--;
      return;
    }
    if (!this.armed) return;
    this.armed = false;
    // Going to another address raises the same event, and closes nothing.
    if (this.host.location.href !== this.address) return;
    this.top()?.();
    this.sync();
  }
}
