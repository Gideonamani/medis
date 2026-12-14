import { icons } from './icons.ts';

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

  document.body.appendChild(backdrop);
  backdrop.querySelector<HTMLElement>('.sheet')!.focus();
  return { body: backdrop.querySelector<HTMLElement>('[data-sheet-body]')!, close };
}
