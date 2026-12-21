import assert from 'node:assert/strict';
import test from 'node:test';
import { THUMBNAIL_MISSING, isPublishedSite, thumbnailImg, watchForStalePictures } from '../src/ui/thumbnail.ts';

test('a missing picture hides its tile and tells the page', () => {
  const html = thumbnailImg({ thumbnail: './thumbnails/slick-4373-magneto-33969c7.png' }, '');
  assert.match(html, /src="\.\/thumbnails\/slick-4373-magneto-33969c7\.png"/);
  assert.match(html, /visibility='hidden'/);
  assert.ok(html.includes(`new Event('${THUMBNAIL_MISSING}')`));
  assert.match(html, /loading="lazy"/);
  assert.ok(!thumbnailImg({ thumbnail: 'x.png' }, 'a', true).includes('loading='));
});

test('only the published site offers a reload', () => {
  assert.equal(isPublishedSite('gideonamani.github.io'), true);
  for (const host of ['localhost', '127.0.0.1', '']) assert.equal(isPublishedSite(host), false);
});

function fakeWindow(hostname) {
  const listeners = new Map();
  let reloads = 0;
  return {
    location: { hostname, reload: () => { reloads += 1; } },
    addEventListener: (type, fn) => listeners.set(type, fn),
    removeEventListener: (type) => listeners.delete(type),
    fire: (type) => listeners.get(type)?.(),
    has: (type) => listeners.has(type),
    get reloads() { return reloads; },
  };
}

function fakeNote() {
  let click;
  return { hidden: true, isConnected: true, querySelector: () => ({ addEventListener: (_t, fn) => { click = fn; } }),
    click: () => click() };
}

test('the notice appears after a failed picture and reloads on its button', () => {
  const win = fakeWindow('gideonamani.github.io');
  const note = fakeNote();
  watchForStalePictures(note, win);
  assert.equal(note.hidden, true);
  win.fire(THUMBNAIL_MISSING);
  assert.equal(note.hidden, false);
  note.click();
  assert.equal(win.reloads, 1);
});

test('local development and a page that has moved on are left alone', () => {
  const local = fakeWindow('localhost');
  watchForStalePictures(fakeNote(), local);
  assert.equal(local.has(THUMBNAIL_MISSING), false);
  const win = fakeWindow('gideonamani.github.io');
  const note = fakeNote();
  watchForStalePictures(note, win);
  note.isConnected = false;
  win.fire(THUMBNAIL_MISSING);
  assert.equal(note.hidden, true);
  assert.equal(win.has(THUMBNAIL_MISSING), false);
});
