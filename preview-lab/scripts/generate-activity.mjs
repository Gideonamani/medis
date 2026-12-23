import { mkdir, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';

const repo = 'Gideonamani/medis';
const priority = new Set(['preview-lab', 'enhancement', 'architecture', 'ux', 'agent-ready', 'feature']);
const limit = 12;

function entry(item, kind) {
  return {
    number: item.number,
    title: item.title.trim(),
    labels: item.labels.map(label => label.name),
    url: 'https://github.com/' + repo + '/' + kind + '/' + item.number,
  };
}

export function formatActivity(pulls, issues) {
  const recentChanges = pulls
    .filter(p => p.base.ref === 'main' && p.merged_at)
    .sort((a, b) => b.merged_at.localeCompare(a.merged_at))
    .slice(0, limit)
    .map(p => ({ ...entry(p, 'pull'), mergedAt: p.merged_at }));
  const preferred = item => Number(item.labels.some(label => priority.has(label.toLowerCase())));
  const roadmap = issues
    .filter(i => !i.pull_request && i.state === 'open')
    .map(i => ({ ...entry(i, 'issues'), updatedAt: i.updated_at }))
    .sort((a, b) => preferred(b) - preferred(a) || b.updatedAt.localeCompare(a.updatedAt))
    .slice(0, limit);
  return { generatedAt: new Date().toISOString(), recentChanges, roadmap };
}

function validDate(value) {
  return typeof value === 'string' && Number.isFinite(Date.parse(value));
}

// Validate before filtering. A missing state or merge date can silently drop a row.
function validRow(row, pulls) {
  if (!Number.isSafeInteger(row?.number) || row.number <= 0 ||
      typeof row.title !== 'string' || !row.title.trim() || !validDate(row.updated_at) ||
      !Array.isArray(row.labels) || !row.labels.every(label => typeof label?.name === 'string')) {
    return false;
  }
  return pulls
    ? typeof row.base?.ref === 'string' && (row.merged_at === null || validDate(row.merged_at))
    : row.state === 'open';
}

export async function generateActivity(request = fetch, token = process.env.GITHUB_TOKEN, { strict = false } = {}) {
  const signal = AbortSignal.timeout(15000);
  async function list(query) {
    const rows = [];
    for (let page = 1; ; page++) {
      const response = await request('https://api.github.com/repos/' + repo + '/' + query +
        '&sort=updated&direction=desc&per_page=100&page=' + page, {
        headers: token ? { Authorization: 'Bearer ' + token } : {},
        signal,
      });
      if (!response.ok) throw new Error('GitHub HTTP ' + response.status);
      const batch = await response.json();
      if (!Array.isArray(batch) || !batch.every(row => validRow(row, query.startsWith('pulls')))) {
        throw new Error('Invalid GitHub activity response');
      }
      rows.push(...batch);
      if (batch.length < 100) return rows;
      // A PR cannot have merged after its last update.
      if (query.startsWith('pulls')) {
        const oldest = formatActivity(rows, []).recentChanges[limit - 1];
        if (oldest && oldest.mergedAt >= batch.at(-1).updated_at) return rows;
      }
    }
  }
  try {
    return formatActivity(...await Promise.all([list('pulls?state=closed&base=main'), list('issues?state=open')]));
  } catch (error) {
    if (strict) throw error;
    console.warn('Pipeline activity unavailable. Building with model stages only.');
    return formatActivity([], []);
  }
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const dir = new URL('../public/data/', import.meta.url);
  await mkdir(dir, { recursive: true });
  await writeFile(new URL('activity.json', dir), JSON.stringify(await generateActivity()));
}
