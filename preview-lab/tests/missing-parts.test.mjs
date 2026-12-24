import test from 'node:test';
import assert from 'node:assert/strict';
import { BoxGeometry, Group, Mesh, PerspectiveCamera, Vector2, Vector3 } from 'three';
import { MissingRound, identify, missingParts, snapParts } from '../src/arcade/missing-parts.ts';
import { recordRound, EMPTY_STATS } from '../src/arcade/arcade-game.ts';
import { MISSING_CHOICES, missingOptions, setMissingOptions } from '../src/arcade/arcade-store.ts';
import { mateOffset, MissingPlay } from '../src/ui/missing-play.ts';
import { RearFade } from '../src/ui/rear-fade.ts';

test('each curated name resolves uniquely, with bounded tolerance and explicit aliases', () => {
  assert.ok(missingParts.length >= 10);
  for (const p of missingParts) assert.equal(identify(p.name), p.id);
  for (const name of [' STARTER ', 'starter-motor', 'strater', 'starterr', 'strter', 'stxrter']) {
    assert.equal(identify(name), 'starter');
  }
  assert.equal(identify('magneto'), 'magnetos');
  assert.equal(identify('left magneto'), 'magnetos');
  assert.equal(identify('gascolator'), 'fuel-strainer');
  for (const bad of ['', 'oil', 'start', 'mug', 'car', 'cooler', 'filter']) assert.equal(identify(bad), undefined);
});

test('recall credits once, ignores blanks and retains missed answers for review', () => {
  const r = new MissingRound('missing-recall', ['starter','battery']);
  r.guess('  ');
  assert.equal(r.tries, 3);
  assert.equal(r.guess('starter motor'), 'starter');
  for (const guess of ['starter', 'oil filter', 'airframe']) r.guess(guess);
  assert.equal(r.done, true);
  assert.equal(r.tries, 0);
  assert.equal(r.guess('battery'), undefined);
  assert.equal(r.score, 1);
  assert.deepEqual([...r.remaining], ['battery']);
});

test('snap rejects off-canvas drops, locks mounted parts and stores separate bests', () => {
  const r = new MissingRound('missing-snap', ['battery','starter']);
  for (const d of [Infinity, .101]) r.drop('battery', d, .1);
  assert.equal(r.misses, 2);
  assert.equal(r.drop('battery', .1, .1), 'battery');
  assert.equal(r.drop('battery', 0, .1), undefined);
  assert.equal(r.score, 1);
  r.drop('starter', 0, .1);
  assert.equal(r.done, true);
  let stats = recordRound(EMPTY_STATS, r.mode, r.score, '2026-12-20');
  stats = recordRound(stats, 'missing-recall', 8, '2026-12-20');
  assert.deepEqual(stats.best, {'missing-snap': 2, 'missing-recall': 8});
});

test('pointer rays respect the mounted plane after orbit and reject off-stage drops', () => {
  const camera = new PerspectiveCamera(45, 1.5, .01, 100);
  const anchor = new Vector3(1, 2, 0);
  camera.position.set(5, 6, 7);
  camera.lookAt(anchor);
  camera.updateMatrixWorld();
  assert.ok(mateOffset(camera, anchor, new Vector2()).length() < 1e-10);
  const off = mateOffset(camera, anchor, new Vector2(.5, 0));
  assert.ok(off.length() > 1);
  assert.ok(Math.abs(off.dot(camera.getWorldDirection(new Vector3()))) < 1e-10);
  assert.equal(mateOffset(camera, anchor, new Vector2(0, 1.1)), null);
});

