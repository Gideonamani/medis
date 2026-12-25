/** What a link to the Preview Lab shows in WhatsApp and similar apps: the words, the drawing and the tags (issue #501). */

export const CARD = { width: 1200, height: 630 };
/** WhatsApp leaves out a picture that is much heavier than this. */
export const MAX_CARD_BYTES = 300 * 1024;

/** One fixed tagline: apps keep a copy of the card, so it cannot change per visit as Home's does. */
export const HOME_CARD = {
  title: 'MEDIS: Pop the cowling',
  heading: 'Pop the cowling',
  text: 'Open, slice, run and rebuild engines in 3D.',
  alt: 'A Cessna 172P engine bay with the cowling off',
};

export const escapeHtml = (text) =>
  String(text).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);

/** The tags for one page. Every address in them must be complete: the apps do not resolve relative ones. */
export function cardTags(card, { url, image }) {
  const tags = [
    ['property', 'og:type', 'website'],
    ['property', 'og:site_name', 'MEDIS Preview Lab'],
    ['property', 'og:title', card.title],
    ['property', 'og:description', card.text],
    ['property', 'og:url', url],
    ['property', 'og:image', image],
    ['property', 'og:image:type', 'image/jpeg'],
    ['property', 'og:image:width', CARD.width],
    ['property', 'og:image:height', CARD.height],
    ['property', 'og:image:alt', card.alt],
    ['name', 'twitter:card', 'summary_large_image'],
  ];
  return tags.map(([kind, name, content]) => `<meta ${kind}="${name}" content="${escapeHtml(content)}" />`).join('\n    ');
}

/** The card as a page to photograph. `picture` and the fonts are data addresses, so nothing is left to load. */
export function cardHtml(card, picture, fonts) {
  const faces = Object.entries(fonts).map(([weight, src]) => `@font-face{font-family:Roboto;font-weight:${weight};src:url(${src})}`);
  return `<!doctype html><meta charset="utf-8"><style>${faces.join('')}
*{box-sizing:border-box;margin:0}
body{position:relative;width:${CARD.width}px;height:${CARD.height}px;overflow:hidden;background:#082028;color:#f2fbfa;font-family:Roboto}
.brand{position:absolute;left:64px;top:52px;font-size:30px;font-weight:500}
.brand span{margin-left:12px;font-weight:400;opacity:.7}
.words{position:absolute;left:64px;top:140px;bottom:60px;width:500px;display:flex;flex-direction:column;justify-content:center}
h1{font-size:${card.heading.length > 16 ? 72 : 92}px;font-weight:500;line-height:1.05;letter-spacing:-.02em;text-wrap:balance}
p{margin-top:24px;font-size:34px;line-height:1.35;opacity:.82;text-wrap:balance}
.picture{position:absolute;left:584px;right:28px;top:12px;bottom:12px}
.picture img{width:100%;height:100%;object-fit:contain}
</style><div class="brand">MEDIS<span>Preview Lab</span></div>
<div class="words"><h1>${escapeHtml(card.heading)}</h1><p>${escapeHtml(card.text)}</p></div>
<div class="picture"><img src="${picture}" alt=""></div>`;
}
