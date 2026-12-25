import test from 'node:test';
import assert from 'node:assert/strict';
import { ArcadeRound } from '../src/arcade/arcade-game.ts';
import { VisibilityHistory } from '../src/history/visibility-history.ts';
import { ArcadePlay } from '../src/ui/arcade-play.ts';

/**
 * An Arcade round with the scene and page stood in for: a tap at x = 100, 200 or 300 hits the part
 * with that id, and anywhere else is empty space. 'oil' has two parts, as the game counts them as
 * one answer. Everything else is the real ArcadePlay.
 */
function setup(mode = 'find') {
  globalThis.document ??= { hidden: false }; // Submitting reads the clock, which stops while the page is hidden.
  const meshes = { 100: { name: 'a' }, 200: { name: 'b' }, 300: { name: 'c' } };
  const partOf = new Map([[meshes[100], 'part-a'], [meshes[200], 'part-b'], [meshes[300], 'part-c']]);
  const partIdsOf = { alpha: ['part-a', 'part-c'], beta: ['part-b'] };
  const targets = new Map(
    Object.entries(partIdsOf).map(([id, partIds]) => [
      id,
      { part: { id, name: `The ${id}`, question: `Which is ${id}?`, hint: `Look for ${id}`, job: `${id} job` }, partIds },
    ])
  );
  const panel = { innerHTML: '', classList: { toggle() {}, add() {}, remove() {} } };
  const quiet = { innerHTML: '', textContent: '', hidden: false, classList: { toggle() {}, add() {}, remove() {} } };
  const highlighted = [];
  const shown = { hidden: [] };
  const play = Object.assign(Object.create(ArcadePlay.prototype), {
    options: { mode, host: { querySelector: () => null } },
    round: new ArcadeRound(mode, ['alpha', 'beta']),
    targets,
    targetByPart: new Map([['part-a', 'alpha'], ['part-c', 'alpha'], ['part-b', 'beta']]),
    hierarchy: { meshToPartId: partOf, parts: new Map() },
    sceneManager: { pickMeshAt: (x) => meshes[x], requestRender() {} },
    visuals: {
      setSelection: (ids) => highlighted.push([...ids].sort()),
      setVisibilityState: (state) => { shown.hidden = [...state.hidden].sort(); },
    },
    hidden: new VisibilityHistory(),
    markBeforeTap: null,
    el: (selector) => (selector === '.quiz-panel' ? panel : quiet),
    timed: false,
    remainingMs: 60_000,
    elapsed: 0,
    hintShown: false,
    keyboard: false,
    tapped: null,
    tappedPartId: null,
    marked: null,
    reviewing: null,
  });
  const tap = (x) => play.handleTap(x, 10, 5);
  // The recogniser sends the first tap of a double tap as a single tap, then the double tap.
  const doubleTap = (x) => {
    tap(x);
    play.handleDoubleTap(x, 10);
  };
  const press = (action) => play.handleClick({ detail: 1, target: { closest: () => ({ dataset: { do: action } }) } });
  const submitEnabled = () => /data-do="submit"\s*>/.test(panel.innerHTML);
  return { play, panel, highlighted, shown, tap, doubleTap, press, submitEnabled };
}

test('a tap marks a part and does not answer; Submit answer does', () => {
  const { play, panel, highlighted, tap, press, submitEnabled } = setup();
  assert.equal(play.round.target, 'alpha');
  tap(100);
  assert.equal(play.round.phase, 'asking', 'a tap alone is not an answer');
  assert.equal(play.round.score, 0);
  assert.ok(submitEnabled(), 'the button is ready once a part is marked');
  assert.deepEqual(highlighted.at(-1), ['part-a', 'part-c'], 'the mark shows every part of its answer');
  assert.doesNotMatch(panel.innerHTML, /The alpha|alpha/, 'the mark is shown, not named, or it would give the answer away');
  press('submit');
  assert.equal(play.round.phase, 'correct');
  assert.equal(play.round.score, 1);
  assert.equal(play.marked, null);
});

test('another tap moves the mark, and a wrong mark is judged only on Submit', () => {
  const { play, highlighted, tap, press } = setup();
  tap(100);
  tap(200);
  assert.equal(play.round.phase, 'asking');
  assert.deepEqual(highlighted.at(-1), ['part-b'], 'the mark moved to the second part');
  press('submit');
  assert.equal(play.round.phase, 'wrong');
  assert.equal(play.tapped, 'beta', 'the wrong answer shown is the one submitted');
  assert.equal(play.tappedPartId, 'part-b');
});

test('empty space clears the mark, and Submit does nothing with no mark', () => {
  const { play, highlighted, tap, press, submitEnabled } = setup();
  press('submit');
  assert.equal(play.round.phase, 'asking', 'nothing marked, nothing submitted');
  assert.equal(submitEnabled(), false, 'no mark, no Submit');
  tap(100);
  assert.ok(submitEnabled());
  tap(999);
  assert.equal(play.marked, null);
  assert.equal(submitEnabled(), false);
  assert.deepEqual(highlighted.at(-1), []);
  press('submit');
  assert.equal(play.round.phase, 'asking');
  assert.equal(play.round.score, 0);
});

