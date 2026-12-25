/** What a link to the Preview Lab shows in WhatsApp and similar apps: the words, the drawing and the tags (issue #501). */
import { figurePicture } from './home-picture-recipes.mjs';
import { RETIRED_MODELS } from '../src/retired-models.ts';
import { shortName } from '../src/ui/model-text.ts';

export const CARD = { width: 1200, height: 630 };
/** WhatsApp leaves out a picture that is much heavier than this. */
export const MAX_CARD_BYTES = 300 * 1024;

/** One fixed tagline: apps keep a copy of the card, so it cannot change per visit as Home's does. */
export const HOME_CARD = {
  title: 'MEDIS: Pop the cowling',
  heading: 'Pop the cowling',
  text: 'Open, slice, run and rebuild engines in 3D.',
  alt: 'A Cessna 172P engine bay with the cowling off',
  picture: 'open',
};

/** The pages with a card of their own, by the name src/share-link.ts gives them. `to` is where the page leads. */
export function sharePages(models, figures) {
  const pages = {
    library: {
      to: '#/library', title: 'MEDIS model library', heading: 'Model library',
      text: `${models.length} engines, powerplants and accessories to take apart in 3D.`,
      alt: 'A Cessna 172P powerplant, exploded', picture: 'exploded',
    },
    manuals: {
      to: '#/manuals', title: 'Parts catalogues in 3D', heading: 'Parts catalogues in 3D',
      text: 'Turn, zoom and explode each figure. Every callout leads to its part number.',
      alt: 'Four parts catalogue figures with numbered callouts', picture: 'catalogue', panel: '#f4f1eb',
    },
    arcade: {
      to: '#/arcade', title: 'MEDIS Arcade', heading: 'Arcade',
      text: 'Find parts, answer quizzes and take components apart.',
      alt: 'An alternator, a starter and a magneto, each taken apart', picture: 'dissect',
    },
  };
  for (const model of models) {
    const name = shortName(model);
    pages[model.id] = {
      to: `#/model/${encodeURIComponent(model.id)}`, title: `${name} in 3D`, heading: name,
      text: `${model.metrics.partsCount.toLocaleString('en-US')} parts you can open, slice and run.`,
      alt: name, model,
    };
  }
  for (const figure of figures) {
    const model = models.find(({ id }) => id === figure.engineId);
    if (!model) continue;
    // "Figure 4 — Crankshaft Assembly", or for a combined view "Power Section — Crankcase, Crankshaft & Camshaft".
    const [first, rest] = figure.title.split(/\s*—\s*/);
    const single = /^Figure\b/.test(first) && rest;
    const name = single ? rest : first;
    const catalogue = `${shortName(model).replace(/^Lycoming /, '')} parts catalogue${single ? `, ${first}` : ''}`;
    pages[`${figure.engineId}/${figure.figureId}`] = {
      to: `#/ipc/${encodeURIComponent(figure.engineId)}/${encodeURIComponent(figure.figureId)}`,
      title: `${name}: ${catalogue}`, heading: name,
      text: `${catalogue}. Every callout leads to its part number.`,
      alt: `${name}, with numbered callouts`, picture: figurePicture(figure), panel: '#f4f1eb',
    };
  }
  // A link shared before a model's card was replaced keeps working.
  for (const [old, current] of Object.entries(RETIRED_MODELS)) if (pages[current]) pages[old] ??= pages[current];
  return pages;
}

/** The small page behind a share address: the card for the apps, and the way on for people. */
export function sharePageHtml(page, card, tags) {
  const app = '../'.repeat(page.split('/').length + 1);
  // From share/<page>/ to the app. What follows the # says exactly what to open; without it, the page's own place.
  return `<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>${escapeHtml(card.title)}</title>
    <meta name="description" content="${escapeHtml(card.text)}" />
    ${tags}
    <script>location.replace('${app}' + (location.hash.length > 1 ? location.hash : ${JSON.stringify(card.to)}));</script>
  </head>
  <body><a href="${app}${escapeHtml(card.to)}">Open ${escapeHtml(card.title)}</a></body>
</html>
`;
}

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

/** Keeps designations such as O-320-D2J on one line. */
const unbroken = (text) => escapeHtml(text).replace(/\S*\d\S*/g, (word) => (word.includes('-') ? `<span class="whole">${word}</span>` : word));

/** The card as a page to photograph. `picture` and the fonts are data addresses, so nothing is left to load. */
export function cardHtml(card, picture, fonts) {
  const faces = Object.entries(fonts).map(([weight, src]) => `@font-face{font-family:Roboto;font-weight:${weight};src:url(${src})}`);
  return `<!doctype html><meta charset="utf-8"><style>${faces.join('')}
*{box-sizing:border-box;margin:0}
body{position:relative;width:${CARD.width}px;height:${CARD.height}px;overflow:hidden;background:#082028;color:#f2fbfa;font-family:Roboto}
.brand{position:absolute;left:64px;top:52px;font-size:30px;font-weight:500}
.brand span{margin-left:12px;font-weight:400;opacity:.7}
.words{position:absolute;left:64px;top:140px;bottom:60px;width:500px;display:flex;flex-direction:column;justify-content:center}
h1{font-size:92px;font-weight:500;line-height:1.05;letter-spacing:-.02em;text-wrap:balance}
.whole{white-space:nowrap}
p{margin-top:24px;font-size:34px;line-height:1.35;opacity:.82;text-wrap:balance}
.picture{position:absolute;left:584px;right:28px;top:12px;bottom:12px}
.picture img{width:100%;height:100%;object-fit:contain}
.picture.panel{left:600px;right:0;top:0;bottom:0;padding:16px;background:${card.panel}}
.panel+.words{width:480px}
</style><div class="brand">MEDIS<span>Preview Lab</span></div>
<div class="picture${card.panel ? ' panel' : ''}"><img src="${picture}" alt=""></div>
<div class="words"><h1>${unbroken(card.heading)}</h1><p>${escapeHtml(card.text)}</p></div>`;
}
