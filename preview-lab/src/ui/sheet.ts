import { icons } from './icons.ts';
import { capturePointer, phoneLimits, ResizeDrag } from './resize-drag.ts';

export interface Sheet {
  body: HTMLElement;
  close: () => void;
}

/** Bottom sheet on phones, dialog on wider screens. Closes on backdrop, Escape and navigation. */
export function openSheet(title: string, onClose?: () => void): Sheet {
  // Close the open sheet properly so its listeners go with it.
  document.querySelector<HTMLElement>('.sheet-backdrop [data-close]')?.click();
  const opener = document.activeElement as HTMLElement | null;
  const backdrop = document.createElement('div');
  backdrop.className = 'sheet-backdrop';
  backdrop.innerHTML = `
    <div class="sheet" role="dialog" aria-modal="true" aria-labelledby="sheet-title" tabindex="-1">
      <div class="sheet-handle" aria-hidden="true"></div>
      <div class="sheet-header">
        <h2 class="sheet-title" id="sheet-title"></h2>
        <button class="sheet-close" data-close="1" aria-label="Close">${icons.close(20)}</button>
      </div>
      <div data-sheet-body="1"></div>
    </div>
  `;
  backdrop.querySelector('.sheet-title')!.textContent = title;

  const close = () => {
    document.removeEventListener('keydown', onKeyDown);
    window.removeEventListener('hashchange', close);
    backdrop.remove();
    opener?.focus();
    onClose?.();
  };
  const onKeyDown = (event: KeyboardEvent) => {
    if (event.key === 'Escape') close();
  };

  backdrop.addEventListener('click', (event) => {
    const target = event.target as HTMLElement;
    if (target === backdrop || target.closest('[data-close]')) close();
  });
  document.addEventListener('keydown', onKeyDown);
  window.addEventListener('hashchange', close);

  // On an upright phone the handle changes the sheet's height; a tap opens it tall or back again.
  const sheet = backdrop.querySelector<HTMLElement>('.sheet')!;
  const handle = backdrop.querySelector<HTMLElement>('.sheet-handle')!;
  const upright = window.matchMedia('(orientation: portrait) and (max-width: 820px)');
  // A sheet grows only as far as its content: past that it would be empty space.
  const limits = phoneLimits(96);
  const resize = new ResizeDrag(sheet, { ...limits, max: () => Math.min(limits.max(), sheet.scrollHeight) });
  let dragging = false;
  handle.addEventListener('pointerdown', (event) => {
    if (!upright.matches) return;
    dragging = true;
    resize.begin(event);
    capturePointer(handle, event.pointerId);
  });
  handle.addEventListener('pointermove', (event) => {
    if (dragging) resize.move(event);
  });
  const stop = (event: PointerEvent) => {
    if (!dragging) return;
    dragging = false;
    resize.finish(event);
  };
  handle.addEventListener('pointerup', stop);
  handle.addEventListener('pointercancel', stop);

  document.body.appendChild(backdrop);
  sheet.focus();
  return { body: backdrop.querySelector<HTMLElement>('[data-sheet-body]')!, close };
}
