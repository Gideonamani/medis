import test from 'node:test';
import assert from 'node:assert/strict';
import { BoxGeometry, Group, Mesh, PerspectiveCamera, Vector2, Vector3 } from 'three';
import { MissingRound, identify, missingParts } from '../src/arcade/missing-parts.ts';
import { recordRound, EMPTY_STATS } from '../src/arcade/arcade-game.ts';
import { mateOffset, MissingPlay } from '../src/ui/missing-play.ts';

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

test('a drag moves grouped meshes together and restores exact poses on cancel and snap', t => {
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
  const controls = { enabled: true, object: camera };
  const round = new MissingRound('missing-snap', ['starter']);
  const play = Object.assign(Object.create(MissingPlay.prototype), {
    scene: { controls, requestRender() {}, canvas: { getBoundingClientRect: () => ({left:0,top:0,width:100,height:100}) } },
    targets: new Map([['starter', {partIds: ['motor']}]]),
    hierarchy: { parts: new Map([['motor', {meshes}]]) },
    round, tolerance: .2, show() {}, render() {},
  });
  const event = {pointerId: 2, button: 0, isPrimary: true, clientX: 51, clientY: 50};
  const button = {dataset: {drag:'starter'}, setPointerCapture() {}};
  const positions = () => meshes.map(m => m.position.toArray());
  const initial = positions();
  play.drag(event, button);
  assert.equal(controls.enabled, false);
  button.onpointermove({...event, clientX: 75});
  assert.notDeepEqual(positions(), initial);
  assert.ok(Math.abs(meshes[0].position.distanceTo(meshes[1].position) - 2) < 1e-8);
  button.onpointercancel(event);
  assert.deepEqual(positions(), initial);
  assert.equal(controls.enabled, true);
  assert.equal(round.misses, 0);
  let settle;
  const prev = globalThis.requestAnimationFrame;
  t.after(() => { if (prev) globalThis.requestAnimationFrame = prev; else delete globalThis.requestAnimationFrame; });
  globalThis.requestAnimationFrame = cb => { settle = cb; return 1; };
  play.drag(event, button);
  button.onpointerup(event);
  settle(performance.now() + 200);
  assert.equal(round.score, 1);
  assert.equal(controls.enabled, true);
  assert.deepEqual(positions(), initial);
});
