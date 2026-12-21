import type { PreviewModelEntry } from '../types/registry.ts';
import { escapeHtml } from './html.ts';

/** Fired on window when a model picture fails to load. */
export const THUMBNAIL_MISSING = 'medis:thumbnail-missing';

/**
 * The model's library picture. The deploy keeps only the current bake's thumbnails, so a page opened before a newer
 * bake asks for files the site no longer has. A failed picture leaves its tile blank, as before, and tells the page,
 * which can offer a reload (`staleNotice`).
 */
export function thumbnailImg(model: PreviewModelEntry, alt: string, eager = false): string {
  return `<img src="${escapeHtml(model.thumbnail)}" alt="${escapeHtml(alt)}"${eager ? '' : ' loading="lazy"'} onerror="this.style.visibility='hidden';window.dispatchEvent(new Event('${THUMBNAIL_MISSING}'))" />`;
}

/** True on the published site; local development keeps its blank tiles (run `npm run fetch:assets`). */
export function isPublishedSite(hostname: string): boolean {
  return !['localhost', '127.0.0.1', '[::1]', ''].includes(hostname);
}

/** The notice shown above the model list when its pictures are older than the site. */
export const STALE_NOTICE_HTML = `
  <div class="stale-note" role="status" hidden>
    <span>A newer version was published while this page was open.</span>
    <button class="button-primary" type="button" data-reload>Reload</button>
  </div>`;

/** Show `note` (built from STALE_NOTICE_HTML) once a picture on this page fails to load. */
export function watchForStalePictures(note: HTMLElement, win: Window = window): void {
  if (!isPublishedSite(win.location.hostname)) return;
  note.querySelector('[data-reload]')?.addEventListener('click', () => win.location.reload());
  const show = () => {
    if (!note.isConnected) {
      win.removeEventListener(THUMBNAIL_MISSING, show);
      return;
    }
    note.hidden = false;
  };
  win.addEventListener(THUMBNAIL_MISSING, show);
}
