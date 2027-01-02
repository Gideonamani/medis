/// <reference types="vite/client" />
import { currentModelId } from './retired-models.ts';

/**
 * Chat apps never see the part of an address after `#`, so every link to the app itself shows Home's card. Each page
 * worth sharing also has a small page of its own, `share/<page>/`, made by scripts/build-share-cards.mjs: it carries
 * that page's card and sends people on to whatever follows the `#`.
 */
export function sharePageOf(hash: string): string | null {
  const [section, id, figure] = hash.replace(/^#\/?/, '').split('?')[0].split('/');
  if ((section === 'model' || section === 'viewer') && id) return currentModelId(decodeURIComponent(id));
  if (section === 'library' || section === 'manuals' || section === 'arcade') return section;
  if (section === 'ipc') return id && figure ? `${decodeURIComponent(id)}/${decodeURIComponent(figure)}` : 'manuals';
  return null;
}

/** The address to share for a page of the app, given that page's own address. */
export function shareLink(href: string, published: boolean = import.meta.env?.PROD ?? false): string {
  const page = sharePageOf(new URL(href).hash);
  // The share pages exist only on the published site.
  if (!published || !page || import.meta.env?.MODE === 'review') return href;
  const url = new URL(`share/${page.split('/').map(encodeURIComponent).join('/')}/`, href);
  url.hash = new URL(href).hash;
  return url.toString();
}