test('a part that is not an answer can be marked, and submits as not that one', () => {
  const { play, tap, press } = setup();
  play.targetByPart.delete('part-b');
  tap(200);
  assert.deepEqual(play.marked, { partId: 'part-b', answer: null });
  press('submit');
  assert.equal(play.round.phase, 'wrong');
});

test('the mark does not outlive its question, and a hint keeps it', () => {
  const { play, tap, press } = setup();
  tap(100);
  press('hint');
  assert.equal(play.hintShown, true);
  assert.ok(play.marked, 'asking for a hint does not lose the mark');
  press('skip');
  assert.equal(play.marked, null, 'the next question starts with nothing marked');

  tap(300);
  press('submit');
  assert.equal(play.round.phase, 'wrong');
  press('retry');
  assert.equal(play.marked, null, 'Try again starts with nothing marked');
  assert.equal(play.round.phase, 'asking');
});

test('taps are ignored once a question is answered or a part is being reviewed', () => {
  const { play, tap, press } = setup();
  tap(200);
  press('submit');
  assert.equal(play.round.phase, 'wrong');
  tap(100);
  assert.equal(play.marked, null, 'no new mark while the verdict is up');
  press('retry');
  play.reviewing = 'alpha';
  tap(100);
  assert.equal(play.marked, null);
});

test('a double tap hides a part, and a double tap on empty space brings the last one back', () => {
  const toasts = [];
  const saved = { document: globalThis.document, window: globalThis.window };
  globalThis.document = {
    querySelector: () => null,
    createElement: () => ({ setAttribute() {}, set textContent(text) { toasts.push(text); } }),
    body: { appendChild() {} },
  };
  globalThis.window = { setTimeout() {} };
  try {
    const { play, shown, tap, doubleTap, panel } = setup();
    tap(200);
    doubleTap(100);
    assert.deepEqual(shown.hidden, ['part-a']);
    assert.deepEqual(play.marked, { partId: 'part-b', answer: 'beta' }, 'the mark from before the double tap stays');
    assert.equal(play.round.phase, 'asking', 'hiding is not an answer');
    doubleTap(200);
    assert.deepEqual(shown.hidden, ['part-a', 'part-b']);
    assert.equal(play.marked, null, 'a hidden part does not stay marked');
    assert.match(panel.innerHTML, /bring back a hidden part/);

    doubleTap(999);
    assert.deepEqual(shown.hidden, ['part-a'], 'the last part hidden comes back first');
    assert.deepEqual(toasts, ['Part brought back'], 'the part is not named: it could be the answer');
    doubleTap(999);
    assert.deepEqual(shown.hidden, []);
    doubleTap(999);
    assert.equal(toasts.length, 2, 'nothing hidden, nothing to bring back');
  } finally {
    globalThis.document = saved.document;
    globalThis.window = saved.window;
  }
});

test('internals mode can restore every peeled part from the panel', () => {
  const { play, shown, tap, doubleTap, press } = setup('internals');
  doubleTap(100);
  doubleTap(200);
  assert.deepEqual(shown.hidden, ['part-a', 'part-b']);
  tap(300);
  assert.deepEqual(play.marked, { partId: 'part-c', answer: 'alpha' });
  press('restore');
  assert.deepEqual(shown.hidden, []);
  assert.deepEqual(play.marked, { partId: 'part-c', answer: 'alpha' });
});

test('internals reveal and review ghost outer housings around the target', () => {
  const saved = { document: globalThis.document, getComputedStyle: globalThis.getComputedStyle };
  globalThis.document = { documentElement: { dataset: { theme: 'teal-dark' } } };
  globalThis.getComputedStyle = () => ({ getPropertyValue: () => '' });
  try {
    const { play, press } = setup('internals');
    const targetMesh = { material: { name: 'target material' } };
    const crankcaseMesh = { material: { name: 'crankcase material' } };
    play.hierarchy.parts = new Map([
      ['part-a', { id: 'part-a', meshes: [targetMesh] }],
      ['crankcase', { id: 'crankcase', meshes: [crankcaseMesh] }],
    ]);
    play.targets.get('alpha').partIds = ['part-a'];
    play.ghost = { color: { copy() {} }, opacity: 0 };
    play.moveTo = () => {};

    play.round.guess('beta');
    press('show');
    assert.equal(play.round.phase, 'shown');
    assert.equal(crankcaseMesh.material, play.ghost, 'Show me makes the blocking crankcase translucent');
    assert.notEqual(targetMesh.material, play.ghost, 'the answer keeps its original material');

    crankcaseMesh.material = { name: 'crankcase material' };
    play.renderReview(play.targets.get('alpha'));
    assert.equal(crankcaseMesh.material, play.ghost, 'review also makes the blocking crankcase translucent');
    assert.notEqual(targetMesh.material, play.ghost, 'the reviewed answer remains visible');
  } finally {
    globalThis.document = saved.document;
    globalThis.getComputedStyle = saved.getComputedStyle;
  }
});

test('hidden parts come back for the next question, and hiding waits for a question', () => {
  const { play, shown, doubleTap, tap, press } = setup();
  doubleTap(100);
  assert.deepEqual(shown.hidden, ['part-a']);
  press('skip');
  assert.deepEqual(shown.hidden, [], 'a new question shows the whole engine again');

  tap(200);
  press('submit');
  assert.equal(play.round.phase, 'correct');
  doubleTap(200);
  assert.deepEqual(shown.hidden, [], 'no hiding while the verdict is up');
});