test('each magneto is dragged to its own mount, and "magneto" still answers for both in Hard', () => {
  assert.equal(snapParts.length, missingParts.length + 1);
  for (const side of ['left', 'right']) {
    const part = snapParts.find(p => p.id === `magneto-${side}`);
    const other = side === 'left' ? 'right' : 'left';
    assert.match(`Slick_4371_${side}_main_frame`, part.match);
    assert.doesNotMatch(`Slick_4371_${other}_main_frame`, part.match);
  }
  assert.equal(new MissingRound('missing-snap', ['magneto-left', 'magneto-right']).total, 2);
  assert.throws(() => new MissingRound('missing-recall', ['magneto-left']));
  assert.throws(() => new MissingRound('missing-snap', ['magnetos']));
});

test('options fall back to their defaults one by one', t => {
  const store = new Map();
  const previous = Object.getOwnPropertyDescriptor(globalThis, 'localStorage');
  Object.defineProperty(globalThis, 'localStorage', { configurable: true, value: {
    getItem: k => store.get(k) ?? null, setItem: (k, v) => store.set(k, v),
  } });
  t.after(() => previous ? Object.defineProperty(globalThis, 'localStorage', previous) : delete globalThis.localStorage);
  const defaults = Object.fromEntries(Object.entries(MISSING_CHOICES).map(([k, v]) => [k, v[0]]));
  assert.deepEqual(missingOptions(), defaults);
  setMissingOptions({ ...defaults, vibration: 'off' });
  assert.deepEqual(missingOptions(), { ...defaults, vibration: 'off' });
  for (const [key] of store) store.set(key, '{"vibration":"loud","dragName":"always"}');
  assert.deepEqual(missingOptions(), { ...defaults, dragName: 'always' });
  for (const [key] of store) store.set(key, '{');
  assert.deepEqual(missingOptions(), defaults);
});

/** The real drag with the page and renderer stood in for. `visible` is how much of the mount shows. */
function dragSetup(t, { visible = 1, id = 'starter', others = {} } = {}) {
  const previous = { raf: globalThis.requestAnimationFrame, caf: globalThis.cancelAnimationFrame, window: globalThis.window };
  t.after(() => { globalThis.requestAnimationFrame = previous.raf; globalThis.cancelAnimationFrame = previous.caf; globalThis.window = previous.window; });
  const frames = [];
  globalThis.requestAnimationFrame = cb => frames.push(cb);
  globalThis.cancelAnimationFrame = () => {};
  // Reduced motion: the part is full size and seats at once.
  globalThis.window = { matchMedia: () => ({ matches: true }), setTimeout: () => 0 };
  const parent = new Group();
  parent.rotation.z = Math.PI / 3;
  parent.scale.setScalar(2);
  const meshes = [-1, 1].map(x => {
    const mesh = new Mesh(new BoxGeometry());
    mesh.position.x = x;
    parent.add(mesh);
    return mesh;
  });
  parent.updateMatrixWorld();
  const camera = new PerspectiveCamera(45, 1, .1, 100);
  camera.position.z = 10;
  camera.updateMatrixWorld();
  const classes = () => ({ add() {}, remove() {}, toggle() {} });
  const said = [], felt = [], held = [];
  const controls = { enabled: true, object: camera };
  const round = new MissingRound('missing-snap', [id, 'battery']);
  const play = Object.assign(Object.create(MissingPlay.prototype), {
    scene: {
      controls, requestRender() {}, setHeld: m => held.push(m?.length ?? 0), visibleShare: () => visible,
      canvas: { getBoundingClientRect: () => ({ left: 0, top: 0, width: 100, height: 100 }) },
    },
    fade: { apply() {}, restore() {}, clear: false, meshes: new Set() },
    panel: { querySelector: () => null },
    tag: { classList: classes(), style: {}, offsetWidth: 10, offsetHeight: 5 },
    targets: new Map([[id, { partIds: ['motor'] }], ...Object.keys(others).map(o => [o, { partIds: [o] }])]),
    hierarchy: { parts: new Map([['motor', { meshes }], ...Object.entries(others).map(([o, m]) => [o, { meshes: [m] }])]) },
    round, tolerance: .5, show() {}, score() {}, frame: 0,
    say: (message, tone = '', title = '') => { if (message) said.push([tone, title || message]); },
    feel: right => felt.push(right),
  });
  const event = { pointerId: 2, pointerType: 'mouse', button: 0, isPrimary: true, clientX: 50, clientY: 90 };
  const button = { dataset: { drag: id }, classList: classes(), setPointerCapture() {} };
  const pose = () => meshes.map(m => [m.position.toArray(), m.scale.toArray()]);
  return { play, round, controls, event, button, pose, meshes, said, felt, held, frames, initial: pose() };
}

