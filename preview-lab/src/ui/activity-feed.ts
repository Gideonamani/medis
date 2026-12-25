import type { PipelineActivity } from '../types/pipeline.ts';

const remote = 'https://raw.githubusercontent.com/Gideonamani/medis/activity-data/activity.json';

function validRows(rows: unknown, kind: 'pull' | 'issues'): boolean {
  if (!Array.isArray(rows) || rows.length > 12) return false;
  const dateKey = kind === 'pull' ? 'mergedAt' : 'updatedAt';
  const valid = rows.every(row =>
    row && Number.isSafeInteger(row.number) && row.number > 0 &&
    row.url === `https://github.com/Gideonamani/medis/${kind}/${row.number}` &&
    typeof row.title === 'string' && row.title.trim().length > 0 && Array.isArray(row.labels) &&
    row.labels.every((label: unknown) => typeof label === 'string') &&
    ('mergedAt' in row) === (kind === 'pull') &&
    typeof row[dateKey] === 'string' && Number.isFinite(Date.parse(row[dateKey])));
  return valid && new Set(rows.map(row => row.number)).size === rows.length;
}

export async function latestActivity(request = fetch): Promise<PipelineActivity | null> {
  async function read(url: string) {
    try {
      const response = await request(url, {
        credentials: 'omit', referrerPolicy: 'no-referrer', cache: 'no-cache', signal: AbortSignal.timeout(3000),
      });
      if (!response.ok) return null;
      const data: PipelineActivity = await response.json();
      if (typeof data.generatedAt !== 'string' || !Number.isFinite(Date.parse(data.generatedAt)) ||
          !validRows(data.recentChanges, 'pull') || !validRows(data.roadmap, 'issues') ||
          !(data.recentChanges.length || data.roadmap.length)) return null;
      return data;
    } catch {
      return null;
    }
  }
  const [live, bundled] = await Promise.all([read(remote), read('data/activity.json')]);
  if (!live || !bundled) return live ?? bundled;
  return Date.parse(live.generatedAt) >= Date.parse(bundled.generatedAt) ? live : bundled;
}
