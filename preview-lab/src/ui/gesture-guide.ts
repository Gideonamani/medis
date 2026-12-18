import { mouseArt, touchArt, touchpadArt } from './gesture-art.ts';
import { inputTracker, type InputKind } from './input-kind.ts';
import { openSheet } from './sheet.ts';

/** v3: canvas selection now needs confirmation, so people who saw the first guide are shown this one once. */
const GUIDE_SEEN_KEY = 'medis-preview-lab:gesture-guide-seen-v3';

/** Drawing, what it does, how to do it. */
type Card = [string, string, string];

const TOUCH: Card[] = [
  [touchArt.rotate, 'Rotate', 'Drag'],
  [touchArt.zoom, 'Zoom', 'Pinch'],
  [touchArt.pan, 'Pan', 'Drag two fingers'],
  [touchArt.select, 'Select', 'Tap a part, then Select'],
  [touchArt.hide, 'Hide', 'Double-tap a part'],
  [touchArt.restore, 'Bring back', 'Double-tap empty space'],
  [touchArt.clear, 'Clear the screen', 'Tap empty space'],
  [touchArt.options, 'Options', 'Touch and hold'],
];

const MOUSE: Card[] = [
  [mouseArt.rotate, 'Rotate', 'Drag'],
  [mouseArt.zoom, 'Zoom', 'Scroll'],
  [mouseArt.pan, 'Pan', 'Right-drag'],
  [mouseArt.select, 'Select', 'Click a part, then Select'],
  [mouseArt.hide, 'Hide', 'Double-click a part'],
  [mouseArt.restore, 'Bring back', 'Double-click empty space'],
  [mouseArt.clear, 'Clear the screen', 'Click empty space'],
  [mouseArt.options, 'Options', 'Right-click'],
];

const TOUCHPAD: Card[] = [
  [touchpadArt.rotate, 'Rotate', 'Click and drag'],
  [touchpadArt.zoom, 'Zoom', 'Scroll with two fingers, or pinch'],
  [touchpadArt.pan, 'Pan', 'Shift and drag'],
  [touchpadArt.select, 'Select', 'Click a part, then Select'],
  [touchpadArt.hide, 'Hide', 'Double-click a part'],
  [touchpadArt.restore, 'Bring back', 'Double-click empty space'],
  [touchpadArt.clear, 'Clear the screen', 'Click empty space'],
  [touchpadArt.options, 'Options', 'Click with two fingers'],
];

const TABS: Array<{ id: InputKind; label: string; cards: Card[] }> = [
  { id: 'touch', label: 'Touchscreen', cards: TOUCH },
  { id: 'mouse', label: 'Mouse', cards: MOUSE },
  { id: 'touchpad', label: 'Touchpad', cards: TOUCHPAD },
];

const KEYS: Array<[string, string]> = [
  ['F', 'Full screen'],
  ['C', 'Focus mode'],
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
  const coarse = window.matchMedia('(pointer: coarse)').matches;
  const start = inputTracker.current(coarse);
  const { body } = openSheet('How to move around', markGestureGuideSeen);
  body.innerHTML = `
    <div class="v-segmented" role="group" aria-label="What you are using">
      ${TABS.map((t) => `<button data-tab="${t.id}" aria-pressed="${t.id === start}">${t.label}</button>`).join('')}
    </div>
    <ul class="guide-grid"></ul>
    <p class="guide-keys">${KEYS.map(([key, what]) => `<span><kbd>${key}</kbd> ${what}</span>`).join('')}</p>
    <p class="fine-print">Hiding parts is for looking inside. It is not an approved disassembly procedure.</p>
    <button class="button-primary sheet-action" data-close="1">Got it</button>
  `;
  const show = (id: InputKind) => {
    body.querySelector('.guide-grid')!.innerHTML = TABS.find((t) => t.id === id)!
      .cards.map(([art, what, how]) => `<li>${art}<strong>${what}</strong><small>${how}</small></li>`)
      .join('');
    // The keys are for whoever has a keyboard in reach.
    body.querySelector<HTMLElement>('.guide-keys')!.hidden = id === 'touch';
    body
      .querySelectorAll<HTMLElement>('[data-tab]')
      .forEach((tab) => tab.setAttribute('aria-pressed', String(tab.dataset.tab === id)));
  };
  body.addEventListener('click', (event) => {
    const tab = (event.target as HTMLElement).closest<HTMLElement>('[data-tab]');
    if (tab) show(tab.dataset.tab as InputKind);
  });
  show(start);
}
