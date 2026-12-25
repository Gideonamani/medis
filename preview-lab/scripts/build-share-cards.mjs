#!/usr/bin/env node
/**
 * Draws the share cards into the built site (issue #501). Run after `npm run fetch:assets` and `npm run build`:
 *
 *   node scripts/build-share-cards.mjs
 *
 * The cards are made from pictures that are fetched for the site anyway, so they follow the models and nothing is
 * stored. A card's file name carries its hash: apps that kept an older picture fetch the new one.
 *
 * SITE_URL is the address the site is served from; CHROME_PATH names the browser, else the installed Chrome is used.
 */
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright-core';
import { CARD, cardHtml, cardTags, HOME_CARD, MAX_CARD_BYTES } from './share-cards.mjs';

const LAB = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const DIST = path.join(LAB, 'dist');
const SITE = `${(process.env.SITE_URL ?? 'https://gideonamani.github.io/medis').replace(/\/$/, '')}/`;
const MARK = /<!-- share-card:.*?-->/s;

const { pictures } = JSON.parse(fs.readFileSync(path.join(LAB, 'registry', 'home-pictures.json'), 'utf8'));
const dataUrl = (file, type) => `data:${type};base64,${fs.readFileSync(file).toString('base64')}`;
const thumbnail = (file) => dataUrl(path.join(LAB, 'public', 'thumbnails', file), 'image/webp');
const fonts = Object.fromEntries([400, 500].map((weight) =>
  [weight, dataUrl(path.join(LAB, 'node_modules', '@fontsource', 'roboto', 'files', `roboto-latin-${weight}-normal.woff2`), 'font/woff2')]));

const browser = await chromium.launch(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : { channel: 'chrome' });

/** Draws a card into dist/share/ and returns its complete address. */
async function draw(name, card, picture) {
  const page = await browser.newPage({ viewport: CARD });
  try {
    await page.setContent(cardHtml(card, picture, fonts));
    const fits = await page.evaluate(async () => {
      await document.fonts.ready;
      await Promise.all([...document.images].map((image) => image.decode()));
      const words = document.querySelector('.words');
      return words.scrollWidth <= words.clientWidth && words.scrollHeight <= words.clientHeight;
    });
    if (!fits) throw new Error(`${name}: the words do not fit on the card`);
    const jpeg = await page.screenshot({ type: 'jpeg', quality: 84 });
    if (jpeg.length > MAX_CARD_BYTES) throw new Error(`${name}: ${jpeg.length} bytes is too heavy for a share card`);
    const file = `share/${name}-${crypto.createHash('sha256').update(jpeg).digest('hex').slice(0, 8)}.jpg`;
    fs.writeFileSync(path.join(DIST, file), jpeg);
    console.log(`  [card]  ${file} (${Math.round(jpeg.length / 1024)} KB)`);
    return SITE + file;
  } finally {
    await page.close();
  }
}

try {
  fs.rmSync(path.join(DIST, 'share'), { recursive: true, force: true });
  fs.mkdirSync(path.join(DIST, 'share'), { recursive: true });
  const index = path.join(DIST, 'index.html');
  const html = fs.readFileSync(index, 'utf8');
  if (!MARK.test(html)) throw new Error('dist/index.html has no share-card mark: run `npm run build` first');
  const image = await draw('home', HOME_CARD, thumbnail(pictures.open.file));
  fs.writeFileSync(index, html.replace(MARK, () => cardTags(HOME_CARD, { url: SITE, image })));
} finally {
  await browser.close();
}
