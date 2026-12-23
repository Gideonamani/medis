import test from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { checkBank, drawQuestions, quizBestKey, QuizRound, shuffled } from '../src/quiz/quiz-game.ts';
import { EMPTY_STATS, recordRound } from '../src/arcade/arcade-game.ts';

const bankDir = new URL('../src/quiz/banks/', import.meta.url);
const banks = readdirSync(bankDir)
  .filter((name) => name.endsWith('.json'))
  .map((name) => JSON.parse(readFileSync(new URL(name, bankDir), 'utf8')));
const internals = banks.find((bank) => bank.id === 'powerplant-internals');
const register = JSON.parse(readFileSync(new URL('../../references/register.json', import.meta.url), 'utf8'));
const registerIds = new Set((Array.isArray(register) ? register : register.references).map((entry) => entry.id));
const models = JSON.parse(readFileSync(new URL('../registry/models.json', import.meta.url), 'utf8')).models;

/** A repeatable stand-in for Math.random. */
function seeded(seed) {
  let state = seed;
  return () => {
    state = (state * 1103515245 + 12345) % 2147483648;
    return state / 2147483648;
  };
}

test('every quiz bank is well formed', () => {
  assert.ok(banks.length > 0);
  for (const bank of banks) assert.deepEqual(checkBank(bank), [], bank.id);
});

test('every quiz bank is listed in quiz-banks.ts', () => {
  const listed = readFileSync(new URL('../src/quiz/quiz-banks.ts', import.meta.url), 'utf8');
  for (const name of readdirSync(bankDir).filter((n) => n.endsWith('.json'))) {
    assert.ok(listed.includes(`./banks/${name}`), `${name} is not imported in quiz-banks.ts`);
  }
});

test('every quiz bank shows its answers on a published model', () => {
  for (const bank of banks) assert.ok(models.some((model) => model.id === bank.model), `${bank.id}: ${bank.model}`);
});

test('every cited source is in the reference register', () => {
  for (const bank of banks) {
    for (const ref of Object.keys(bank.references)) assert.ok(registerIds.has(ref), `${bank.id}: ${ref}`);
  }
});

test('the engine internals bank has 40 questions and asks 15 at a time', () => {
  assert.equal(internals.questions.length, 40);
  assert.equal(internals.draw, 15);
});

test('checkBank catches the usual mistakes', () => {
  const broken = structuredClone(internals);
  broken.questions[0].options = ['a', 'b', 'c'];
  broken.questions[1].answer = 4;
  broken.questions[2].id = broken.questions[3].id;
  broken.questions[4].parts = '(';
  broken.questions[5].source = { ref: 'nowhere', at: 'p. 1' };
  broken.questions[6].options[3] = 'All of the above';
  assert.equal(checkBank(broken).length, 6);
});

test('an attempt draws different questions, with the right answer kept through the shuffle', () => {
  const drawn = drawQuestions(internals, 15, seeded(7));
  assert.equal(drawn.length, 15);
  assert.equal(new Set(drawn.map((d) => d.question.id)).size, 15);
  for (const { question, order } of drawn) {
    assert.deepEqual([...order].sort(), [0, 1, 2, 3]);
    const shownRight = order.indexOf(question.answer);
    assert.equal(question.options[order[shownRight]], question.options[question.answer]);
  }
  const other = drawQuestions(internals, 15, seeded(99)).map((d) => d.question.id);
  assert.notDeepEqual(other, drawn.map((d) => d.question.id));
});

test('the right answer is not always in the same place', () => {
  const places = new Set(drawQuestions(internals, 40, seeded(3)).map((d) => d.order.indexOf(d.question.answer)));
  assert.equal(places.size, 4);
  assert.deepEqual([...shuffled(5, seeded(1))].sort(), [0, 1, 2, 3, 4]);
});

test('a round scores one answer per question and lists the misses', () => {
  const round = new QuizRound(drawQuestions(internals, 3, seeded(11)));
  assert.equal(round.pick(round.rightChoice()), true);
  assert.equal(round.pick((round.rightChoice() + 1) % 4), false, 'a second pick is ignored');
  assert.equal(round.score, 1);
  round.next();
  assert.equal(round.pick((round.rightChoice() + 1) % 4), false);
  assert.equal(round.streak, 0);
  round.next();
  round.pick(round.rightChoice());
  round.next();
  assert.equal(round.phase, 'done');
  assert.equal(round.score, 2);
  assert.equal(round.bestStreak, 1);
  assert.deepEqual(round.missed.map((d) => d.question.id), [round.drawn[1].question.id]);
});

