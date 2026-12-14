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
import { createAppHeader, createTabBar, type AppSection } from './ui/app-shell.ts';
import { renderModelDetailView } from './ui/model-detail-view.ts';
import { renderManualsView } from './ui/manuals-view.ts';
import { applyTheme, currentTheme } from './ui/theme.ts';

const registry = registryData as unknown as ModelRegistry;
const pipeline = pipelineData as unknown as DevelopmentPipeline;

const appRoot = document.getElementById('app')!;
const shellInfo = {
  modelsInDevelopment: pipeline.models.length,
  repository: registry.repository,
  productionPlatform: registry.productionPlatform,
};
let activeViewer: ViewerShell | null = null;
let activeIpcViewer: IpcViewerShell | null = null;

type ParsedRoute =
  | { view: 'library' }
  | { view: 'pipeline' }
  | { view: 'manuals' }
  | { view: 'model'; modelId: string }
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
  if (segments[0] === 'manuals') {
    return { view: 'manuals' };
  }
  if (segments[0] === 'model' && segments[1]) {
    return { view: 'model', modelId: decodeURIComponent(segments[1]) };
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

  window.scrollTo(0, 0);
  const mainHost = document.createElement('div');

  if (route.view === 'model') {
    const model = registry.models.find((m) => m.id === route.modelId);
    if (model) {
      appRoot.appendChild(mainHost);
      renderModelDetailView(mainHost, registry, model);
      return;
    }
  }

  const section: AppSection =
    route.view === 'pipeline' ? null : route.view === 'manuals' ? 'manuals' : 'explore';
  appRoot.append(createAppHeader(section, shellInfo), mainHost, createTabBar(section));

  if (route.view === 'pipeline') {
    renderPipelineDashboard(mainHost, pipeline, {
      onOpenModel: (id) => navigateTo(`#/viewer/${encodeURIComponent(id)}`),
      onOpenLibrary: () => navigateTo('#/library'),
    });
    return;
  }
  if (route.view === 'manuals') {
    renderManualsView(mainHost, registry);
    return;
  }

  renderLibraryView(mainHost, registry, pipeline.models.length);
}

applyTheme(currentTheme());
window.addEventListener('hashchange', renderRoute);
renderRoute();
