export interface VisibilitySnapshot {
  hidden: string[];
  translucent: string[];
  isolated: string[] | null;
  /** Human-readable description of the action that produced this state. */
  actionLabel: string;
  timestamp: number;
}

export interface VisibilityChangeEvent {
  hidden: ReadonlySet<string>;
  translucent: ReadonlySet<string>;
  isolated: ReadonlySet<string> | null;
  canUndo: boolean;
  canRedo: boolean;
  lastAction: string;
}

type VisibilityListener = (event: VisibilityChangeEvent) => void;

/**
 * Reversible visibility history manager, strictly independent of camera movement.
 * Supports progressive hiding, isolation, translucency, individual restore,
 * restore-all, full scene reset, undo, and redo without modifying source geometry.
 */
export class VisibilityHistory {
  private hidden = new Set<string>();
  private translucent = new Set<string>();
  private isolated: Set<string> | null = null;

  private undoStack: VisibilitySnapshot[] = [];
  private redoStack: VisibilitySnapshot[] = [];
  private lastAction = 'Initial scene';
  private readonly maxHistory: number;
  private readonly listeners = new Set<VisibilityListener>();

  constructor(maxHistory = 200) {
    this.maxHistory = maxHistory;
  }

  subscribe(listener: VisibilityListener): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  get hiddenIds(): ReadonlySet<string> {
    return this.hidden;
  }

  get translucentIds(): ReadonlySet<string> {
    return this.translucent;
  }

  get isolatedIds(): ReadonlySet<string> | null {
    return this.isolated;
  }

  get canUndo(): boolean {
    return this.undoStack.length > 0;
  }

  get canRedo(): boolean {
    return this.redoStack.length > 0;
  }

  get hiddenCount(): number {
    return this.hidden.size;
  }

  get undoCount(): number {
    return this.undoStack.length;
  }

  get redoCount(): number {
    return this.redoStack.length;
  }

  getUndoHistoryPreview(): readonly VisibilitySnapshot[] {
    return this.undoStack;
  }

  /**
   * Hide one or more engineering component IDs.
   * When `materializeIsolationFrom` is provided and isolation is active, all non-isolated IDs are
   * first materialized into `hidden` and isolation is cleared in the same undoable step so hiding
   * a subset never unexpectedly reveals non-isolated parts.
   */
  hide(ids: string[], label?: string, options?: { materializeIsolationFrom?: Iterable<string> }): boolean {
    const materializeFrom = this.isolated !== null ? options?.materializeIsolationFrom : undefined;
    const toAdd = ids.filter((id) => !this.hidden.has(id));
    if (toAdd.length === 0 && !materializeFrom) return false;
    this.pushUndo(label ?? `Hide ${toAdd.length === 1 ? toAdd[0] : `${toAdd.length} parts`}`);
    if (materializeFrom && this.isolated !== null) {
      for (const id of materializeFrom) {
        if (!this.isolated.has(id)) {
          this.hidden.add(id);
          this.translucent.delete(id);
        }
      }
      this.isolated = null;
    }
    for (const id of toAdd) {
      this.hidden.add(id);
      this.translucent.delete(id);
    }
    this.emit(label ?? `Hidden ${toAdd.length} part(s)`);
    return true;
  }

  /**
   * Restore one or more previously hidden component IDs.
   * When `materializeIsolationFrom` is provided and isolation is active, non-isolated IDs stay
   * hidden (materialized into `hidden`) while only `ids` are revealed, in one undoable step.
   */
  restore(ids: string[], label?: string, options?: { materializeIsolationFrom?: Iterable<string> }): boolean {
    const materializeFrom = this.isolated !== null ? options?.materializeIsolationFrom : undefined;
    const toRemove = ids.filter(
      (id) => this.hidden.has(id) || this.translucent.has(id) || (this.isolated !== null && !this.isolated.has(id))
    );
    if (toRemove.length === 0 && !materializeFrom) return false;
    this.pushUndo(label ?? `Restore ${toRemove.length === 1 ? toRemove[0] : `${toRemove.length} parts`}`);
    if (materializeFrom && this.isolated !== null) {
      for (const id of materializeFrom) {
        if (!this.isolated.has(id)) {
          this.hidden.add(id);
          this.translucent.delete(id);
        }
      }
      this.isolated = null;
    }
    for (const id of toRemove) {
      this.hidden.delete(id);
      this.translucent.delete(id);
    }
    this.emit(label ?? `Restored ${toRemove.length} part(s)`);
    return true;
  }

  /** Toggle translucency on one or more component IDs. */
  toggleTranslucent(ids: string[], label?: string): boolean {
    if (ids.length === 0) return false;
    const allAlreadyTranslucent = ids.every((id) => this.translucent.has(id));
    this.pushUndo(label ?? (allAlreadyTranslucent ? 'Restore opaque' : 'Make translucent'));
    for (const id of ids) {
      this.hidden.delete(id);
      if (allAlreadyTranslucent) {
        this.translucent.delete(id);
      } else {
        this.translucent.add(id);
      }
    }
    this.emit(label ?? (allAlreadyTranslucent ? 'Restored opaque' : 'Made translucent'));
    return true;
  }

