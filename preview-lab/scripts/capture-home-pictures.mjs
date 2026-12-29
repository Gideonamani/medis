#!/usr/bin/env node
/**
 * Retakes the pictures on Home and on the share cards (registry/home-pictures.json) whose recipe changed or whose models look different (issues #490, #658).
 *
 *   node scripts/fetch-assets.mjs            # the models, first
 *   node scripts/capture-home-pictures.mjs --out ../build/home-pictures [--release-base URL] [--write] [--only id,id]
 *                                            [--all] [--commit SHA] [--summary FILE]
 *
 * Opens the published models in this app's own viewer, in a headless Chrome with software WebGL. Each shot is taken on
 * black and on white, which gives a transparent background that also holds for the see-through parts. A shot that is
 * blank, runs out of the frame, or names a clip or part the model no longer has is refused: that picture keeps its last
 * good version, is listed in the summary, and is tried again at the next bake. `--write` records the new files.
 *
 * CHROME_PATH names the browser; without it the installed Chrome is used.
 */
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { chromium } from 'playwright-core';
import { createServer } from 'vite';
import { readModelJson } from './glb-read.mjs';
import { allRecipes, duePictures, madeFrom, shotFault } from './home-picture-recipes.mjs';
import { readFigures } from './ipc-figures.mjs';

const LAB = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const PICTURES = path.join(LAB, 'registry', 'home-pictures.json');
const args = process.argv.slice(2);
const flag = (name) => args.includes(`--${name}`);
const option = (name) => (args.includes(`--${name}`) ? args[args.indexOf(`--${name}`) + 1] : undefined);

const out = path.resolve(option('out') ?? path.join(LAB, '..', 'build', 'home-pictures'));
const releaseBase = option('release-base')?.replace(/\/$/, '');
if (flag('write') && !releaseBase) throw new Error('--write needs --release-base: the pictures are downloaded from there');
const { models } = JSON.parse(fs.readFileSync(path.join(LAB, 'registry', 'models.json'), 'utf8'));
const registry = JSON.parse(fs.readFileSync(PICTURES, 'utf8'));
const commit = option('commit') ?? process.env.SHA ?? null;

const names = new Map();
const MODELS_DIR = pathToFileURL(path.join(LAB, 'public', 'assets', 'models') + path.sep);
/** The part names in a model, from its own file and, for an engine of a split family library, its family base. */
function partNames(model) {
  if (!names.has(model.id)) {
    const { nodes } = readModelJson(MODELS_DIR, model);
    names.set(model.id, nodes.map((n) => n.name).filter(Boolean));
  }
  return names.get(model.id);
}

function parts(model, pattern) {
  const found = partNames(model).filter((name) => pattern.test(name));
  if (!found.length) throw new Error(`${model.id} has no part that matches ${pattern}`);
  return Buffer.from(JSON.stringify(found)).toString('base64url');
}

function link(shot) {
  if (shot.figure) return `#/ipc/${shot.model}/${shot.figure}`;
  const model = models.find((m) => m.id === shot.model);
  if (shot.clip && !model.animations.some((a) => a.name === shot.clip)) throw new Error(`${model.id} has no clip "${shot.clip}"`);
  const query = ['v=1'];
  if (shot.cam) query.push(`cam=${shot.cam}`);
  if (shot.viz) query.push(`viz=${shot.viz}`);
  if (shot.clip) query.push(`anim=${shot.clip}:${shot.at}:0:0`);
  if (shot.section) query.push(`sec=${shot.section}`);
  if (shot.hide) query.push(`hid=${parts(model, shot.hide)}`);
  if (shot.only) query.push(`iso=${parts(model, shot.only)}`);
  return `#/viewer/${shot.model}?${query.join('&')}`;
}

/** Screenshots until two in a row are the same: loading, fades and the viewer's edge smoothing are then over. */
async function settled(page, clip) {
  let last = null;
  for (const end = Date.now() + 40_000; Date.now() < end;) {
    await page.waitForTimeout(900);
    const now = await page.screenshot({ clip, timeout: 60_000 });
    if (last?.equals(now)) return now;
    last = now;
  }
  throw new Error('the view did not come to rest');
}

