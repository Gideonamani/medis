import './ui/styles.css';
import registryData from '../registry/models.json';
import pipelineData from '../registry/pipeline.json';
import type { ModelRegistry } from './types/registry.ts';
import type { DevelopmentPipeline } from './types/pipeline.ts';
import { deserializeSceneStateFromParams } from './state/scene-serializer.ts';
import { renderLibraryView } from './ui/library-view.ts';
import { renderPipelineDashboard } from './ui/pipeline-dashboard.ts';
import { ViewerShell } from './ui/viewer-shell.ts';
import { icons } from './ui/icons.ts';

const registry = registryData as unknown as ModelRegistry;
const pipeline = pipelineData as unknown as DevelopmentPipeline;

const appRoot = document.getElementById('app')!;
let activeViewer: ViewerShell | null = null;

type ParsedRoute =
  | { view: 'library' }
  | { view: 'pipeline' }
  | { view: 'viewer'; modelId: string; params: URLSearchParams };

function parseHashRoute(): ParsedRoute {
  const rawHash = window.location.hash.replace(/^#/, '') || '/library';
  const [pathPart, queryPart] = rawHash.split('?');
  const segments = pathPart.split('/').filter(Boolean);
  const params = new URLSearchParams(queryPart ?? '');

  if (segments[0] === 'pipeline') {
    return { view: 'pipeline' };
  }
  if (segments[0] === 'viewer' && segments[1]) {
    return {
      view: 'viewer',
      modelId: decodeURIComponent(segments[1]),
      params,
    };
  }
  return { view: 'library' };
}

function navigateTo(hash: string): void {
  if (window.location.hash === hash) {
    renderRoute();
  } else {
    window.location.hash = hash;
  }
}

function renderSiteHeader(active: 'library' | 'pipeline'): HTMLElement {
  const header = document.createElement('header');
  header.className = 'site-header';
  header.innerHTML = `
    <div class="site-header-inner">
      <div class="brand">
        <div class="brand-mark">${icons.cube(18)}</div>
        <div>
          MEDIS Preview Lab
          <span class="brand-sub">Mechanical Engineering Design Intelligence System</span>
        </div>
      </div>

      <nav class="nav-tabs" aria-label="Primary navigation">
        <button class="nav-tab ${active === 'library' ? 'active' : ''}" data-nav="library">
          ${icons.grid(16)} 3D Model Library
        </button>
        <button class="nav-tab ${active === 'pipeline' ? 'active' : ''}" data-nav="pipeline">
          ${icons.timeline(16)} Dev Pipeline &amp; Timeline
        </button>
      </nav>

      <div class="header-meta">
        <span class="staging-pill" title="Experimental staging previews — separate from 4212PistonEngine production">
          <span class="staging-dot"></span> Staging Environment
        </span>
        <a
          class="btn btn-sm hide-mobile"
          href="${registry.productionPlatform.url}"
          target="_blank"
          rel="noopener"
        >
          4212PistonEngine ${icons.externalLink(13)}
        </a>
      </div>
    </div>
  `;

  header.querySelector('[data-nav="library"]')?.addEventListener('click', () => navigateTo('#/library'));
  header.querySelector('[data-nav="pipeline"]')?.addEventListener('click', () => navigateTo('#/pipeline'));
  return header;
}

function renderRoute(): void {
  if (activeViewer) {
    activeViewer.dispose();
    activeViewer = null;
  }

  const route = parseHashRoute();
  appRoot.innerHTML = '';

  if (route.view === 'viewer') {
    const entry =
      registry.models.find((m) => m.id === route.modelId) ?? registry.models[0];
    const initialState = deserializeSceneStateFromParams(entry.id, route.params);

    activeViewer = new ViewerShell({
      host: appRoot,
      registry,
      entry,
      initialState,
      onNavigateLibrary: () => navigateTo('#/library'),
      onNavigatePipeline: () => navigateTo('#/pipeline'),
      onSwitchModel: (modelId) => navigateTo(`#/viewer/${encodeURIComponent(modelId)}`),
    });
    void activeViewer.mount();
    return;
  }

  appRoot.appendChild(renderSiteHeader(route.view));
  const mainHost = document.createElement('div');
  appRoot.appendChild(mainHost);

  if (route.view === 'pipeline') {
    renderPipelineDashboard(mainHost, pipeline, {
      onOpenModel: (id) => navigateTo(`#/viewer/${encodeURIComponent(id)}`),
      onOpenLibrary: () => navigateTo('#/library'),
    });
    return;
  }

  renderLibraryView(mainHost, registry, pipeline, {
    onOpenModel: (id) => navigateTo(`#/viewer/${encodeURIComponent(id)}`),
    onOpenPipeline: () => navigateTo('#/pipeline'),
  });
}

window.addEventListener('hashchange', renderRoute);
renderRoute();
