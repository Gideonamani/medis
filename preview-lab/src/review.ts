/** Separate entry point for the trusted review host. No production registry or fallback model. */
import '@fontsource/roboto/latin-400.css';
import '@fontsource/roboto/latin-500.css';
import '@fontsource/roboto/latin-700.css';
import './ui/styles.css';
import './review.css';
import { ViewerShell } from './ui/viewer-shell.ts';
import { watchInput } from './ui/input-kind.ts';
import { applyMotionPreference } from './ui/preferences.ts';
import { applyTheme, isThemeId, THEME_STORAGE_KEY } from './ui/theme.ts';
import { deserializeSceneStateFromParams } from './state/scene-serializer.ts';
import type { ModelRegistry, PreviewModelEntry } from './types/registry.ts';

interface Review {
  pr: number;
  sha: string;
  target: string;
  mode: 'static' | 'motion';
  name: string;
  expires: string;
  requested: string;
  run: number;
  asset: PreviewModelEntry['asset'];
  metrics: PreviewModelEntry['metrics'];
  clips: Record<string, number>;
}

const repo = 'https://github.com/Gideonamani/medis';
const host = document.querySelector<HTMLElement>('#app')!;
let viewer: ViewerShell | undefined;

function entryFor(r: Review): PreviewModelEntry {
  const motion = r.mode === 'motion';
  return {
    id: r.target, revision: r.sha, sourceCommit: r.sha, status: 'Under Review',
    name: r.name, designation: r.name, category: r.target === 'pa24' ? 'Powerplant Installation' : 'Subassembly',
    evidenceTier: 'illustrative', lastUpdated: r.requested, summary: 'Temporary engineering review',
    engineeringScope: r.mode, disclaimer: 'No clearance approval', thumbnail: '', sourcePath: '',
    asset: r.asset, metrics: r.metrics,
    defaultView: { distanceScale: matchMedia('(max-width: 520px)').matches ? 3.15 : 2.7 },
    animations: motion ? [
      { role: 'operating', name: 'operating-cycle', durationSec: r.clips['operating-cycle'] },
      { role: 'exploded', name: 'exploded', durationSec: r.clips.exploded },
      { role: 'reassembly', name: 'reassembly (reverse)', reverseOf: 'exploded', durationSec: r.clips.exploded },
    ] : [],
    completeness: { complete: false, operating: motion ? 'present' : 'missing',
      exploded: motion ? 'present' : 'missing', reassembly: motion ? 'reverse' : 'missing' },
  };
}

function status(r: Review) {
  const header = document.createElement('details');
  header.className = 'review';
  const title = document.createElement('summary');
  title.textContent = 'PR #' + r.pr + ' · ' + r.sha.slice(0, 8) +
    (r.mode === 'static' ? ' · Static review' : ' · Motion review') + ' · Unverified';
  const link = document.createElement('a');
  link.href = repo + '/actions/runs/' + r.run;
  link.textContent = 'Check results';
  const details = document.createElement('div');
  details.textContent = r.name + ' · ' + r.metrics.partsCount.toLocaleString() +
    ' mesh nodes · GLB checks passed · No clearance approval · Expires ' +
    new Date(r.expires).toLocaleString() + ' · ';
  details.append(link);
  header.append(title, details);
  return header;
}

function unavailable() {
  viewer?.dispose();
  viewer = undefined;
  host.textContent = 'Review unavailable. Check the latest successful preview on the open pull request.';
  host.className = 'review-error';
}

async function openReview() {
  const response = await fetch('./review.json', { cache: 'no-store' });
  if (!response.ok) throw Error('Unavailable review');
  const r: Review = await response.json();
  const entry = entryFor(r);
  const registry: ModelRegistry = {
    schema: 'medis.preview-registry/v1', generatedAt: r.requested, models: [entry],
    repository: 'Gideonamani/medis', releaseTag: '', assetBaseUrl: './',
    productionPlatform: { name: '', repository: '', url: '' },
  };
  document.title = 'PR #' + r.pr + ' · ' + r.name + ' · MEDIS';
  const params = new URLSearchParams(location.hash.split('?')[1]);
  viewer = new ViewerShell({
    entry, host, registry, header: status(r),
    initialState: deserializeSceneStateFromParams(entry.id, params),
    onSwitchModel: () => location.reload(),
  });
  const mounted = viewer.mount();
  const back = host.querySelector<HTMLAnchorElement>('.v-top a')!;
  back.href = repo + '/pull/' + r.pr;
  back.setAttribute('aria-label', 'Back to the pull request');
  window.addEventListener('hashchange', () => {
    if (location.hash.startsWith('#/model/')) location.assign(back.href);
  });
  const timer = setInterval(async () => {
    try {
      if ((await fetch('./status', { cache: 'no-store' })).ok) return;
    } catch { /* Fail closed if the host cannot verify the current revision. */ }
    clearInterval(timer);
    unavailable();
  }, 60000);
  await mounted;
  requestAnimationFrame(() => requestAnimationFrame(() => {
    if (!host.querySelector<HTMLButtonElement>('.v-top [data-act=present]:enabled')) return;
    performance.mark('review-ready');
    console.info('MEDIS review', {
      run: r.run, sha: r.sha, browserMs: Math.round(performance.now()),
      requestToViewMs: Date.now() - Date.parse(r.requested),
    });
  }));
}

let theme: string | null = null;
try { theme = localStorage.getItem(THEME_STORAGE_KEY); } catch { /* Browser storage disabled. */ }
applyTheme(theme && isThemeId(theme) ? theme : 'teal-dark', false);
applyMotionPreference();
watchInput();
void openReview().catch(unavailable);
