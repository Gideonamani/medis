import { mouseArt, touchArt } from './gesture-art.ts';
import { openSheet } from './sheet.ts';

/** v2: the taps changed, so people who saw the first guide are shown this one once. */
const GUIDE_SEEN_KEY = 'medis-preview-lab:gesture-guide-seen-v2';

/** Drawing, what it does, how to do it. */
type Card = [string, string, string];

const TOUCH: Card[] = [
  [touchArt.rotate, 'Rotate', 'Drag'],
  [touchArt.zoom, 'Zoom', 'Pinch'],
  [touchArt.pan, 'Pan', 'Drag two fingers'],
  [touchArt.select, 'Select', 'Tap a part'],
  [touchArt.hide, 'Hide', 'Double-tap a part'],
  [touchArt.restore, 'Bring back', 'Double-tap empty space'],
  [touchArt.clear, 'Clear the screen', 'Tap empty space'],
  [touchArt.options, 'Options', 'Touch and hold'],
];

const MOUSE: Card[] = [
  [mouseArt.rotate, 'Rotate', 'Drag'],
  [mouseArt.zoom, 'Zoom', 'Scroll'],
  [mouseArt.pan, 'Pan', 'Right-drag'],
  [mouseArt.select, 'Select', 'Click a part'],
  [mouseArt.hide, 'Hide', 'Double-click a part'],
  [mouseArt.restore, 'Bring back', 'Double-click empty space'],
  [mouseArt.clear, 'Clear the screen', 'Click empty space'],
  [mouseArt.options, 'Options', 'Right-click'],
];

const KEYS: Array<[string, string]> = [
  ['F', 'Full screen'],
  ['C', 'Focus'],
  ['Ctrl+Z', 'Undo'],
  ['Esc', 'Back'],
];

export function shouldAutoShowGestureGuide(): boolean {
  try {
    return window.localStorage.getItem(GUIDE_SEEN_KEY) !== '1';
  } catch {
    return false;
  }
}

export function markGestureGuideSeen(): void {
  try {
    window.localStorage.setItem(GUIDE_SEEN_KEY, '1');
  } catch {
    // Ignore storage quota / private-mode errors.
  }
}

export function showGestureGuide(): void {
  const touch = window.matchMedia('(pointer: coarse)').matches;
  const { body } = openSheet('How to move around', markGestureGuideSeen);
  body.innerHTML = `
    <ul class="guide-grid">
      ${(touch ? TOUCH : MOUSE)
        .map(([art, what, how]) => `<li>${art}<strong>${what}</strong><small>${how}</small></li>`)
        .join('')}
    </ul>
    ${
      touch
        ? ''
        : `<p class="guide-keys">${KEYS.map(([key, what]) => `<span><kbd>${key}</kbd> ${what}</span>`).join('')}</p>`
    }
    <p class="fine-print">Hiding parts is for looking inside. It is not an approved disassembly procedure.</p>
    <button class="button-primary sheet-action" data-close="1">Got it</button>
  `;
}
