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