test('a touch on the tray is not a drag until the finger moves', t => {
  const { play, event, button, pose, initial, round, controls, said, held } = dragSetup(t);
  play.drag(event, button);
  button.onpointermove({ ...event, clientX: 53 });
  assert.deepEqual(pose(), initial);
  button.onpointerup(event);
  assert.deepEqual([round.misses, said, held, controls.enabled], [0, [], [], true]);
});

test('a drag moves grouped meshes together and restores exact poses on cancel and snap', t => {
  const { play, event, button, pose, initial, meshes, round, controls, said, felt, held, frames } = dragSetup(t);
  play.drag(event, button);
  assert.equal(controls.enabled, false);
  button.onpointermove({ ...event, clientX: 75 });
  assert.notDeepEqual(pose(), initial);
  assert.ok(Math.abs(meshes[0].position.distanceTo(meshes[1].position) - 2) < 1e-8);
  button.onpointercancel(event);
  assert.deepEqual(pose(), initial);
  assert.deepEqual([controls.enabled, round.misses, felt], [true, 0, []]);

  play.drag(event, button);
  button.onpointermove({ ...event, clientY: 52 });
  button.onpointerup({ ...event, clientY: 51 });
  frames.at(-1)(performance.now());
  assert.equal(round.score, 1);
  assert.equal(controls.enabled, true);
  assert.deepEqual(pose(), initial);
  assert.deepEqual(said.at(-1), ['right', 'Starter motor mounted']);
  assert.deepEqual(felt, [true]);
  assert.deepEqual(held, [2, 0, 2, 0]);
});

test('a finger is lifted clear of the part it carries', t => {
  const { play, event, button, round, frames } = dragSetup(t);
  const touch = { ...event, pointerType: 'touch', clientY: 150 };
  play.drag(touch, button);
  button.onpointermove({ ...touch, clientY: 121 });
  button.onpointerup({ ...touch, clientY: 120 });
  frames.at(-1)(performance.now());
  assert.equal(round.score, 1);
});

test('a sideways swipe scrolls the tray, and leaving the tray picks the part up', t => {
  const { play, event, button, pose, initial, held, round } = dragSetup(t);
  const tray = { scrollLeft: 0, scrollWidth: 500, clientWidth: 300,
    getBoundingClientRect: () => ({ left: 0, right: 300, top: 100, bottom: 200 }) };
  play.panel.querySelector = selector => selector === '.missing-parts' ? tray : null;
  const touch = { ...event, pointerType: 'touch', clientX: 150, clientY: 150 };
  play.drag(touch, button);
  button.onpointermove({ ...touch, clientX: 110, clientY: 145 });
  assert.equal(tray.scrollLeft, 40);
  assert.deepEqual([held, pose()], [[], initial]);
  button.onpointermove({ ...touch, clientX: 50, clientY: 95 });
  assert.deepEqual(held, [2]);
  button.onpointercancel(touch);
  play.drag({ ...touch, clientX: 60 }, button);
  button.onpointermove({ ...touch, clientX: 55, clientY: 130 });
  assert.equal(held.at(-1), 2, 'an upward pull does not scroll first');
  button.onpointercancel(touch);
  assert.equal(round.misses, 0);
});

