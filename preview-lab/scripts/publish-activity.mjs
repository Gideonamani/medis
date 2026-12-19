import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { generateActivity } from './generate-activity.mjs';

const ref = 'refs/heads/activity-data';

export async function publishActivity(cwd, request = fetch) {
  const git = (args, input) => execFileSync('git', args, { cwd, input, encoding: 'utf8' }).trim();
  const head = git(['ls-remote', 'origin', ref]).split('\t')[0];
  let previous;
  if (head) {
    // Sparse checkouts inherit blob:none. Fetch this one-file tip eagerly so git show stays offline.
    git(['fetch', '--no-filter', '--no-tags', '--depth=1', 'origin', ref]);
    if (git(['rev-parse', 'FETCH_HEAD']) !== head) throw new Error('Activity branch advanced during fetch');
    previous = JSON.parse(git(['show', head + ':activity.json']));
  }

  const feed = await generateActivity(request, process.env.GITHUB_TOKEN, { strict: true });
  if (!feed.recentChanges.length) throw new Error('Missing merge history. Keeping the last snapshot.');
  if (previous) {
    if (previous.generatedAt >= feed.generatedAt) return 'stale';
    if (['recentChanges', 'roadmap'].every(key => JSON.stringify(previous[key]) === JSON.stringify(feed[key]))) {
      return 'unchanged';
    }
  }

  // Build a single-file tree without checking out or executing anything from the data branch.
  const blob = git(['hash-object', '-w', '--stdin'], JSON.stringify(feed) + '\n');
  const tree = git(['mktree'], '100644 blob ' + blob + '\tactivity.json\n');
  const commit = git(['-c', 'user.name=github-actions[bot]',
    '-c', 'user.email=41898282+github-actions[bot]@users.noreply.github.com',
    'commit-tree', tree, ...(head ? ['-p', head] : []), '-m', 'Refresh Pipeline activity']);
  // An ordinary push rejects a competing update instead of overwriting it.
  git(['push', 'origin', commit + ':' + ref]);
  return 'published';
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  console.log(await publishActivity(process.cwd()));
}
