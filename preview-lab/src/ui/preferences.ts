/** Settings the reader chooses, kept on this device only. */
const MOTION_KEY = 'medis.reduce-motion';
const DOWNLOAD_KEY = 'medis.ask-big-downloads';
const TRIAD_KEY = 'medis.show-triad';
const FLOOR_KEY = 'medis.show-floor';
const FOCUS_KEY = 'medis.focus-mode';
const SELECTION_DETAILS_KEY = 'medis.selection-details';
const TAP_TO_HIDE_KEY = 'medis.tap-to-hide-controls';

/** Sent on `window` when the tap-to-hide setting changes, so an open viewer can follow it. */
export const TAP_TO_HIDE_EVENT = 'medis:tap-to-hide-controls';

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

export function showTriad(): boolean {
  return read(TRIAD_KEY) !== '0';
}

export function setShowTriad(on: boolean): void {
  write(TRIAD_KEY, on ? '1' : '0');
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

/** Whether tapping empty space hides the controls. On by default; off suits a class watching a shared screen. */
export function tapToHideControls(): boolean {
  return read(TAP_TO_HIDE_KEY) !== '0';
}

export function setTapToHideControls(on: boolean): void {
  write(TAP_TO_HIDE_KEY, on ? '1' : '0');
  window.dispatchEvent?.(new CustomEvent(TAP_TO_HIDE_EVENT, { detail: on }));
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
