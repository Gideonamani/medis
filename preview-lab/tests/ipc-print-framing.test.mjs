import test from 'node:test';
import assert from 'node:assert/strict';
import { fitPrintCamera } from '../src/ipc/print-framing.ts';

// Looking along -Z from 1 m: the half view is tan(20°) = 0.364 m high.
const camera = { projection: 'orthographic', pos: [0, 0, 1], target: [0, 0, 0], up: [0, 1, 0], zoom: 1 };
const none = { top: 0, right: 0, bottom: 0, left: 0 };
const wide = { width: 1600, height: 800, fovDeg: 40, insets: none };
const phone = { width: 400, height: 800, fovDeg: 40, insets: none };
const half = Math.tan((20 * Math.PI) / 180);
const box = (x0, x1, y0, y1) => [x0, y0, 0, x1, y1, 0];
const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-9, `${a} is not ${b}`);

test('a figure that already shows whole keeps its own framing', () => {
  assert.equal(fitPrintCamera(camera, box(-0.6, 0.6, -0.3, 0.3), wide), camera);
});

test('a wide figure on a phone backs off and centres, with direction and zoom unchanged', () => {
  const fitted = fitPrintCamera(camera, box(-0.5, 0.7, -0.1, 0.1), phone);
  near(fitted.target[0], 0.1);
  near(fitted.pos[0], 0.1);
  near(fitted.pos[2] * half * 0.5, 0.6);
  assert.equal(fitted.zoom, 1);
});

test('a part under the toolbar slides clear of it without a change of size', () => {
  const insets = { ...none, top: 80 };
  const fitted = fitPrintCamera(camera, box(-0.1, 0.1, 0, 0.35), { ...wide, insets });
  near(fitted.pos[2], 1);
  near(0.35 - fitted.target[1], half * 0.8);
});

test('a zoomed figure fits its zoomed view', () => {
  const fitted = fitPrintCamera({ ...camera, zoom: 2 }, box(-0.2, 0.2, -0.36, 0.36), wide);
  assert.equal(fitted.zoom, 2);
  near((fitted.pos[2] * half) / 2, 0.36);
});

test('a hidden stage or a figure without parts keeps the figure\'s framing', () => {
  assert.equal(fitPrintCamera(camera, [], phone), camera);
  assert.equal(fitPrintCamera(camera, box(-9, 9, -9, 9), { ...phone, insets: { ...none, left: 300, right: 300 } }), camera);
});

test('fill closes in on parts that leave room, centres them, and stops before one small part fills the screen', () => {
  const camera = { projection: 'orthographic', pos: [0, 0, 10], target: [0, 0, 0], up: [0, 1, 0], zoom: 1 };
  const view = { width: 400, height: 400, fovDeg: 90, insets: { top: 0, right: 0, bottom: 0, left: 0 }, fill: true };
  const wide = fitPrintCamera(camera, [1, 0, 0, 13, 0, 0], view);
  assert.ok(Math.abs(wide.target[0] - 7) < 1e-9);
  assert.ok(Math.abs(wide.pos[2] - 6) < 1e-9, 'half of 12 wide at 90 degrees');
  const small = fitPrintCamera(camera, [0, 0, 0, 0.1, 0, 0], view);
  assert.ok(Math.abs(small.pos[2] - 4) < 1e-9);
});
