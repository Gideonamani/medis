import {
  askBigDownloads,
  clearSavedData,
  reduceMotion,
  reportsMobileData,
  setAskBigDownloads,
  setReduceMotion,
  applyMotionPreference,
} from './preferences.ts';
import { showGestureGuide } from './gesture-guide.ts';
import { openSheet } from './sheet.ts';
import { DEFAULT_THEME, THEMES, applyTheme, currentTheme, isThemeId } from './theme.ts';
import { icons } from './icons.ts';
import { showToast } from './toast.ts';

export function openSettingsSheet(): void {
  const { body, close } = openSheet('Settings');
  const active = currentTheme();
  const toggle = (name: string, on: boolean, title: string, note: string) => `
    <button class="menu-row" role="switch" aria-checked="${on}" data-setting="${name}">
      <span class="menu-row-text">${title}<small>${note}</small></span>
      <span class="switch" aria-hidden="true"></span>
    </button>`;

  body.innerHTML = `
    <div class="menu-list">
      <button class="menu-row" data-setting="help">
        <span class="menu-row-text">How to move around<small>Gestures for a touchscreen, a mouse and a touchpad</small></span>
        ${icons.chevron(18)}
      </button>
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
    <h3 class="sheet-subtitle">Motion and data</h3>
    <div class="menu-list">
      ${toggle('motion', reduceMotion(), 'Reduce motion', 'Camera views change without gliding')}
      ${toggle(
        'download',
        askBigDownloads(),
        'Ask before big downloads',
        reportsMobileData() ? 'Over 5 MB on mobile data' : 'This browser does not say when it is on mobile data'
      )}
      <button class="menu-row" data-setting="clear">
        <span class="menu-row-text">Clear saved data<small>Theme, settings, Arcade scores and the gesture guide on this device</small></span>
      </button>
    </div>
  `;

  body.addEventListener('change', (event) => {
    const value = (event.target as HTMLInputElement).value;
    if (isThemeId(value)) applyTheme(value);
  });
  body.addEventListener('click', (event) => {
    const row = (event.target as HTMLElement).closest<HTMLElement>('[data-setting]');
    if (!row) return;
    if (row.dataset.setting === 'help') {
      close();
      showGestureGuide();
      return;
    }
    if (row.dataset.setting === 'clear') {
      clearSavedData();
      applyTheme(DEFAULT_THEME, false);
      applyMotionPreference();
      close();
      showToast('Saved data cleared');
      return;
    }
    const on = row.getAttribute('aria-checked') !== 'true';
    row.setAttribute('aria-checked', String(on));
    if (row.dataset.setting === 'motion') setReduceMotion(on);
    else setAskBigDownloads(on);
  });
}