  /** Isolate a specific set of component IDs (all others become hidden/ghosted by the viewer). */
  isolate(ids: string[], label?: string): boolean {
    if (ids.length === 0) return false;
    this.pushUndo(label ?? `Isolate ${ids.length} part(s)`);
    this.isolated = new Set(ids);
    for (const id of ids) {
      this.hidden.delete(id);
    }
    this.emit(label ?? `Isolated ${ids.length} part(s)`);
    return true;
  }

  /** Exit isolation mode while keeping explicit hides intact. */
  clearIsolation(): boolean {
    if (this.isolated === null) return false;
    this.pushUndo('Exit isolation');
    this.isolated = null;
    this.emit('Exited isolation');
    return true;
  }

  /** Restore all hidden, translucent, and isolated components (undoable!). */
  restoreAll(): boolean {
    if (this.hidden.size === 0 && this.translucent.size === 0 && this.isolated === null) {
      return false;
    }
    this.pushUndo('Restore all components');
    this.hidden.clear();
    this.translucent.clear();
    this.isolated = null;
    this.emit('Restored all components');
    return true;
  }

  /**
   * Brings back what was hidden or isolated most recently and is still so, one step per call,
   * whatever else happened since. Parts hidden by a shared link come back together.
   * Returns the label of the action it reversed, or null when nothing is hidden.
   */
  restoreLastHidden(): string | null {
    const states = [...this.undoStack, this.captureSnapshot(this.lastAction)];
    for (let i = states.length - 1; i > 0; i--) {
      const before = states[i - 1];
      const after = states[i];
      const wasHidden = new Set(before.hidden);
      const added = after.hidden.filter((id) => !wasHidden.has(id) && this.hidden.has(id));
      if (added.length > 0) {
        this.restore(added, `Show ${added.length} part(s)`);
        return before.actionLabel;
      }
      const isolatedHere =
        after.isolated !== null && String(after.isolated) !== String(before.isolated);
      if (isolatedHere && this.isolated !== null) {
        this.clearIsolation();
        return before.actionLabel;
      }
    }
    if (this.isolated !== null) {
      this.clearIsolation();
      return 'Isolate';
    }
    if (this.hidden.size > 0) {
      this.restore(Array.from(this.hidden), 'Show hidden parts');
      return 'Hide';
    }
    return null;
  }

  /** Undo the latest visibility change. */
  undo(): boolean {
    const prev = this.undoStack.pop();
    if (!prev) return false;
    this.redoStack.push(this.captureSnapshot(this.lastAction));
    this.applySnapshot(prev);
    this.emit(`Undo: ${prev.actionLabel}`);
    return true;
  }

  /** Redo the most recently undone visibility change. */
  redo(): boolean {
    const next = this.redoStack.pop();
    if (!next) return false;
    this.undoStack.push(this.captureSnapshot(this.lastAction));
    this.applySnapshot(next);
    this.emit(`Redo: ${next.actionLabel}`);
    return true;
  }

  /** Apply state loaded from a shareable URL without polluting undo history. */
  hydrate(state: {
    hidden?: string[];
    translucent?: string[];
    isolated?: string[] | null;
  }): void {
    this.undoStack = [];
    this.redoStack = [];
    this.hidden = new Set(state.hidden ?? []);
    this.translucent = new Set(state.translucent ?? []);
    this.isolated =
      state.isolated && state.isolated.length > 0 ? new Set(state.isolated) : null;
    this.emit('Loaded shared scene state');
  }

  /** Hard reset (used when switching models or pressing Reset Scene). */
  reset(): void {
    this.undoStack = [];
    this.redoStack = [];
    this.hidden.clear();
    this.translucent.clear();
    this.isolated = null;
    this.emit('Scene reset');
  }

  private captureSnapshot(actionLabel: string): VisibilitySnapshot {
    return {
      hidden: Array.from(this.hidden),
      translucent: Array.from(this.translucent),
      isolated: this.isolated ? Array.from(this.isolated) : null,
      actionLabel,
      timestamp: Date.now(),
    };
  }

  private applySnapshot(snap: VisibilitySnapshot): void {
    this.hidden = new Set(snap.hidden);
    this.translucent = new Set(snap.translucent);
    this.isolated = snap.isolated ? new Set(snap.isolated) : null;
  }

  private pushUndo(actionLabel: string): void {
    this.undoStack.push(this.captureSnapshot(actionLabel));
    if (this.undoStack.length > this.maxHistory) {
      this.undoStack.shift();
    }
    this.redoStack = [];
  }

  private emit(action: string): void {
    this.lastAction = action;
    const payload: VisibilityChangeEvent = {
      hidden: this.hidden,
      translucent: this.translucent,
      isolated: this.isolated,
      canUndo: this.canUndo,
      canRedo: this.canRedo,
      lastAction: action,
    };
    for (const listener of this.listeners) {
      listener(payload);
    }
  }
}