/** One shot on black and on white, or a catalogue figure on its own paper. */
async function photograph(browser, base, shot) {
  const page = await browser.newPage(shot.figure
    ? { viewport: { width: shot.size?.[0] ?? 1000, height: shot.size?.[1] ?? 760 }, deviceScaleFactor: 1.5 }
    : { viewport: { width: 1100, height: (shot.height ?? 800) + 56 }, deviceScaleFactor: 1.6 });
  try {
    const errors = [];
    page.on('pageerror', (error) => errors.push(error.message));
    await page.addInitScript((colour) => {
      for (const [key, value] of [['theme', 'warm-light'], ['show-floor', '0'], ['orientation-marker', 'off'], ['selection-details', '0']]) {
        localStorage.setItem(`medis.${key}`, value);
      }
      if (!colour) return;
      const paint = (ground = colour) => document.documentElement?.style.setProperty('--surface-base', ground, 'important');
      paint();
      const early = new MutationObserver(() => {
        paint();
        early.disconnect();
      });
      early.observe(document, { childList: true });
      window.__SHOT_GROUND__ = paint;
    }, shot.figure ? null : '#000000');
    await page.goto(base + link(shot));
    if (shot.figure) await page.waitForSelector('[data-ipc-callouts-layer] > *', { state: 'attached', timeout: 90_000 });
    else await page.waitForFunction(() => window.__MEDIS_LAB__?.ready, null, { timeout: 90_000 });
    if (!shot.figure && !shot.cam) {
      // The view a model opens with can touch the frame: open it again from the same side, a little further back.
      const cam = await page.evaluate(() => {
        const { pos, target } = window.__MEDIS_LAB__.getCamera();
        delete window.__MEDIS_LAB__;
        return `${pos.map((v, i) => +(target[i] + (v - target[i]) * 1.3).toFixed(4)).join(',')}|${target.map((v) => +v.toFixed(4)).join(',')}`;
      });
      await page.evaluate((hash) => location.assign(hash), link({ ...shot, cam }));
      await page.waitForFunction(() => window.__MEDIS_LAB__?.ready, null, { timeout: 90_000 });
    }
    // Leave only the drawing: fade everything beside it, all the way up the page.
    const clip = await page.evaluate((isFigure) => {
      const biggest = [...document.querySelectorAll('canvas')].sort((a, b) => b.width - a.width)[0];
      const keep = '.ipc-canvas-host, .ipc-leaders-svg, .ipc-callouts-layer';
      for (let el = biggest; el !== document.body; el = el.parentElement) {
        for (const other of el.parentElement.children) {
          if (other !== el && !(isFigure && other.matches(keep))) other.style.setProperty('opacity', '0', 'important');
        }
      }
      const { x, y, width, height } = biggest.getBoundingClientRect();
      return { x, y, width, height };
    }, Boolean(shot.figure));
    const black = await settled(page, clip);
    let white = black;
    if (!shot.figure) {
      await page.evaluate(() => {
        window.__SHOT_GROUND__('#ffffff');
        window.dispatchEvent(new Event('medis:theme')); // THEME_EVENT: the viewer reads its backdrop again
      });
      white = await settled(page, clip);
    }
    if (errors.length) throw new Error(`the page reported: ${errors[0]}`);
    return { black: black.toString('base64'), white: white.toString('base64') };
  } finally {
    await page.close();
  }
}

/** Runs in the browser, which has the image tools: cuts each shot out, lays them out and returns the WebP. */
async function develop({ shots, max, sheet, paper }) {
  const load = async (data) => {
    const image = new Image();
    image.src = `data:image/png;base64,${data}`;
    await image.decode();
    return image;
  };
  const canvas = (w, h) => {
    const c = new OffscreenCanvas(w, h);
    const ctx = c.getContext('2d', { willReadFrequently: true });
    ctx.imageSmoothingQuality = 'high';
    return [c, ctx];
  };
  // Halve until close, so a big reduction stays sharp and free of jaggies.
  const scale = (source, w, h) => {
    let current = source;
    while (current.width > w * 2) {
      const [half, ctx] = canvas(Math.round(current.width / 2), Math.round(current.height / 2));
      ctx.drawImage(current, 0, 0, half.width, half.height);
      current = half;
    }
    const [result, ctx] = canvas(w, h);
    ctx.drawImage(current, 0, 0, w, h);
    return result;
  };
  const measured = [];
  const cutouts = [];
  let ground = null;
  for (const { black, white } of shots) {
    const [a, b] = [await load(black), await load(white)];
    const { width, height } = a;
    const [c, ctx] = canvas(width, height);
    ctx.drawImage(a, 0, 0);
    const image = ctx.getImageData(0, 0, width, height);
    ctx.drawImage(b, 0, 0);
    const light = ctx.getImageData(0, 0, width, height).data;
    const px = image.data;
    const paperColour = [px[0], px[1], px[2]];
    let [x0, y0, x1, y1, edge] = [width, height, -1, -1, 0];
    for (let y = 0, i = 0; y < height; y += 1) {
      for (let x = 0; x < width; x += 1, i += 4) {
        let strength;
        if (paper) {
          strength = Math.max(...paperColour.map((v, k) => Math.abs(px[i + k] - v))) > 12 ? 255 : 0;
        } else {
          const seen = 255 - (light[i] - px[i] + light[i + 1] - px[i + 1] + light[i + 2] - px[i + 2]) / 3;
          strength = seen < 3 ? 0 : Math.min(255, seen);
          for (let k = 0; k < 3; k += 1) px[i + k] = (px[i + k] * 255) / Math.max(strength, 1);
          px[i + 3] = strength;
        }
        if (!strength) continue;
        if (x < x0) x0 = x;
        if (x > x1) x1 = x;
        if (y < y0) y0 = y;
        if (y > y1) y1 = y;
        if ((x === 0 || y === 0 || x === width - 1 || y === height - 1) && strength > edge) edge = strength;
      }
    }
    if (x1 < 0) return { measured: [...measured, { edge: 0, cover: 0 }] };
    measured.push({ edge, cover: ((x1 - x0 + 1) * (y1 - y0 + 1)) / (width * height) });
    if (paper) ground ??= `rgb(${paperColour.join(' ')})`;
    ctx.putImageData(image, 0, 0);
    const [cut, cutCtx] = canvas(x1 - x0 + 1, y1 - y0 + 1);
    cutCtx.drawImage(c, -x0, -y0);
    cutouts.push(cut);
  }
  let result = cutouts[0];
  if (sheet) {
    const [page, ctx] = canvas(...sheet);
    if (ground) {
      ctx.fillStyle = ground;
      ctx.fillRect(0, 0, ...sheet);
    }
    cutouts.forEach((cut, i) => {
      const [x, y, w, h] = shots[i].box;
      const s = Math.min(w / cut.width, h / cut.height);
      const [cw, ch] = [Math.round(cut.width * s), Math.round(cut.height * s)];
      ctx.drawImage(scale(cut, cw, ch), x + Math.round((w - cw) / 2), y + Math.round((h - ch) / 2));
    });
    result = page;
  }
  const s = Math.min(1, max / Math.max(result.width, result.height));
  const [width, height] = [Math.round(result.width * s), Math.round(result.height * s)];
  const blob = await scale(result, width, height).convertToBlob({ type: 'image/webp', quality: 0.8 });
  const bytes = new Uint8Array(await blob.arrayBuffer());
  let text = '';
  for (let i = 0; i < bytes.length; i += 8192) text += String.fromCharCode(...bytes.subarray(i, i + 8192));
  return { measured, width, height, webp: btoa(text) };
}

