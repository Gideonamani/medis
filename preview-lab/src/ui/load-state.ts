import { AssetHttpError } from '../assets/asset-error.ts';
import { escapeHtml, formatMb } from './html.ts';
import { icons } from './icons.ts';
import { askBigDownloads, needsDownloadConsent, onMobileData } from './preferences.ts';

/** Models already agreed to in this visit, so moving between pages does not ask again. */
const agreed = new Set<string>();

/**
 * Asks before a large download on mobile data. Resolves true when the download may start;
 * the overlay gets its loading card back first.
 */
export function confirmDownload(
  overlay: HTMLElement,
  modelId: string,
  bytes: number,
  onWait: () => void
): Promise<boolean> {
  if (agreed.has(modelId) || !needsDownloadConsent(bytes, askBigDownloads(), onMobileData())) {
    return Promise.resolve(true);
  }
  const loading = overlay.innerHTML;
  const size = formatMb(bytes);
  overlay.classList.add('is-state');
  overlay.innerHTML = `
    <div class="load-state">
      ${icons.download(24)}
      <h2>Download ${size}?</h2>
      <p>You're on mobile data. This model is ${size}.</p>
      <button class="button-primary" data-go="1">Download and open</button>
      <button class="text-button" data-wait="1">Wait for Wi-Fi</button>
    </div>
  `;
  return new Promise((resolve) => {
    overlay.querySelector('[data-go]')!.addEventListener('click', () => {
      agreed.add(modelId);
      overlay.classList.remove('is-state');
      overlay.innerHTML = loading;
      resolve(true);
    });
    overlay.querySelector('[data-wait]')!.addEventListener('click', () => {
      resolve(false);
      onWait();
    });
  });
}

/** Replaces the loading card with what went wrong and what to do about it. */
export function showLoadError(
  overlay: HTMLElement,
  options: { error: unknown; repository: string; onRetry: () => void }
): void {
  const detail = options.error instanceof Error ? options.error.message : String(options.error);
  const offline = navigator.onLine === false;
  const local = /^(localhost|127\.0\.0\.1|\[::1\])$/.test(window.location.hostname);
  // On the published site a missing file means this page is older than the models, so retrying
  // asks for the same missing file. Reloading fetches the page that knows the new names.
  const stale = !offline && !local && options.error instanceof AssetHttpError && options.error.status === 404;
  overlay.classList.add('is-state');
  overlay.innerHTML = `
    <div class="load-state" role="alert">
      ${icons.alert(24)}
      <h2>${offline ? "You're offline" : "Couldn't load this model"}</h2>
      <p>${offline ? 'Connect to the internet to open models and catalogues.' : stale ? 'A newer version was published while this page was open. Reload to get it.' : 'Check your connection and try again.'}</p>
      <button class="button-primary" data-retry="1">${stale ? 'Reload' : 'Try again'}</button>
      ${
        offline
          ? ''
          : `<a class="text-button" href="https://github.com/${escapeHtml(options.repository)}/issues/new/choose" target="_blank" rel="noopener">Report an issue</a>`
      }
      <details>
        <summary>What went wrong</summary>
        <p>${escapeHtml(detail)}</p>
        ${local ? '<p>For local development, run <code>npm run fetch:assets</code> in <code>preview-lab/</code>.</p>' : ''}
      </details>
    </div>
  `;
  overlay.querySelector('[data-retry]')!.addEventListener('click', stale ? () => window.location.reload() : options.onRetry);
}
