import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { publishActivity } from '../scripts/publish-activity.mjs';
import { formatActivity } from '../scripts/generate-activity.mjs';
import { latestActivity } from '../src/ui/activity-feed.ts';

const date = '2026-01-01T00:00:00Z';
const issue = { number: 1, title: '<img>', updated_at: date, labels: [], state: 'open' };
const pull = { ...issue, number: 2, base: { ref: 'main' }, merged_at: date };
const bundled = { ...formatActivity([pull], []), generatedAt: date };
const live = { ...formatActivity([pull], [issue]), generatedAt: '2026-02-01T00:00:00Z' };

test('browser picks the newest valid snapshot without credentials or API calls', async () => {
  const choose = (remote, local = bundled) => latestActivity(async (url, options) => {
    assert.equal(options.credentials, 'omit');
    assert.equal(options.cache, 'no-cache');
    assert.match(url, /^(data\/activity.json|https:\/\/raw\.githubusercontent\.com\/Gideonamani\/medis\/activity-data\/activity.json)$/);
    const body = url.startsWith('https') ? remote : local;
    if (!body) throw new Error('offline');
    return Response.json(body);
  });
  assert.deepEqual(await choose(live), live);
  assert.deepEqual(await choose(bundled, live), live);
  assert.deepEqual(await choose(null), bundled);
  assert.deepEqual(await choose({ ...live, roadmap: [{ ...live.roadmap[0], url: 'javascript:alert(1)' }] }), bundled);
  assert.deepEqual(await choose({ ...live, generatedAt: 'invalid' }), bundled);
  // Rendering reads mergedAt for pulls, even when a second date is present.
  const broken = { ...live, recentChanges: [{ ...live.recentChanges[0], mergedAt: null, updatedAt: date }] };
  assert.deepEqual(await choose(broken), bundled);
  assert.deepEqual(await choose(null, broken), null);
  assert.deepEqual(await choose({ ...live, roadmap: [...live.roadmap, ...live.roadmap] }), bundled);
  assert.deepEqual(await choose({ ...live, roadmap: [{ ...live.roadmap[0], title: '  ' }] }), bundled);
  assert.equal(await choose(null, null), null);
});

test('independent publication handles CAD merges, registry merges, issue edits and failures', async t => {
  const cwd = mkdtempSync(join(tmpdir(), 'medis-feed-'));
  t.after(() => rmSync(cwd, { recursive: true, force: true }));
  const git = (...args) => execFileSync('git', args, { cwd, encoding: 'utf8' }).trim();
  git('init', '-q', '-b', 'main');
  git('init', '-q', '--bare', 'remote.git');
  git('remote', 'add', 'origin', join(cwd, 'remote.git'));
  const snapshot = () => JSON.parse(git('--git-dir=remote.git', 'show', 'activity-data:activity.json'));
  const pulls = [pull];
  const issues = [];
  const refresh = () => publishActivity(cwd, async url => Response.json(url.includes('/pulls?') ? pulls : issues));
  assert.equal(await refresh(), 'published');
  assert.equal(await refresh(), 'unchanged');
  issues.push(issue);
  await refresh();
  assert.equal(snapshot().roadmap[0].title, '<img>');
  issues[0] = { ...issue, title: 'Edited' };
  await refresh();
  assert.equal(snapshot().roadmap[0].title, 'Edited');
  for (const number of [3, 4]) {
    pulls.push({ ...pull, number, title: number === 3 ? 'CAD' : 'Automated registry', merged_at: '2026-01-0' + number + 'T00:00:00Z' });
    await refresh();
    assert.equal(snapshot().recentChanges[0].number, number);
  }
  // An HTTP 200 can still carry incomplete data. Preserve both lists atomically.
  const goodHead = git('--git-dir=remote.git', 'rev-parse', 'activity-data');
  for (const [changes, roadmap] of [
    [pulls, 'unavailable'],
    [pulls, [{}]],
    [pulls, [{ ...issue, updated_at: 'invalid' }]],
    [pulls, [{ ...issue, number: 0 }]],
    [[{ ...pull, labels: [{}] }], issues],
    [[...pulls, { ...pull, merged_at: undefined }], issues],
  ]) {
    await assert.rejects(publishActivity(cwd, async url =>
      Response.json(url.includes('/pulls?') ? changes : roadmap)), /Invalid GitHub/);
    assert.equal(git('--git-dir=remote.git', 'rev-parse', 'activity-data'), goodHead);
  }
  // Pause one writer after reading the branch, then let another writer advance it.
  let resume;
  const paused = new Promise(resolve => { resume = resolve; });
  const slow = publishActivity(cwd, async url => {
    await paused;
    return Response.json(url.includes('/pulls?') ? pulls : [issue]);
  });
  issues.length = 0;
  await refresh();
  resume();
  await assert.rejects(slow);
  assert.deepEqual(snapshot().roadmap, []);
  const before = snapshot();
  await assert.rejects(publishActivity(cwd, async () => new Response(null, { status: 403 })));
  await assert.rejects(publishActivity(cwd, async () => Response.json([])));
  assert.deepEqual(snapshot(), before);
  assert.equal(git('--git-dir=remote.git', 'ls-tree', '--name-only', 'activity-data'), 'activity.json');
  assert.equal(git('--git-dir=remote.git', 'branch', '--format=%(refname:short)'), 'activity-data');
});

test('a sparse checkout fetches the previous snapshot without a lazy network read', async t => {
  const cwd = mkdtempSync(join(tmpdir(), 'medis-sparse-'));
  t.after(() => rmSync(cwd, { recursive: true, force: true }));
  const git = (...args) => execFileSync('git', args, { cwd, encoding: 'utf8' }).trim();
  git('init', '-q', '--bare', 'remote.git');
  git('--git-dir=remote.git', 'config', 'uploadpack.allowFilter', 'true');
  for (const name of ['seed', 'reader']) {
    git('init', '-q', '-b', 'main', name);
    git('-C', name, 'remote', 'add', 'origin', join(cwd, 'remote.git'));
  }
  const request = async url => Response.json(url.includes('/pulls?') ? [pull] : []);
  assert.equal(await publishActivity(join(cwd, 'seed'), request), 'published');
  git('-C', 'reader', 'config', 'remote.origin.promisor', 'true');
  git('-C', 'reader', 'config', 'remote.origin.partialclonefilter', 'blob:none');
  const previous = process.env.GIT_NO_LAZY_FETCH;
  t.after(() => {
    if (previous === undefined) delete process.env.GIT_NO_LAZY_FETCH;
    else process.env.GIT_NO_LAZY_FETCH = previous;
  });
  process.env.GIT_NO_LAZY_FETCH = '1';
  assert.equal(await publishActivity(join(cwd, 'reader'), request), 'unchanged');
});
