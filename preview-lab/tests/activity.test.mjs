import test from 'node:test';
import assert from 'node:assert/strict';
import { formatActivity, generateActivity } from '../scripts/generate-activity.mjs';
import { activityMarkup } from '../src/ui/pipeline-view.ts';

const issue = { number: 12, title: 'Test <img> & "text"', state: 'open', updated_at: '2026-12-18T00:00:00Z', labels: [] };
const pull = { ...issue, number: 13, base: { ref: 'main' }, merged_at: issue.updated_at };

test('only main merges and open issues appear, with priority before recency', () => {
  const feed = formatActivity([pull, { ...pull, merged_at: null }, { ...pull, base: { ref: 'dev' } }],
    [issue, { ...issue, pull_request: {} }, { ...issue, state: 'closed' },
      { ...issue, number: 2, updated_at: '2026-01-01', labels: [{ name: 'UX' }] }]);
  assert.equal(new Date(feed.generatedAt).toISOString(), feed.generatedAt);
  assert.deepEqual(feed.recentChanges.map(p => p.number), [13]);
  assert.equal(feed.recentChanges[0].mergedAt, pull.merged_at);
  assert.deepEqual(feed.roadmap.map(i => i.number), [2, 12]);
  assert.deepEqual(feed.roadmap[0].labels, ['UX']);
  assert.equal(feed.roadmap[0].url, 'https://github.com/Gideonamani/medis/issues/2');
});

test('generator paginates and sends credentials only in request headers', async () => {
  const feed = await generateActivity(async (url, options) => {
    assert.equal(options.headers.Authorization, 'Bearer fixture');
    assert.ok(!url.includes('fixture'));
    const data = url.includes('/issues?') ? [issue] : url.endsWith('page=1')
      ? Array(100).fill({ ...pull, merged_at: null }) : [pull];
    return Response.json(data);
  }, 'fixture');
  assert.equal(feed.recentChanges.length, 1);
  assert.equal(feed.roadmap.length, 1);
});

test('offline and rate-limited builds omit activity', async () => {
  for (const request of [async () => { throw new Error('offline'); }, async () => new Response(null, { status: 403 })]) {
    const feed = await generateActivity(request);
    assert.deepEqual(feed.roadmap, []);
    assert.deepEqual(feed.recentChanges, []);
    assert.equal(activityMarkup(feed), '');
  }
});

test('escape titles and labels and reject substituted links', () => {
  const feed = formatActivity([pull], [{ ...issue, labels: [{ name: '<svg>' }] }]);
  const html = activityMarkup(feed);
  assert.match(html, /&lt;img&gt; &amp; &quot;text&quot;/);
  assert.match(html, /&lt;svg&gt;/);
  assert.match(html, /pull\/13/);
  feed.roadmap[0].url = 'javascript:alert(1)';
  assert.doesNotMatch(activityMarkup(feed), /javascript:|#12/);
});
