import { openSheet } from './sheet.ts';

const GUIDE_SEEN_KEY = 'medis-preview-lab:gesture-guide-seen-v1';

const TOUCH: Array<[string, string]> = [
  ['Drag', 'Rotate'],
  ['Pinch', 'Zoom'],
  ['Drag with two fingers', 'Pan'],
  ['Tap a part', 'Select it'],
  ['Double-tap a part', 'Hide it'],
  ['Double-tap empty space', 'Bring it back'],
  ['Tap empty space', 'Hide or show controls'],
  ['Touch and hold', 'Part options'],
];

const MOUSE: Array<[string, string]> = [
  ['Drag', 'Rotate'],
  ['Scroll', 'Zoom'],
  ['Right-drag', 'Pan'],
  ['Click a part', 'Select it'],
  ['Double-click a part', 'Hide it'],
  ['Double-click empty space', 'Bring it back'],
  ['Click empty space', 'Hide or show controls'],
  ['Right-click', 'Part options'],
  ['F', 'Focus on the selection'],
  ['Ctrl+Z', 'Undo'],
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
  const { body } = openSheet(touch ? 'Gestures' : 'Mouse and keys', markGestureGuideSeen);
  body.innerHTML = `
    <dl class="record">
      ${(touch ? TOUCH : MOUSE)
        .map(([how, what]) => `<div class="record-row"><dt>${how}</dt><dd>${what}</dd></div>`)
        .join('')}
    </dl>
    <p class="fine-print">Hiding parts is for looking inside. It is not an approved disassembly procedure.</p>
    <button class="button-primary sheet-action" data-close="1">Got it</button>
  `;
}
