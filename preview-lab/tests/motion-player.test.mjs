import test from 'node:test';
import assert from 'node:assert/strict';
import { legendMarkup, playerSubtitle, stageAt, stageWords } from '../src/ui/motion-player.ts';
import { takesTurns } from '../src/ui/motions.ts';
import { BackLayers } from '../src/ui/back-layers.ts';

const stages = [0, 20, 40].map((progress, i) => ({ progress, label: `Stage ${i + 1}`, note: '' }));

test('the stage showing follows the position, and a seek to its start lands in it', () => {
  assert.equal(stageAt([], 0.5), -1);
  assert.equal(stageAt(stages, 0), 0);
  assert.equal(stageAt(stages, 0.19), 0);
  assert.equal(stageAt(stages, 0.2 - 1e-9), 1);
  assert.equal(stageAt(stages, 1), 2);
});

test('before the first turn of a round the last cylinder is still running, but a told story opens on its first step', () => {
  const fires = [21, 46, 71, 96].map((progress) => ({ progress, label: '', note: '' }));
  assert.equal(stageAt(fires, 0, true), 3);
  assert.equal(stageAt(fires, 0.2, true), 3);
  assert.equal(stageAt(fires, 0.21, true), 0);
  assert.equal(stageAt(fires, 0.97, true), 3);
  assert.equal(stageAt(fires, 0), 0);
  assert.ok(['propeller-drive', 'exhaust-flow', 'ignition-and-spark'].every(takesTurns));
  assert.ok(!['electrical-charging', 'cooling-airflow', 'starting-system', 'exploded'].some(takesTurns));
});

test('the one-row player names the place in the order, and the stage where there is one', () => {
  assert.equal(playerSubtitle(4, 6, 1, 5), '4 of 6 · stage 2 of 5');
  assert.equal(playerSubtitle(1, 6, -1, 0), '1 of 6');
  assert.equal(playerSubtitle(0, 5, 0, 3), 'Not in your order · stage 1 of 3');
  assert.equal(playerSubtitle(0, 5, -1, 0), 'Not in your order');
});

test('the player holds the words of every stage, so its height can be that of the longest', () => {
  const words = stageWords({ name: 'Cooling airflow', description: 'Air.', stages: [
    { progress: 0, label: 'Inlets', note: '' },
    { progress: 50, label: 'Fins', note: 'A much longer note about the fins.' },
  ] });
  assert.deepEqual(words.labels, ['Inlets', 'Fins']);
  assert.deepEqual(words.notes, ['Air.', 'A much longer note about the fins.']);
  assert.deepEqual(stageWords({ name: 'Exploded', description: '', stages: [] }), { labels: ['Exploded'], notes: [''] });
});

test('the colour key is readable and escaped', () => {
  const html = legendMarkup([['heated_air', '#f80'], ['<x>', '"']]);
  assert.match(html, /Heated air/);
  assert.match(html, /&lt;x&gt;/);
  assert.match(html, /background:&quot;/);
});

function setup(layers) {
  const log = [];
  let onPop = null;
  const host = {
    location: { href: 'https://example.test/#/viewer/a' },
    history: { state: null, pushState: () => log.push('push'), back: () => log.push('back') },
    addEventListener: (_, listener) => { onPop = listener; },
    removeEventListener: () => { onPop = null; },
  };
  const back = new BackLayers(() => (layers.length ? () => log.push(`close ${layers.pop()}`) : null), host);
  return { back, log, host, pop: () => onPop?.() };
}

test('Back closes one layer at a time, then leaves', () => {
  const layers = ['selection', 'sheet'];
  const { back, log, pop } = setup(layers);
  back.sync();
  back.sync();
  assert.deepEqual(log, ['push']);
  pop();
  assert.deepEqual(log, ['push', 'close sheet', 'push']);
  pop();
  assert.deepEqual(log.slice(3), ['close selection']);
  pop();
  assert.equal(log.length, 4);
});

test('closing by a button takes the extra entry away, and that step closes nothing', () => {
  const layers = ['list'];
  const { back, log, pop } = setup(layers);
  back.sync();
  layers.pop();
  back.sync();
  assert.deepEqual(log, ['push', 'back']);
  layers.push('other');
  pop();
  assert.deepEqual(layers, ['other']);
});

test('going to another address closes nothing and adds no entry', () => {
  const layers = ['sheet'];
  const { back, log, host, pop } = setup(layers);
  back.sync();
  host.location.href = 'https://example.test/#/manuals';
  pop();
  assert.deepEqual(log, ['push']);
  assert.deepEqual(layers, ['sheet']);
});

test('after a reload the extra entry is taken over, but not one made for another page', () => {
  for (const [made, expected] of [['https://example.test/#/viewer/a', ['back']], ['https://example.test/#/viewer/b', []]]) {
    const log = [];
    const back = new BackLayers(() => null, {
      location: { href: 'https://example.test/#/viewer/a' },
      history: { state: { medisLayer: made }, pushState: () => log.push('push'), back: () => log.push('back') },
      addEventListener: () => {},
      removeEventListener: () => {},
    });
    back.sync();
    assert.deepEqual(log, expected);
  }
});

test('a link takes the extra entry over, once', () => {
  const { back, pop, log } = setup(['list']);
  back.sync();
  assert.equal(back.release(), true);
  assert.equal(back.release(), false);
  pop();
  assert.deepEqual(log, ['push']);
  back.dispose();
});
