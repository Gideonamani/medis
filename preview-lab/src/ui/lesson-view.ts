// The view a motion opens in, where its model asks for one: see-through covers and a teaching cut.
// The reader can change either while it plays, and gets their own view back when they leave it.

import type { SectionPlaneState, VisualizationMode } from '../types/scene-state.ts';

export interface MotionView {
  vizMode: VisualizationMode;
  section: SectionPlaneState;
  /** Parts X-ray fades while this motion plays; every other part stays solid. */
  coverIds: string[];
  /** Mechanisms the cut leaves whole, as a cutaway drawing does. */
  wholeIds: string[];
}

export interface ViewSettings {
  vizMode: VisualizationMode;
  section: SectionPlaneState;
}

export class LessonView {
  private open: { clip: string; before: ViewSettings } | null = null;

  /**
   * The settings to apply now that `clip` plays (null: nothing does), or null to leave the view as
   * it is. `current` is what the reader sees at this moment.
   */
  enter(clip: string | null, view: MotionView | undefined, current: ViewSettings): ViewSettings | null {
    if (this.open && this.open.clip === clip) return null;
    const before = this.open?.before ?? null;
    if (clip && view) {
      this.open = { clip, before: before ?? current };
      return { vizMode: view.vizMode, section: view.section };
    }
    this.open = null;
    return before;
  }

  forget(): void {
    this.open = null;
  }
}