test('on a phone held sideways the tray scrolls up and down, and a pull to the side picks up', t => {
  const { play, event, button, held } = dragSetup(t);
  const tray = { scrollLeft: 0, scrollTop: 10, scrollWidth: 100, clientWidth: 100, scrollHeight: 500, clientHeight: 200,
    getBoundingClientRect: () => ({ left: 0, right: 100, top: 100, bottom: 300 }) };
  play.panel.querySelector = selector => selector === '.missing-parts' ? tray : null;
  const touch = { ...event, pointerType: 'touch', clientX: 60, clientY: 160 };
  play.drag(touch, button);
  button.onpointermove({ ...touch, clientX: 55, clientY: 130 });
  assert.deepEqual([tray.scrollTop, tray.scrollLeft, held], [40, 0, []]);
  button.onpointercancel(touch);
  play.drag(touch, button);
  button.onpointermove({ ...touch, clientX: 30, clientY: 155 });
  assert.deepEqual(held, [2]);
  button.onpointercancel(touch);
});

test('a mount out of sight is explained, not counted as a miss', t => {
  const { play, event, button, pose, initial, round, said, felt } = dragSetup(t, { visible: .05 });
  play.drag(event, button);
  button.onpointermove({ ...event, clientY: 50 });
  button.onpointerup({ ...event, clientY: 50 });
  assert.deepEqual([round.misses, round.score, felt], [0, 0, []]);
  assert.equal(said.at(-1)[0], '');
  assert.match(said.at(-1)[1], /hidden from this side/);
  assert.deepEqual(pose(), initial);
});

test('a miss names the other magneto when that is where it was put', t => {
  const right = new Mesh(new BoxGeometry());
  right.position.set(3, 0, -4);
  right.updateMatrixWorld();
  const { play, event, button, round, said, felt } = dragSetup(t, { id: 'magneto-left', others: { 'magneto-right': right } });
  const drop = clientX => {
    play.drag(event, button);
    button.onpointermove({ ...event, clientX, clientY: 50 });
    button.onpointerup({ ...event, clientX, clientY: 50 });
  };
  drop(50 + 50 * 3 / (10 * Math.tan(Math.PI / 8)));
  assert.match(said.at(-1)[1], /right magneto’s place/);
  drop(10);
  assert.match(said.at(-1)[1], /^Not there/);
  assert.deepEqual([round.misses, felt], [2, [false, false]]);
});

test('closing the firewall fade from behind leaves the scene as it was', t => {
  const mocks = {
    requestAnimationFrame: cb => { cb(); return 0; },
    cancelAnimationFrame: () => {},
    window: { matchMedia: () => ({ matches: true }) },
    document: { documentElement: {} },
    getComputedStyle: () => ({ getPropertyValue: () => '' }),
  };
  for (const [name, value] of Object.entries(mocks)) {
    const previous = Object.getOwnPropertyDescriptor(globalThis, name);
    Object.defineProperty(globalThis, name, { configurable: true, writable: true, value });
    t.after(() => previous ? Object.defineProperty(globalThis, name, previous) : delete globalThis[name]);
  }
  const wall = new Mesh(new BoxGeometry());
  wall.name = 'Firewall__test';
  const solid = wall.material;
  const camera = new PerspectiveCamera();
  let move = null;
  let seeThrough = false;
  const root = new Group();
  const fade = new RearFade({
    scene: root,
    controls: { object: camera, addEventListener: (_, fn) => { move = fn; }, removeEventListener: () => { move = null; } },
    setSeeThrough: on => { seeThrough = on; },
    requestRender: () => {},
  }, { parts: new Map([['wall', { meshes: [wall] }]]) }, 1);
  camera.position.x = -5;
  move();
  assert.deepEqual([seeThrough, fade.clear, wall.material === solid, root.children.length], [true, true, false, 1]);
  fade.dispose();
  assert.deepEqual([seeThrough, wall.material === solid, root.children.length, move], [false, true, 0, null]);
});
