import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { cardHtml, cardTags, HOME_CARD } from '../scripts/share-cards.mjs';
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
