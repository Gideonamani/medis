import test from 'node:test';
import assert from 'node:assert/strict';
import {
  ArcadeRound,
  EMPTY_STATS,
  currentDayStreak,
  formatClock,
  pickTargets,
  recordRound,
} from '../src/arcade/arcade-game.ts';
import { ARCADE_PARTS } from '../src/arcade/arcade-parts.ts';

test('a first-try answer scores and builds the streak', () => {
  const round = new ArcadeRound('find', ['a', 'b']);
  assert.equal(round.guess('a'), 'correct');
  assert.equal(round.score, 1);
  round.next();
  assert.equal(round.guess('b'), 'correct');
  round.next();
  assert.equal(round.phase, 'done');
  assert.equal(round.score, 2);
  assert.equal(round.bestStreak, 2);
  assert.deepEqual(round.review, []);
});

test('a wrong tap can be retried but no longer scores', () => {
  const round = new ArcadeRound('find', ['a', 'b']);
  assert.equal(round.guess('b'), 'wrong');
  assert.equal(round.guess('a'), 'wrong', 'taps are ignored until "Try again"');
  round.retry();
  assert.equal(round.guess('a'), 'correct');
  assert.equal(round.score, 0);
  assert.equal(round.streak, 0);
  assert.deepEqual(round.review, ['a']);
});

test('skipping and showing the answer both go to the review list once', () => {
  const round = new ArcadeRound('job', ['a', 'b', 'c']);
  round.skip();
  assert.equal(round.target, 'b');
  round.guess(null);
  round.reveal();
  assert.equal(round.phase, 'shown');
  round.next();
  round.reveal();
  round.next();
  assert.equal(round.phase, 'done');
  assert.deepEqual(round.review, ['a', 'b', 'c']);
  assert.equal(round.score, 0);
});

test('targets are chosen without repeats', () => {
  const ids = ARCADE_PARTS.map((part) => part.id);
  const picked = pickTargets(ids, 10);
  assert.equal(picked.length, 10);
  assert.equal(new Set(picked).size, 10);
  assert.ok(picked.every((id) => ids.includes(id)));
});

test('day streak counts consecutive days and lapses after a missed one', () => {
  let stats = recordRound(EMPTY_STATS, 'find', 6, '2026-03-30');
  stats = recordRound(stats, 'find', 4, '2026-03-30');
  assert.equal(stats.streakDays, 1);
  stats = recordRound(stats, 'job', 8, '2026-03-31');
  stats = recordRound(stats, 'find', 9, '2026-04-01');
  assert.equal(stats.streakDays, 3);
  assert.equal(stats.rounds, 4);
  assert.deepEqual(stats.best, { find: 9, job: 8 });
  assert.equal(currentDayStreak(stats, '2026-04-02'), 3);
  assert.equal(currentDayStreak(stats, '2026-04-03'), 0);
  assert.equal(recordRound(stats, 'find', 1, '2026-04-05').streakDays, 1);
});

test('the clock reads minutes and seconds', () => {
  assert.equal(formatClock(30), '0:30');
  assert.equal(formatClock(23.2), '0:24');
  assert.equal(formatClock(102), '1:42');
  assert.equal(formatClock(-1), '0:00');
});

test('every part has a complete, unique entry', () => {
  assert.equal(new Set(ARCADE_PARTS.map((part) => part.id)).size, ARCADE_PARTS.length);
  assert.equal(new Set(ARCADE_PARTS.map((part) => part.name)).size, ARCADE_PARTS.length);
  assert.ok(ARCADE_PARTS.length >= 20);
  for (const part of ARCADE_PARTS) {
    assert.ok(part.question.endsWith('?'), part.id);
    assert.ok(part.job.endsWith('.'), part.id);
    assert.ok(part.hint.endsWith('.'), part.id);
    assert.ok(!part.question.toLowerCase().includes(part.name.toLowerCase()), `${part.id}: the question names the part`);
    assert.ok(!part.match.source.includes('Cowl__'), `${part.id}: asks for a part the games take off`);
  }
});

test('cited sources are publications in the reference register', async () => {
  const { readFile } = await import('node:fs/promises');
  const register = JSON.parse(await readFile(new URL('../../references/register.json', import.meta.url), 'utf8'));
  const known = new Set(register.references.map((ref) => ref.doc_no));
  const cited = ARCADE_PARTS.flatMap((part) => part.source?.split('; ') ?? []).map(
    (source) => source.match(/^(?:Lycoming|Cessna) (\S+?),/)?.[1]
  );
  assert.ok(cited.length > 10);
  for (const docNo of cited) assert.ok(known.has(docNo), `unknown publication ${docNo}`);
});
