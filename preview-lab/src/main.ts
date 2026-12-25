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
  hasIpcForEngine,
  parseIpcQueryParams,
} from './ipc/ipc-catalog.ts';
import { renderHomeView } from './ui/home-view.ts';
import { renderLibraryView } from './ui/library-view.ts';
import { renderPipelineView } from './ui/pipeline-view.ts';
import { ViewerShell } from './ui/viewer-shell.ts';
import { IpcViewerShell } from './ui/ipc-viewer-shell.ts';
import { createAppHeader, createTabBar, sectionHash, type AppSection } from './ui/app-shell.ts';
import { renderModelDetailView } from './ui/model-detail-view.ts';
import { renderFigureListView, renderManualsView } from './ui/manuals-view.ts';
import { renderAboutView } from './ui/about-view.ts';
import { findActivity } from './arcade/teardown-order.ts';
import { ARCADE_GAMES, renderArcadeView, renderTeardownList } from './ui/arcade-view.ts';
import { ArcadePlay } from './ui/arcade-play.ts';
import { QuizPlay } from './ui/quiz-play.ts';
import { findBank } from './quiz/quiz-banks.ts';
import { applyMotionPreference, lastSection, setLastSection } from './ui/preferences.ts';
import { watchInput } from './ui/input-kind.ts';
import { applyTheme, currentTheme } from './ui/theme.ts';
import { currentModelId } from './retired-models.ts';
import { shortName } from './ui/model-text.ts';
import { engineName, setPageTitle } from './ui/page-title.ts';

const registry = registryData as unknown as ModelRegistry;
const pipeline = pipelineData as unknown as DevelopmentPipeline;

const appRoot = document.getElementById('app')!;
const shellInfo = {
  modelsInDevelopment: pipeline.models.length,
  repository: registry.repository,
};
let activeViewer: ViewerShell | null = null;
let activeIpcViewer: IpcViewerShell | null = null;
let activeArcade: ArcadePlay | null = null;
let activeQuiz: QuizPlay | null = null;
let leaveHome: (() => void) | null = null;

type ParsedRoute =
  | { view: 'home' }
  | { view: 'library' }
  | { view: 'pipeline' }
  | { view: 'manuals'; engineId?: string }
  | { view: 'about' }
  | { view: 'arcade'; game?: import('./arcade/arcade-game.ts').ArcadeMode; activity?: string; fromModel?: boolean; quiz?: string }
  | { view: 'model'; modelId: string }
  | { view: 'viewer'; modelId: string; params: URLSearchParams }
  | { view: 'ipc'; engineId: string; figureId?: string; params: URLSearchParams };

