import '@fontsource/roboto/latin-400.css';
import '@fontsource/roboto/latin-500.css';
import '@fontsource/roboto/latin-700.css';
import './ui/styles.css';
import registryData from '../registry/models.json';
import pipelineData from '../registry/pipeline.json';
import type { ModelRegistry } from './types/registry.ts';
import type { DevelopmentPipeline } from './types/pipeline.ts';
import { deserializeSceneStateFromParams } from './state/scene-serializer.ts';
import {
  DEFAULT_IPC_ENGINE_ID,
  findIpcFigure,
  getIpcFiguresForEngine,
  parseIpcQueryParams,
} from './ipc/ipc-catalog.ts';
import { renderLibraryView } from './ui/library-view.ts';
import { renderPipelineDashboard } from './ui/pipeline-dashboard.ts';
import { ViewerShell } from './ui/viewer-shell.ts';
import { IpcViewerShell } from './ui/ipc-viewer-shell.ts';
import { icons } from './ui/icons.ts';
import { openSettingsSheet } from './ui/settings-sheet.ts';
import { applyTheme, currentTheme } from './ui/theme.ts';

const registry = registryData as unknown as ModelRegistry;
const pipeline = pipelineData as unknown as DevelopmentPipeline;

const appRoot = document.getElementById('app')!;
let activeViewer: ViewerShell | null = null;
let activeIpcViewer: IpcViewerShell | null = null;

type ParsedRoute =
  | { view: 'library' }
  | { view: 'pipeline' }
  | { view: 'viewer'; modelId: string; params: URLSearchParams }
  | { view: 'ipc'; engineId: string; figureId?: string; params: URLSearchParams };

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
  if (segments[0] === 'ipc') {
    const engineId = segments[1] ? decodeURIComponent(segments[1]) : DEFAULT_IPC_ENGINE_ID;
    const figureId = segments[2] ? decodeURIComponent(segments[2]) : undefined;
    return {
      view: 'ipc',
      engineId,
      figureId,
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
        <button class="nav-tab" data-nav="ipc">
          ${icons.layers(16)} 3D Parts Catalog (IPC)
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
        <button class="menu-btn" data-settings="1" aria-label="Settings">${icons.menu(22)}</button>
      </div>
    </div>
  `;

  header.querySelector('[data-nav="library"]')?.addEventListener('click', () => navigateTo('#/library'));
  header
    .querySelector('[data-nav="ipc"]')
    ?.addEventListener('click', () => navigateTo(`#/ipc/${encodeURIComponent(DEFAULT_IPC_ENGINE_ID)}/cylinder-piston-valve`));
  header.querySelector('[data-nav="pipeline"]')?.addEventListener('click', () => navigateTo('#/pipeline'));
  header.querySelector('[data-settings]')?.addEventListener('click', () => openSettingsSheet());
  return header;
}

function renderRoute(): void {
  const route = parseHashRoute();

  // Fast path: switching between IPC figures on the SAME engine reuses the loaded GLB in memory.
  if (route.view === 'ipc') {
    const engineId =
      getIpcFiguresForEngine(route.engineId).length > 0
        ? route.engineId
        : DEFAULT_IPC_ENGINE_ID;
    const figure = findIpcFigure(engineId, route.figureId);
    const entry = registry.models.find((m) => m.id === engineId) ?? registry.models[0];

    if (figure && activeIpcViewer && activeIpcViewer.currentEngineId === engineId) {
      activeIpcViewer.switchFigure(figure, parseIpcQueryParams(engineId, route.params));
      return;
    }

    if (activeViewer) {
      activeViewer.dispose();
      activeViewer = null;
    }
    if (activeIpcViewer) {
      activeIpcViewer.dispose();
      activeIpcViewer = null;
    }

    appRoot.innerHTML = '';
    if (figure) {
      activeIpcViewer = new IpcViewerShell({
        host: appRoot,
        registry,
        entry,
        figures: getIpcFiguresForEngine(engineId),
        initialFigure: figure,
        initialQuery: parseIpcQueryParams(engineId, route.params),
        onNavigateLibrary: () => navigateTo('#/library'),
        onNavigatePipeline: () => navigateTo('#/pipeline'),
        onOpenFullViewer: (modelId) => navigateTo(`#/viewer/${encodeURIComponent(modelId)}`),
        onSelectFigure: (figId) =>
          navigateTo(`#/ipc/${encodeURIComponent(engineId)}/${encodeURIComponent(figId)}`),
      });
      void activeIpcViewer.mount();
      return;
    }
  }

  if (activeViewer) {
    activeViewer.dispose();
    activeViewer = null;
  }
  if (activeIpcViewer) {
    activeIpcViewer.dispose();
    activeIpcViewer = null;
  }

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

  appRoot.appendChild(renderSiteHeader(route.view === 'pipeline' ? 'pipeline' : 'library'));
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
    onOpenIpc: (id) => {
      const firstFig = findIpcFigure(id);
      if (firstFig) {
        navigateTo(`#/ipc/${encodeURIComponent(id)}/${encodeURIComponent(firstFig.figureId)}`);
      }
    },
    onOpenPipeline: () => navigateTo('#/pipeline'),
  });
}

applyTheme(currentTheme());
window.addEventListener('hashchange', renderRoute);
renderRoute();
