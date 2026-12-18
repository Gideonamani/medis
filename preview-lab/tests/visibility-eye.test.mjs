import test from 'node:test';
import assert from 'node:assert/strict';
import { eyeAction, eyeIcon, eyeLabel, showingNote, showingState } from '../src/ui/visibility-eye.ts';

const hiddenIn = (...ids) => (id) => ids.includes(id);

test('a group is all, some or none on screen', () => {
  assert.equal(showingState(['a', 'b', 'c'], hiddenIn()), 'all');
  assert.equal(showingState(['a', 'b', 'c'], hiddenIn('b')), 'some');
  assert.equal(showingState(['a', 'b', 'c'], hiddenIn('a', 'b', 'c')), 'none');
  assert.equal(showingState([], hiddenIn()), 'all');
});

test('a press hides what is all on screen and shows all of anything less', () => {
  assert.equal(eyeAction('all'), 'hide');
  assert.equal(eyeAction('some'), 'show');
  assert.equal(eyeAction('none'), 'show');
});

test('each state has its own icon and words', () => {
  const icons = new Set(['all', 'some', 'none'].map((s) => eyeIcon(s)));
  assert.equal(icons.size, 3);
  assert.equal(eyeLabel('all', 'Induction'), 'Hide Induction');
  assert.match(eyeLabel('some', 'Induction'), /^Show all of Induction/);
  assert.equal(eyeLabel('none', 'Induction'), 'Show Induction');
  assert.deepEqual(['all', 'some', 'none'].map(showingNote), ['', 'partly shown', 'hidden']);
});