test('a quiz keeps its own personal best and counts toward the day streak', () => {
  const key = quizBestKey(internals);
  let stats = recordRound(EMPTY_STATS, key, 9, '2026-12-18');
  stats = recordRound(stats, key, 7, '2026-12-19');
  assert.equal(stats.best[key], 9);
  assert.equal(stats.streakDays, 2);
  assert.equal(stats.best.find, undefined);
});

import { Inspection } from '../src/quiz/inspection.ts';
import { QuizPlay } from '../src/ui/quiz-play.ts';

test('inspection uses one deadline and rejects peeling even when a timer callback is late', () => {
  const view = new Inspection();
  assert.equal(view.peel('cover', 0), false);
  assert.equal(view.start(100), true);
  assert.equal(view.remaining(100), 15);
  assert.equal(view.start(500), false);
  assert.equal(view.peel('cover', 5100), true);
  assert.equal(view.peel('housing', 6100), true);
  assert.equal(view.hidden.size, 2);
  assert.equal(view.peel(null, 7100), true);
  assert.equal(view.hidden.size, 0);
  assert.equal(view.remaining(15099), 1);
  assert.equal(view.peel('late', 15100), false);
  assert.equal(view.phase, 'locked');
  assert.equal(view.start(16000), false);
  view.reset(true);
  assert.equal(view.phase, 'revealed');
  assert.equal(view.start(17000), false);
  view.reset();
  assert.equal(view.phase, 'idle');
  assert.equal(view.start(20000), true);
  assert.equal(view.remaining(20000), 15);
});

test('quiz only enables inspection after load and restores the engine on early answer and next question', t => {
  const previous = globalThis.window;
  t.after(() => {
    if (previous === undefined) delete globalThis.window;
    else globalThis.window = previous;
  });
  const win = new EventTarget();
  let ticking = false;
  win.setInterval = () => { ticking = true; return 5; };
  win.clearInterval = id => { if (id === 5) ticking = false; };
  globalThis.window = win;
  const controls = {};
  const nodes = new Map();
  let ready = false;
  let hidden;
  const quiz = Object.assign(Object.create(QuizPlay.prototype), {
    inspection: new Inspection(), hierarchy: {}, answerParts: new Map(),
    round: { phase: 'asking', current: { question: { id: 'test' } } },
    sceneManager: { controls, canvas: new EventTarget(), requestRender() {} },
    visuals: { setVisibilityState(state) { hidden = [...state.hidden]; }, setSelection() {} },
    look() {},
    el(selector) {
      if (!nodes.has(selector)) nodes.set(selector, { classList: { contains: () => ready } });
      return nodes.get(selector);
    },
  });
  quiz.beginInspection();
  assert.equal(ticking, false);
  ready = true;
  quiz.showOnModel();
  assert.equal(controls.enabled, false);
  quiz.beginInspection();
  assert.equal(ticking, true);
  assert.equal(controls.enabled, true);
  quiz.peel('secret-part-name');
  assert.deepEqual(hidden, ['secret-part-name']);
  assert.doesNotMatch(JSON.stringify([...nodes.values()]), /secret-part-name/);
  quiz.round.phase = 'answered';
  quiz.showOnModel();
  assert.equal(ticking, false);
  assert.equal(controls.enabled, true);
  assert.deepEqual(hidden, []);
  assert.equal(quiz.detachGestures, undefined);
  quiz.round.phase = 'asking';
  quiz.showOnModel();
  assert.equal(quiz.inspection.phase, 'idle');
  assert.equal(controls.enabled, false);
  let now = 100;
  t.mock.method(performance, 'now', () => now);
  for (const event of ['wheel', 'pointerdown', 'pointermove', 'tick']) {
    quiz.round.phase = 'asking';
    quiz.showOnModel();
    quiz.beginInspection();
    now += 14999;
    const canvas = quiz.sceneManager.canvas;
    canvas.dispatchEvent(new Event('wheel'));
    assert.equal(controls.enabled, true);
    // Input can arrive at the deadline before a delayed interval tick.
    now++;
    if (event === 'tick') quiz.updateInspection();
    else canvas.dispatchEvent(new Event(event));
    assert.equal(controls.enabled, false, event);
    assert.equal(ticking, false);
    assert.equal(quiz.detachGestures, undefined);
    quiz.round.phase = 'answered';
    quiz.showOnModel();
    assert.equal(controls.enabled, true);
  }
});
