import { openSheet } from './sheet.ts';
import { THEMES, applyTheme, currentTheme, isThemeId } from './theme.ts';

export function openSettingsSheet(): void {
  const { body } = openSheet('Settings');
  const active = currentTheme();
  body.innerHTML = `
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
  `;
  body.addEventListener('change', (event) => {
    const value = (event.target as HTMLInputElement).value;
    if (isThemeId(value)) applyTheme(value);
  });
}
