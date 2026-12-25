import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { cardHtml, cardTags, HOME_CARD, sharePageHtml, sharePages } from '../scripts/share-cards.mjs';
import { readFigures } from '../scripts/ipc-figures.mjs';
import { shareLink, sharePageOf } from '../src/share-link.ts';
import { TAGLINES } from '../src/ui/home-view.ts';

const index = fs.readFileSync(new URL('../index.html', import.meta.url), 'utf8');

test("Home's card says what Home says", () => {
  assert.ok(TAGLINES.includes(HOME_CARD.heading));
  assert.ok(index.includes(`content="${HOME_CARD.text}"`));
  assert.equal(index.match(/<!-- share-card:/g).length, 1);
});

test('the tags carry the card, with complete addresses and safe text', () => {
  const tags = cardTags({ ...HOME_CARD, title: 'A "B" <C>' }, { url: 'https://example.org/medis/', image: 'https://example.org/medis/share/a.jpg' });
  assert.match(tags, /property="og:title" content="A &quot;B&quot; &lt;C&gt;"/);
  assert.match(tags, /property="og:image" content="https:\/\/example\.org\/medis\/share\/a\.jpg"/);
  assert.match(tags, /name="twitter:card" content="summary_large_image"/);
  assert.ok(cardHtml({ ...HOME_CARD, heading: '<b>' }, '', {}).includes('&lt;b&gt;'));
});

const { models } = JSON.parse(fs.readFileSync(new URL('../registry/models.json', import.meta.url), 'utf8'));
const figures = readFigures();
const pages = sharePages(models, figures);
const app = 'https://example.org/medis/';

test('every page the Share buttons name exists, and leads back to that page', () => {
  for (const hash of ['#/library', '#/manuals', '#/arcade', '#/arcade/teardown', '#/ipc/lycoming-o320-d2j', '#/ipc/lycoming-o320-d2j/fig04-crankshaft-assembly?explode=1']) {
    assert.ok(pages[sharePageOf(hash)], hash);
  }
  for (const { id } of models) for (const view of ['model', 'viewer']) assert.ok(pages[sharePageOf(`#/${view}/${id}`)], id);
  for (const [name, card] of Object.entries(pages)) assert.ok(pages[sharePageOf(card.to)] === card, name);
});

test('a shared link keeps the exact view after the #', () => {
  const hash = '#/viewer/lycoming-o320-d2j?v=1&cam=1,2,3|0,0,0&hid=abc';
  const link = new URL(shareLink(app + hash, true));
  assert.equal(link.pathname, '/medis/share/lycoming-o320-d2j/');
  assert.equal(link.hash, new URL(app + hash).hash);
  assert.equal(new URL(shareLink(`${app}index.html#/library`, true)).pathname, '/medis/share/library/');
});

test('Home, unlisted pages and unpublished copies share their own address', () => {
  for (const hash of ['#/home', '#/pipeline', '#/about', '']) assert.equal(shareLink(app + hash, true), app + hash);
  assert.equal(shareLink(`${app}#/library`, false), `${app}#/library`);
});

test('a share page sends people on, with what followed the # or to its own place', () => {
  const goes = (hash, page = 'lycoming-o320-d2j') => {
    const script = sharePageHtml(page, pages[page], '').match(/<script>(.*?)<\/script>/s)[1];
    let to;
    new Function('location', script)({ hash, replace: (url) => (to = url) });
    return new URL(to, `${app}share/${page}/`).toString();
  };
  assert.equal(goes(''), `${app}#/model/lycoming-o320-d2j`);
  const figure = 'lycoming-o320-e2d/fig17-fuel-pump';
  assert.equal(goes('', figure), `${app}#/ipc/${figure}`);
  assert.equal(goes('#/viewer/lycoming-o320-d2j?v=1'), `${app}#/viewer/lycoming-o320-d2j?v=1`);
});

test('every figure of the catalogue has a card that names it', () => {
  // The app lists its figures by hand: each must have a page, or its Share button leads nowhere.
  const catalogue = fs.readFileSync(new URL('../src/ipc/ipc-catalog.ts', import.meta.url), 'utf8');
  assert.equal(catalogue.match(/ipc\/figures\/[\w-]+\.json/g).length, figures.length);
  for (const { engineId, figureId } of figures) assert.ok(pages[`${engineId}/${figureId}`], figureId);
  const crankshaft = pages['lycoming-o320-d2j/fig04-crankshaft-assembly'];
  assert.equal(crankshaft.heading, 'Crankshaft Assembly and Related Parts');
  assert.equal(crankshaft.text, 'O-320-D2J parts catalogue, Figure 4. Every callout leads to its part number.');
  assert.equal(pages['lycoming-o320-d2j/power-section-assembly'].heading, 'Power Section');
});
