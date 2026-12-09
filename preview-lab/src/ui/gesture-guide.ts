import { icons } from './icons.ts';

const GUIDE_SEEN_KEY = 'medis-preview-lab:gesture-guide-seen-v1';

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

export function showGestureGuideModal(onClose?: () => void): void {
  const existing = document.querySelector('[data-gesture-modal]');
  if (existing) existing.remove();

  const backdrop = document.createElement('div');
  backdrop.className = 'modal-backdrop';
  backdrop.dataset.gestureModal = '1';
  backdrop.innerHTML = `
    <div class="modal-card" role="dialog" aria-modal="true" aria-label="Viewer navigation and gesture guide">
      <div class="modal-head">
        <h3>Navigation &amp; Progressive Dismantling Guide</h3>
        <button class="icon-btn" data-close="1" aria-label="Close guide">${icons.close(18)}</button>
      </div>
      <p style="margin:0 0 12px; font-size:0.84rem; color:var(--text-secondary); line-height:1.5;">
        Explore internal engine geometry by progressively hiding outer covers, baffles, and housings.
        Every hide operation is reversible without modifying the model.
        <em>Note: exploratory hiding is for visual inspection only and is distinct from approved maintenance disassembly procedures.</em>
      </p>
      <table class="gesture-table">
        <thead>
          <tr>
            <th>Interaction</th>
            <th>Desktop</th>
            <th>Mobile / Touch</th>
          </tr>
        </thead>
        <tbody>
          <tr><td>Rotate</td><td>Left mouse drag</td><td>One-finger drag</td></tr>
          <tr><td>Pan</td><td>Right mouse drag</td><td>Two-finger drag</td></tr>
          <tr><td>Zoom</td><td>Mouse scroll</td><td>Pinch</td></tr>
          <tr><td>Select component</td><td>Single click</td><td>Single tap</td></tr>
          <tr><td>Hide component</td><td>Double click</td><td>Double tap</td></tr>
          <tr><td>Undo latest hide</td><td>Ctrl+Z / Triple click*</td><td>Undo button / Triple tap*</td></tr>
          <tr><td>Component actions</td><td>Right-click</td><td>Long press</td></tr>
          <tr><td>Focus on component</td><td><code>F</code> key</td><td>Focus button</td></tr>
          <tr><td>Clear selection</td><td><code>Esc</code> / empty click</td><td>Empty space tap</td></tr>
        </tbody>
      </table>
      <p style="margin:0 0 14px; font-size:0.76rem; color:var(--text-muted);">
        *Triple-click / triple-tap is an experimental shortcut; double-tap waits briefly so a triple-tap never hides by accident.
        Always-visible <strong>Undo</strong>, <strong>Redo</strong>, and <strong>Restore All</strong> buttons remain in the top bar.
      </p>
      <div style="display:flex; justify-content:flex-end;">
        <button class="btn btn-primary" data-close="1">Start Exploring</button>
      </div>
    </div>
  `;

  const close = () => {
    markGestureGuideSeen();
    backdrop.remove();
    onClose?.();
  };

  backdrop.addEventListener('click', (e) => {
    if (e.target === backdrop || (e.target as HTMLElement).closest('[data-close]')) {
      close();
    }
  });

  document.body.appendChild(backdrop);
}