async function take(browser, base, id, recipe) {
  const shots = [];
  for (const shot of recipe.shots) {
    shots.push({ ...(await photograph(browser, base, shot)), box: shot.box });
  }
  const page = await browser.newPage();
  try {
    const { measured, webp, width, height } = await page.evaluate(develop, { shots, max: recipe.max, sheet: recipe.sheet, paper: recipe.paper });
    measured.forEach((m, i) => {
      const fault = shotFault(m);
      if (fault) throw new Error(`${recipe.shots[i].figure ?? recipe.shots[i].model}: ${fault}`);
    });
    const data = Buffer.from(webp, 'base64');
    const sha256 = crypto.createHash('sha256').update(data).digest('hex');
    const file = `home-${id}-${sha256.slice(0, 8)}.webp`;
    fs.writeFileSync(path.join(out, file), data);
    return { file, bytes: data.length, sha256, width, height };
  } finally {
    await page.close();
  }
}

const only = option('only')?.split(',');
const figures = readFigures();
const due = (flag('all') ? Object.entries(allRecipes(models, figures)) : duePictures(registry.pictures, models, figures))
  .filter(([id]) => !only || only.includes(id));
const taken = {};
const failed = {};

if (due.length) {
  fs.mkdirSync(out, { recursive: true });
  const server = await createServer({ root: LAB, logLevel: 'error', server: { host: '127.0.0.1', port: 0, hmr: false, watch: null } });
  await server.listen();
  const base = `http://127.0.0.1:${server.httpServer.address().port}/`;
  const browser = await chromium.launch({
    ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : { channel: 'chrome' }),
    args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
  });
  try {
    const queue = [...due];
    await Promise.all(Array.from({ length: 3 }, async () => {
      for (let next = queue.shift(); next; next = queue.shift()) {
        const [id, recipe] = next;
        const start = Date.now();
        try {
          taken[id] = { ...(await take(browser, base, id, recipe)), madeFrom: madeFrom(recipe, models, figures) };
          console.log(`  [taken]  ${id} (${Math.round((Date.now() - start) / 1000)} s, ${Math.round(taken[id].bytes / 1024)} KB)`);
        } catch (error) {
          failed[id] = error.message.split('\n')[0];
          console.log(`::warning::Home picture "${id}" was not retaken, the last one stays: ${failed[id]}`);
        }
      }
    }));
  } finally {
    await browser.close();
    await server.close();
  }
}

if (flag('write') && Object.keys(taken).length) {
  for (const [id, picture] of Object.entries(taken)) {
    registry.pictures[id] = { ...picture, sourceCommit: commit, releaseUrl: `${releaseBase}/${picture.file}` };
  }
  fs.writeFileSync(PICTURES, `${JSON.stringify(registry, null, 2)}\n`);
}

const lines = [];
if (Object.keys(taken).length) lines.push(`Home pictures retaken: ${Object.keys(taken).join(', ')}.`);
for (const [id, why] of Object.entries(failed)) lines.push(`**Home picture not retaken, the last one stays:** ${id} (${why}).`);
if (!due.length) lines.push('Home pictures: all up to date.');
console.log(lines.join('\n'));
if (option('summary')) fs.writeFileSync(option('summary'), `${lines.join('\n\n')}\n`);
