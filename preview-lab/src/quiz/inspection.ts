/** A monotonic deadline keeps delayed browser timers from extending a question. */
export class Inspection {
  phase: 'idle' | 'inspecting' | 'locked' | 'revealed' = 'idle';
  private deadline = 0;
  readonly hidden = new Set<string>();

  reset(revealed = false): void {
    this.phase = revealed ? 'revealed' : 'idle';
    this.deadline = 0;
    this.hidden.clear();
  }

  start(now: number): boolean {
    if (this.phase !== 'idle') return false;
    this.phase = 'inspecting';
    this.deadline = now + 15000;
    return true;
  }

  remaining(now: number): number {
    if (this.phase !== 'inspecting') return 0;
    const ms = this.deadline - now;
    if (ms <= 0) this.phase = 'locked';
    return Math.max(0, Math.ceil(ms / 1000));
  }

  peel(id: string | null, now: number): boolean {
    if (!this.remaining(now)) return false;
    if (id) this.hidden.add(id);
    else this.hidden.clear();
    return true;
  }
}
