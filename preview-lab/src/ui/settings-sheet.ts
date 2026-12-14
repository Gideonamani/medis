import { icons } from './icons.ts';
import { THEMES, applyTheme, currentTheme, isThemeId } from './theme.ts';

/** Bottom sheet on phones, dialog on wider screens. Returns a function that closes it. */
export function openSettingsSheet(): () => void {
  const opener = document.activeElement as HTMLElement | null;
  const backdrop = document.createElement('div');
  backdrop.className = 'sheet-backdrop';
  const active = currentTheme();
  backdrop.innerHTML = `
    <div class="sheet" role="dialog" aria-modal="true" aria-labelledby="settings-title">
      <div class="sheet-handle" aria-hidden="true"></div>
      <div class="sheet-header">
        <h2 class="sheet-title" id="settings-title">Settings</h2>
        <button class="sheet-close" data-close="1" aria-label="Close settings">${icons.close(20)}</button>
      </div>
      <fieldset class="segmented-field">
        <legend>Theme</legend>
        <div class="segmented-options">
          ${THEMES.map(
            (theme) => `
            <label>
              <input type="radio" name="theme" value="${theme.id}" ${theme.id === active ? 'checked' : ''} />
              <span>${theme.label}</span>
            </label>`
          ).join('')}
        </div>
      </fieldset>
    </div>
  `;

  const close = () => {
    document.removeEventListener('keydown', onKeyDown);
    window.removeEventListener('hashchange', close);
    backdrop.remove();
    opener?.focus();
  };
  const onKeyDown = (event: KeyboardEvent) => {
    if (event.key === 'Escape') close();
  };

  backdrop.addEventListener('click', (event) => {
    const target = event.target as HTMLElement;
    if (target === backdrop || target.closest('[data-close]')) close();
  });
  backdrop.addEventListener('change', (event) => {
    const value = (event.target as HTMLInputElement).value;
    if (isThemeId(value)) applyTheme(value);
  });
  document.addEventListener('keydown', onKeyDown);
  window.addEventListener('hashchange', close);

  document.body.appendChild(backdrop);
  backdrop.querySelector<HTMLInputElement>('input:checked')?.focus();
  return close;
}
