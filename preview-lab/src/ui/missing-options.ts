import { missingOptions, setMissingOptions, type MissingOptions } from '../arcade/arcade-store.ts';
import { buzz, canVibrate } from './haptics.ts';
import { openSheet } from './sheet.ts';

const FIELDS: { key: keyof MissingOptions; title: string; labels: Record<string, string> }[] = [
  { key: 'nameSize', title: 'Name in the tray', labels: { small: 'Small', large: 'Larger' } },
  { key: 'dragName', title: 'Name while dragging', labels: { short: 'At first', always: 'Always', off: 'Off' } },
  { key: 'vibration', title: 'Vibration', labels: { both: 'Right and wrong', right: 'Only right', off: 'Off' } },
];

/** How Missing Parts looks and responds, kept on this device. */
export function openMissingOptions(onChange: (options: MissingOptions) => void): void {
  const { body } = openSheet('Options');
  const now = missingOptions();
  body.classList.add('missing-options');
  body.innerHTML = FIELDS.map(({ key, title, labels }) => `
    <fieldset class="segmented-field">
      <legend>${title}</legend>
      <div class="segmented-options">
        ${Object.entries(labels).map(([value, label]) => `
          <label>
            <input type="radio" name="${key}" value="${value}" ${now[key] === value ? 'checked' : ''} />
            <span>${label}</span>
          </label>`).join('')}
      </div>
    </fieldset>`).join('')
    + (canVibrate() ? '' : '<p>This browser may not let a web page vibrate the phone.</p>');
  body.addEventListener('change', (event) => {
    const input = event.target as HTMLInputElement;
    const options = { ...missingOptions(), [input.name]: input.value } as MissingOptions;
    setMissingOptions(options);
    if (input.name === 'vibration' && options.vibration !== 'off') buzz(true);
    onChange(options);
  });
}