function parseHashRoute(): ParsedRoute {
  const rawHash = window.location.hash.replace(/^#/, '');
  const [pathPart, queryPart] = rawHash.split('?');
  const segments = pathPart.split('/').filter(Boolean);
  const params = new URLSearchParams(queryPart ?? '');

  if (segments[0] === 'library') {
    return { view: 'library' };
  }
  if (segments[0] === 'pipeline') {
    return { view: 'pipeline' };
  }
  if (segments[0] === 'manuals') {
    return { view: 'manuals', engineId: segments[1] ? decodeURIComponent(segments[1]) : undefined };
  }
  if (segments[0] === 'about') {
    return { view: 'about' };
  }
  if (segments[0] === 'arcade' && segments[1] === 'quiz' && segments[2]) {
    return { view: 'arcade', quiz: decodeURIComponent(segments[2]) };
  }
  if (segments[0] === 'arcade') {
    return {
      view: 'arcade',
      game: segments[1] === 'find' || segments[1] === 'job' || segments[1] === 'internals' ||
        segments[1] === 'missing-snap' || segments[1] === 'missing-recall' || segments[1] === 'teardown' ||
        segments[1] === 'quick'
        ? segments[1]
        : undefined,
      activity: segments[2] ? decodeURIComponent(segments[2]) : undefined,
      fromModel: params.get('from') === 'model',
    };
  }
  if (segments[0] === 'model' && segments[1]) {
    return { view: 'model', modelId: currentModelId(decodeURIComponent(segments[1])) };
  }
  if (segments[0] === 'viewer' && segments[1]) {
    return {
      view: 'viewer',
      modelId: currentModelId(decodeURIComponent(segments[1])),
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
  return { view: 'home' };
}

/** The tab a page belongs to. Pipeline and About open from the menu and belong to none. */
function sectionOf(view: ParsedRoute['view']): AppSection {
  switch (view) {
    case 'home':
    case 'manuals':
    case 'arcade':
      return view;
    case 'ipc':
      return 'manuals';
    case 'library':
    case 'model':
    case 'viewer':
      return 'explore';
    default:
      return null;
  }
}

const gameTitle = (mode: string): string => ARCADE_GAMES.find((game) => game.mode === mode)?.title ?? 'Arcade';

function navigateTo(hash: string): void {
  if (window.location.hash === hash) {
    renderRoute();
  } else {
    window.location.hash = hash;
  }
}

function wideHeader(active: AppSection): HTMLElement {
  const header = createAppHeader(active, shellInfo);
  header.classList.add('wide-only');
  return header;
}

function renderRoute(): void {
  const route = parseHashRoute();
  const section = sectionOf(route.view);
  if (section) setLastSection(section);
  leaveHome?.();
  leaveHome = null;
  activeArcade?.dispose();
  activeArcade = null;
  activeQuiz?.dispose();
  activeQuiz = null;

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
        onOpenFullViewer: (modelId) => navigateTo(`#/viewer/${encodeURIComponent(modelId)}`),
        header: wideHeader('manuals'),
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

    setPageTitle(`${shortName(entry)} in 3D`);
    activeViewer = new ViewerShell({
      host: appRoot,
      registry,
      entry,
      initialState,
      header: createAppHeader('explore', shellInfo),
      onSwitchModel: (modelId) => navigateTo(`#/viewer/${encodeURIComponent(modelId)}`),
    });
    void activeViewer.mount();
    return;
  }

  window.scrollTo(0, 0);
  const mainHost = document.createElement('div');

  const activity = route.view === 'arcade' && route.game === 'teardown' ? findActivity(route.activity) : undefined;
  if (route.view === 'arcade' && route.game && (route.game !== 'teardown' || activity)) {
    appRoot.appendChild(mainHost);
    setPageTitle(activity?.title ?? gameTitle(route.game), 'Arcade');
    activeArcade = new ArcadePlay({
      host: mainHost,
      registry,
      mode: route.game,
      activity: route.activity,
      fromModel: route.fromModel,
      header: wideHeader('arcade'),
      onExit: () => navigateTo(
        !activity ? '#/arcade' : route.fromModel ? `#/model/${encodeURIComponent(activity.model)}` : '#/arcade/teardown'
      ),
    });
    void activeArcade.mount();
    return;
  }

  const bank = route.view === 'arcade' ? findBank(route.quiz) : undefined;
  if (bank) {
    appRoot.appendChild(mainHost);
    setPageTitle(bank.title, 'Arcade');
    activeQuiz = new QuizPlay({ host: mainHost, registry, bank, header: wideHeader('arcade') });
    void activeQuiz.mount();
    return;
  }

  if (route.view === 'model') {
    const model = registry.models.find((m) => m.id === route.modelId);
    if (model) {
      appRoot.appendChild(mainHost);
      setPageTitle(shortName(model));
      renderModelDetailView(mainHost, registry, model);
      return;
    }
  }

  // Pages one level down have their own back header on phones; wide screens keep the app header.
  if (route.view === 'pipeline' || route.view === 'about') {
    setPageTitle(route.view === 'pipeline' ? 'Pipeline' : 'About');
    mainHost.className = 'sub-page';
    appRoot.append(wideHeader(null), mainHost);
    if (route.view === 'pipeline') renderPipelineView(mainHost, pipeline, registry.repository);
    else renderAboutView(mainHost, registry);
    return;
  }
  if (route.view === 'arcade' && route.game === 'teardown') {
    mainHost.className = 'sub-page';
    appRoot.append(wideHeader('arcade'), mainHost);
    setPageTitle(gameTitle('teardown'), 'Arcade');
    renderTeardownList(mainHost);
    return;
  }
  if (route.view === 'manuals' && route.engineId && hasIpcForEngine(route.engineId)) {
    mainHost.className = 'sub-page';
    appRoot.append(wideHeader('manuals'), mainHost);
    const engine = registry.models.find((m) => m.id === route.engineId);
    setPageTitle(engine ? `${engineName(engine)} parts catalogue` : 'Manuals');
    renderFigureListView(mainHost, registry, route.engineId);
    return;
  }

  appRoot.append(createAppHeader(section, shellInfo), mainHost, createTabBar(section));

  if (route.view === 'manuals') {
    setPageTitle('Manuals');
    renderManualsView(mainHost, registry);
    return;
  }
  if (route.view === 'arcade') {
    setPageTitle('Arcade');
    renderArcadeView(mainHost);
    return;
  }

  if (route.view === 'home') {
    setPageTitle();
    leaveHome = renderHomeView(mainHost, registry);
    return;
  }

  setPageTitle('Explore');
  renderLibraryView(mainHost, registry);
}

applyTheme(currentTheme());
applyMotionPreference();
watchInput();
window.addEventListener('hashchange', renderRoute);
// Opened without naming a page: back to the tab last used. Links always open what they name.
if (/^#?\/?$/.test(window.location.hash)) window.history.replaceState(null, '', sectionHash(lastSection()));
renderRoute();
