/** Settings the reader chooses, kept on this device only. */
const MOTION_KEY = 'medis.reduce-motion';
const DOWNLOAD_KEY = 'medis.ask-big-downloads';
const TRIAD_KEY = 'medis.show-triad';
const MARKER_KEY = 'medis.orientation-marker';
const FLOOR_KEY = 'medis.show-floor';
const FOCUS_KEY = 'medis.focus-mode';
const SELECTION_DETAILS_KEY = 'medis.selection-details';
const TAP_TOGGLE_KEY = 'medis.tap-toggles-controls';
const MOTIONS_OPEN_KEY = 'medis.motions-open';
const MOTION_ORDER_KEY = 'medis.motion-order';
const PARTS_PICK_KEY = 'medis.parts-pick';
const SECTION_KEY = 'medis.last-section';

/** The dock's tabs. */
export const SECTION_IDS = ['home', 'explore', 'manuals', 'arcade'] as const;
export type SectionId = (typeof SECTION_IDS)[number];

export const BIG_DOWNLOAD_BYTES = 5 * 1024 * 1024;

function read(key: string): string | null {
  try {
    return window.localStorage.getItem(key);
  } catch {
    return null;
  }
}

function write(key: string, value: string): void {
  try {
    window.localStorage.setItem(key, value);
  } catch {
    // Private browsing: the choice lasts until the page closes.
  }
}

/** The tab the app opens on when no link names a page: the last one used, or Home the first time. */
export function lastSection(): SectionId {
  const saved = read(SECTION_KEY);
  return SECTION_IDS.find((id) => id === saved) ?? 'home';
}

export function setLastSection(id: SectionId): void {
  write(SECTION_KEY, id);
}

export function reduceMotion(): boolean {
  const saved = read(MOTION_KEY);
  if (saved !== null) return saved === '1';
  return window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false;
}

export function applyMotionPreference(): void {
  document.documentElement.toggleAttribute('data-reduce-motion', reduceMotion());
}

export function setReduceMotion(on: boolean): void {
  write(MOTION_KEY, on ? '1' : '0');
  applyMotionPreference();
}

import { openingPick, type PartsPick } from './parts-picker.ts';
import { parseOrderChoice, type MotionOrderChoice } from './motion-order.ts';

/** What the Motions button opens when no motion is on: the list, or a player on the last one. */
export type MotionsOpenTo = 'list' | 'detail' | 'row';

export function motionsOpenTo(): MotionsOpenTo {
  const saved = read(MOTIONS_OPEN_KEY);
  return saved === 'detail' || saved === 'row' ? saved : 'list';
}

export function setMotionsOpenTo(choice: MotionsOpenTo): void {
  write(MOTIONS_OPEN_KEY, choice);
}

/** What the parts panel opens on: the last pick, whichever model it was made on. */
export function partsPick(hasTeardown: boolean): PartsPick {
  return openingPick(read(PARTS_PICK_KEY), hasTeardown);
}

export function setPartsPick(pick: PartsPick): void {
  write(PARTS_PICK_KEY, pick);
}

/** The orientation marker: off, three lettered axes (the default), or a little aircraft. */
export type OrientationMarkerChoice = 'off' | 'axes' | 'aircraft';

export function orientationMarker(): OrientationMarkerChoice {
  const saved = read(MARKER_KEY);
  if (saved === 'off' || saved === 'axes' || saved === 'aircraft') return saved;
  // Before there was a choice, the marker was only on or off.
  return read(TRIAD_KEY) === '0' ? 'off' : 'axes';
}

export function setOrientationMarker(choice: OrientationMarkerChoice): void {
  write(MARKER_KEY, choice);
}

/** A reader's own order for a model's motions, kept on this device, a model at a time. */
export function motionOrderChoice(modelId: string): MotionOrderChoice {
  return parseOrderChoice(read(`${MOTION_ORDER_KEY}.${modelId}`));
}

export function setMotionOrderChoice(modelId: string, choice: MotionOrderChoice): void {
  write(`${MOTION_ORDER_KEY}.${modelId}`, JSON.stringify(choice));
}

export function showTriad(): boolean {
  return orientationMarker() !== 'off';
}

export function showFloorGrid(): boolean {
  return read(FLOOR_KEY) !== '0';
}

export function setShowFloorGrid(on: boolean): void {
  write(FLOOR_KEY, on ? '1' : '0');
}

/** Whether the view moves to the part that is selected. Off unless asked for. */
export function focusMode(): boolean {
  return read(FOCUS_KEY) === '1';
}

export function setFocusMode(on: boolean): void {
  write(FOCUS_KEY, on ? '1' : '0');
}

/** Whether tapping a part opens the selection details card. On by default. */
export function selectionDetails(): boolean {
  return read(SELECTION_DETAILS_KEY) !== '0';
}

export function setSelectionDetails(on: boolean): void {
  write(SELECTION_DETAILS_KEY, on ? '1' : '0');
}

/**
 * Whether tapping empty space hides or shows the controls. On by default. Off, stray taps leave them
 * as they are, which suits a class watching a shared screen.
 */
export function tapTogglesControls(): boolean {
  return read(TAP_TOGGLE_KEY) !== '0';
}

export function setTapTogglesControls(on: boolean): void {
  write(TAP_TOGGLE_KEY, on ? '1' : '0');
}

export function askBigDownloads(): boolean {
  return read(DOWNLOAD_KEY) !== '0';
}

export function setAskBigDownloads(on: boolean): void {
  write(DOWNLOAD_KEY, on ? '1' : '0');
}

interface NetworkInfo {
  type?: string;
  saveData?: boolean;
}

function network(): NetworkInfo | undefined {
  return (navigator as Navigator & { connection?: NetworkInfo }).connection;
}

/** Chrome on Android says what kind of network it is on; most other browsers do not. */
export function reportsMobileData(): boolean {
  return network()?.type !== undefined || network()?.saveData !== undefined;
}

export function onMobileData(): boolean {
  return network()?.type === 'cellular' || network()?.saveData === true;
}

export function needsDownloadConsent(bytes: number, ask: boolean, mobileData: boolean): boolean {
  return ask && mobileData && bytes > BIG_DOWNLOAD_BYTES;
}

export function clearSavedData(): void {
  try {
    for (const storage of [window.localStorage, window.sessionStorage]) {
      for (const key of Object.keys(storage)) {
        if (key.startsWith('medis')) storage.removeItem(key);
      }
    }
  } catch {
    // Nothing was saved if storage is unavailable.
  }
}
