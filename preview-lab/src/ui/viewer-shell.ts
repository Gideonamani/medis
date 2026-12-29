import { showQr } from './qr-modal.ts';
import {
  dockButtonMarkup,
  nextPingState,
  playButtonMarkup,
  presentFullscreenAction,
  presentShortcut,
  syncPresentDock,
} from './present.ts';
import { operatingParts, resolveMotionParts } from '../selection/motion-parts.ts';
import * as THREE from 'three';
import type { ModelRegistry, PreviewModelEntry } from '../types/registry.ts';
import type {
  SceneStateV1,
  SectionAxis,
  SelectionLevel,
  VisualizationMode,
} from '../types/scene-state.ts';
import type { EngineeringHierarchy, PresetViewId } from '../types/viewer.ts';
import { ModelAssetLoader, downloadBytes, modelBytes } from '../assets/model-loader.ts';
import { SceneManager } from '../scene/scene-manager.ts';
import { attachCanvasGestures, DOUBLE_TAP_MS } from '../interaction/gesture-controller.ts';
import {
  buildEngineeringHierarchy,
  canonicalSystemPartIds,
  isHardwarePart,
  isSharedSystemInterface,
  partsBeforeTeardownLayer,
  resolveSelectionTargetIds,
  systemExplorerTiers,
  teardownExplorerLayers,
} from '../selection/hierarchy-resolver.ts';
import {
  DARK_LINES_PALETTE,
  LIGHT_LINES_PALETTE,
  SelectionVisualManager,
} from '../selection/selection-manager.ts';
import { featureSheetFor } from '../features/feature-catalog.ts';
import { FeatureOverlay } from '../features/feature-overlay.ts';
import { placesInMesh, type LabelArea } from '../features/feature-layout.ts';
import {
  featureIdsFor, featureLabel, featureListRows, featuresPanelMarkup, featuresViewMatches, targetHasFeatures,
  type FeaturesView,
} from '../features/feature-panel.ts';
import type { FeatureSheet } from '../types/features.ts';
import { VisibilityHistory } from '../history/visibility-history.ts';
import { buildShareableUrl, resolveVisibilityMasks } from '../state/scene-serializer.ts';
import { getAllIpcFigures, hasIpcForEngine } from '../ipc/ipc-catalog.ts';
import { triggerDataUrlDownload, triggerFileDownload } from '../feedback/feedback-reporter.ts';
import { ComponentContextMenu, type ContextMenuActionHandlers } from './context-menu.ts';
import { shouldAutoShowGestureGuide, showGestureGuide } from './gesture-guide.ts';
import { openSettingsSheet } from './settings-sheet.ts';
import { eyeAction, eyeIcon, eyeLabel, showingNote, showingState } from './visibility-eye.ts';
import { showBenchCard, showBenchStatus } from '../perf/bench-card.ts';
import { escapeHtml, formatMb } from './html.ts';
import { icons } from './icons.ts';
import { confirmDownload, showLoadError } from './load-state.ts';
import { shortName } from './model-text.ts';
import { openReportSheet } from './report-sheet.ts';
import {
  focusMode,
  reduceMotion,
  selectionDetails,
  setFocusMode,
  setSelectionDetails,
  setShowFloorGrid,
  setOrientationMarker,
  orientationMarker,
  showFloorGrid,
  showTriad,
  setTapTogglesControls,
  tapTogglesControls,
  motionsOpenTo,
  setMotionsOpenTo,
  partsPick,
  setPartsPick,
  motionOrderChoice,
  setMotionOrderChoice,
  type MotionsOpenTo,
} from './preferences.ts';
import { isDarkTheme, themeColor, THEME_EVENT } from './theme.ts';
import { showToast } from './toast.ts';
import {
  findCatalogueItem,
  patchList,
  selectAllState,
  selectionLevelLabels,
  visibilityLabel,
} from './viewer-helpers.ts';
import { clipProgress, clipTime, groupMotions, motionListMarkup, motionsFor, renderMotionList, takesTurns, type Motion } from './motions.ts';
import { motionStage } from './stage-focus.ts';
import { LessonView, type MotionView } from './lesson-view.ts';
import { motionView } from './lesson-contract.ts';
import { hasStageWindows, stageWindow } from './stage-segments.ts';
import { legendMarkup, renderPlayerView, stageAt, type PlayerMode, type Stage, type PlayerState } from './motion-player.ts';
import { BackLayers } from './back-layers.ts';
import { capturePointer, phoneLimits, ResizeDrag } from './resize-drag.ts';
import { keyboardRoom, PARTS_PICKS, PARTS_SHEET_MIN, visibleFilter, type PartsPick } from './parts-picker.ts';
import { layerAfter, teardownStep, teardownWords } from './teardown.ts';
import {
  STANDARD_ORDER, fullOrder, moveRole, orderEditorMarkup, orderMotions, startOwnOrder, toggleSkipped,
  type MotionOrderChoice,
} from './motion-order.ts';
import { SYSTEM_TAXONOMY } from '../selection/system-taxonomy.ts';
import { shareLink } from '../share-link.ts';
import { MARKER_DESCRIPTION, markerMarkup, viewBasis } from './orientation-marker.ts';
import {
  CAMERA_VIEWS,
  openCameraSheet,
  openPerformanceSheet,
  openShareSheet,
  openViewSheet,
  runViewAction,
  viewMarkup,
  type ViewOptions,
} from './viewer-sheets.ts';

/** Models that share part ids with an engine whose catalogue exists. */
const CATALOGUE_ENGINE: Record<string, string> = {
  'c172p-o320-d2j-installation': 'lycoming-o320-d2j',
};

const SYSTEM_LABELS = new Map<string, string>(
  [...SYSTEM_TAXONOMY.systems, SYSTEM_TAXONOMY.installationGroup].map((system) => [system.id, system.label])
);

const SECTION_AXES: Array<{ id: SectionAxis; label: string }> = [
  { id: 'x', label: 'Front–back' },
  { id: 'y', label: 'Top–bottom' },
  { id: 'z', label: 'Left–right' },
];

type Panel = 'parts' | 'part' | 'section' | 'motions' | 'player' | 'features' | 'views' | 'system';
type ExplorerMode = 'systems' | 'teardown' | 'parts';

/** A part whose features are open, with what to put back when they are closed. */
interface Study {
  partId: string;
  /** What was isolated before, and how deep the undo list was. */
  isolated: string[] | null;
  undoDepth: number;
  camera: { pos: [number, number, number]; target: [number, number, number] } | null;
  motion: { role: string; playing: boolean; progress: number } | null;
  partsOpen: boolean;
  /** Opened from a row of the list, so Back returns there: to this selection and place. */
  fromList: boolean;
  selected: string | null;
  scroll: number;
  cardFromList: boolean;
}

/** What a single tap leads to waits this long, so a double tap can cancel it. */
const TAP_SETTLE_MS = DOUBLE_TAP_MS + 20;
/** How long the controls take to fade out or in when they are hidden or shown. */
const CHROME_FADE_MS = 100;
/** How long the view takes to move to a part in Focus mode. */
const FOCUS_GLIDE_MS = 650;

interface PartGroup {
  key: string;
  label: string;
  note: string;
  ids: string[];
}

/** The count of parts a system shares with others, as a pill; nothing when there are none. */
function sharedPill(count: number): string {
  return count
    ? `<small class="v-interface-pill" title="Parts this system shares with another system">${count} shared</small>`
    : '';
}

export class ViewerShell {
  private readonly host: HTMLElement;
  private readonly registry: ModelRegistry;
  private readonly entry: PreviewModelEntry;
  private readonly initialState: SceneStateV1 | null;
  private readonly header: HTMLElement;
  private readonly onSwitchModel: (modelId: string) => void;

  private readonly loader = new ModelAssetLoader();
  private readonly history = new VisibilityHistory();
  private readonly visualManager = new SelectionVisualManager();
  private readonly contextMenu = new ComponentContextMenu();
  private readonly motions: Motion[];
  private readonly wide = window.matchMedia('(min-width: 821px) and (min-height: 521px)');
  /** A phone on its side: the panels have their own column beside the model. */
  private readonly sideways = window.matchMedia('(orientation: landscape) and (max-height: 520px)');

  private root!: HTMLElement;
  private sceneManager: SceneManager | null = null;
  private disposeGestures: (() => void) | null = null;
  private hierarchy: EngineeringHierarchy | null = null;
  private motionIsolated = false;
  private motionParts = new Map<string, string[]>();
  private flowFocus = new Map<string, string[]>();
  /** Motions that open in a view of their own, by clip. */
  private motionViews = new Map<string, MotionView>();
  private readonly lessonView = new LessonView();
  /** The engineering system each flow clip belongs to, as the model's study says. */
  private readonly flowSystems = new Map<string, string>();
  private flowMeta = new Map<
    string,
    {
      label: string;
      description: string;
      colors: Array<[string, string]>;
      stages: Stage[];
    }
  >();

  private selectedAnchorPartId: string | null = null;
  /** On-demand part details override when Selection Details preference is off. */
  private partDetailsForced = false;
  private selectionLevel: SelectionLevel = 'part';
  private listLevel: SelectionLevel = 'part';
  private vizMode: VisualizationMode = 'solid';
  private presetView: PresetViewId | null = 'iso';
  private partsOpen = this.wide.matches;
  private sectionOpen = false;
  private motionsOpen = false;
  /** A computer's View card; a phone has a sheet. */
  private viewsOpen = false;
  private playerMode: PlayerMode = motionsOpenTo() === 'row' ? 'row' : 'detail';
  private lastMotionRole: string | null = null;
  private motionChoice: MotionOrderChoice | null = null;
  /** The heights a phone's lists were dragged to, a kind of list at a time. */
  private readonly sheetHeights = new Map<string, number>();
  private sheetDrag: { resize: ResizeDrag; kind: string } | null = null;
  private drag: { row: HTMLElement; list: HTMLElement; grip: HTMLElement; id: number } | null = null;
  private backLayers: BackLayers | null = null;
  private sheetWatcher: MutationObserver | null = null;
  private swipeStart: { x: number; y: number } | null = null;
  private swiped = false;
  private partSearch = '';
  private explorerMode: ExplorerMode = 'parts';
  /** The parts panel lists only what is on screen. */
  private visibleOnly = false;
  private activeSystemId: string | null = null;
  private activeTeardownLayer: number | null = null;
  /** On a phone, a focused system has a short bar; this asks for the list of its parts instead. */
  private systemBrowsing = false;
  private hideHardware = false;
  private readonly collapsedTiers = new Set<string>();
  /** Assemblies folded away in the Part list. */
  private readonly collapsedGroups = new Set<string>();
  private featureOverlay: FeatureOverlay | null = null;
  /** The labels switched on, for each feature sheet looked at. */
  private readonly shownFeatures = new Map<string, Set<string>>();
  /** The feature being studied: its row is open and all its places are marked. */
  private activeFeatureId: string | null = null;
  private study: Study | null = null;
  /** The part card: picked from the list, so it has a way back there; and opened out or not. */
  private partFromList = false;
  private partExpanded = false;
  /** A part picked by the press-and-hold menu has no card until Details or a tap asks for it. */
  private cardHeldBack = false;
  private listScroll = 0;
  /** The list was reopened by that way back, so closing it lets the selection go too. */
  private returnedToList = false;
  /** The part being studied stands alone, so its selection colour is left off. */
  private highlightOff = false;
  /** Controls hidden, leaving only the model. */
  private immersive = false;
  private immersiveHintShown = false;
  /** Finishes a fade: takes the faded controls out of the layout, or lets the shown ones fade in. */
  private chromeFadeTimer: number | null = null;
  /** The view was cleared by asking for full screen, so asking again brings it all back. */
  private askedFullscreen = false;
  private pendingTap: number | null = null;
  /** The part under the last single tap. A double tap acts on it, even if the view has shifted. */
  private tappedPartId: string | null = null;

  private stepIndex: number | null = null;
  private activeClipName: string | null = null;
  private activeClipDuration = 0;
  private activeClipTime = 0;
  private activeClipPlaying = false;
  private activeClipReversed = false;

  private disposed = false;

  private presenting = false;
  private pinging = false;
  private keyHandler: ((e: KeyboardEvent) => void) | null = null;
  /** Present asked the browser for full screen, so stopping Present gives it back. */
  private presentTookFullscreen = false;
  /** Leaving the browser's full screen (Esc, back gesture) brings the controls back and ends Present. */
  private readonly fullscreenHandler = () => {
    if (document.fullscreenElement) return;
    this.setImmersive(false);
    if (this.presenting) this.togglePresent();
  };
  private readonly themeHandler = () => {
    this.sceneManager?.setBackgroundTheme(isDarkTheme());
    this.syncLinesPalette();
    if (this.vizMode === 'lines') this.sceneManager?.requestRender();
  };
  private readonly layoutHandler = () => {
    this.partsOpen = this.wide.matches;
    this.motionsOpen = false;
    this.syncChrome();
  };

  constructor(params: {
    host: HTMLElement;
    registry: ModelRegistry;
    entry: PreviewModelEntry;
    initialState: SceneStateV1 | null;
    header: HTMLElement;
    onSwitchModel: (modelId: string) => void;
  }) {
    this.host = params.host;
    this.registry = params.registry;
    this.entry = params.entry;
    this.initialState = params.initialState;
    this.header = params.header;
    this.onSwitchModel = params.onSwitchModel;
    this.motions = motionsFor(params.entry.animations);
  }

  async mount(): Promise<void> {
    document.body.classList.add('viewer-locked');
    this.renderShellSkeleton();
    this.backLayers = new BackLayers(() => this.topLayer());
    this.visualManager.onSeeThrough = (on) => this.sceneManager?.setSeeThrough(on);
    // Sheets and the press-and-hold menu come and go on the page body, outside `syncChrome`.
    this.sheetWatcher = new MutationObserver(() => this.backLayers?.sync());
    this.sheetWatcher.observe(document.body, { childList: true });

    const canvasHost = this.host.querySelector<HTMLElement>('[data-canvas-host]')!;
    this.sceneManager = new SceneManager({
      container: canvasHost,
      onRender: () => {
        this.updateAxes();
        this.featureOverlay?.update();
      },
      onAnimationTime: (time, duration) => {
        this.activeClipTime = time;
        this.activeClipDuration = duration;
        this.syncScrubber();
      },
    });
    this.sceneManager.setFloorGridVisible(showFloorGrid());
    this.featureOverlay = new FeatureOverlay(
      this.host.querySelector<HTMLElement>('.v-stage')!,
      this.host.querySelector('.v-float'),
      {
        camera: () => {
          const state = this.sceneManager?.getCameraState();
          return state ? { ...state, orthographic: state.projection === 'orthographic' } : null;
        },
        project: (point) => this.sceneManager!.projectWorldToViewport(point),
        isCutAway: (point) => this.sceneManager?.isCutAway(point) ?? false,
        area: () => this.labelArea(),
      }
    );

    this.history.subscribe((ev) => {
      this.visualManager.setVisibilityState({
        hidden: ev.hidden,
        translucent: ev.translucent,
        isolated: ev.isolated,
      });
      // If the currently selected part just became hidden, clear active highlight so it doesn't linger.
      if (this.selectedAnchorPartId && !this.visualManager.isPartVisible(this.selectedAnchorPartId)) {
        this.selectedAnchorPartId = null;
        this.visualManager.setSelection([]);
      }
      this.sceneManager?.requestRender();
      this.syncChrome();
    });

    const gestures = attachCanvasGestures(
      this.sceneManager.canvas,
      {
        onSingleTap: (pt) => this.handlePickSelect(pt.clientX, pt.clientY),
        onDoubleTap: () => this.handleDoubleTap(),
        onContextAction: (pt) => this.handleContextAction(pt.clientX, pt.clientY, pt.pointerType !== 'mouse'),
      },
      { multiTapWindowMs: DOUBLE_TAP_MS }
    );
    this.disposeGestures = gestures.dispose;
    // After the camera is dragged the picker no longer matches a named view.
    this.sceneManager.canvas.addEventListener('pointermove', (e) => {
      if (e.buttons) this.presetView = null;
    });

    this.bindChrome();
    this.bindKeyboardShortcuts();
    window.addEventListener(THEME_EVENT, this.themeHandler);
    window.visualViewport?.addEventListener('resize', this.syncKeyboard);
    this.root.addEventListener('focusin', this.syncKeyboard);
    this.root.addEventListener('focusout', () => window.setTimeout(this.syncKeyboard));
    this.wide.addEventListener('change', this.layoutHandler);
    this.sideways.addEventListener('change', this.layoutHandler);
    document.addEventListener('fullscreenchange', this.fullscreenHandler);
    this.syncTriad();
    this.syncChrome();

    await this.loadActiveModel();

    if (!this.disposed && this.sceneManager?.flags.bench) {
      // Benchmark mode (issue #29): no gesture guide; run the fixed camera path once loaded.
      window.setTimeout(() => void this.runBenchmark(), 600);
    } else if (!this.disposed && shouldAutoShowGestureGuide()) {
      showGestureGuide();
    }
  }

  dispose(): void {
    this.root.querySelector<HTMLDialogElement>('dialog.v-qr')?.close();
    this.disposed = true;
    this.sheetWatcher?.disconnect();
    this.backLayers?.dispose();
    this.backLayers = null;
    this.cancelPendingTap();
    document.querySelector('[data-bench-card]')?.remove();
    showBenchStatus(null);
    document.body.classList.remove('viewer-locked');
    this.loader.abortPending();
    this.contextMenu.hide();
    if (this.keyHandler) {
      window.removeEventListener('keydown', this.keyHandler);
      this.keyHandler = null;
    }
    window.removeEventListener(THEME_EVENT, this.themeHandler);
    window.visualViewport?.removeEventListener('resize', this.syncKeyboard);
    this.clearChromeFade();
    this.wide.removeEventListener('change', this.layoutHandler);
    this.sideways.removeEventListener('change', this.layoutHandler);
    document.removeEventListener('fullscreenchange', this.fullscreenHandler);
    if (document.fullscreenElement) void document.exitFullscreen();
    this.disposeGestures?.();
    this.visualManager.dispose();
    this.featureOverlay?.dispose();
    this.featureOverlay = null;
    this.sceneManager?.dispose();
    this.sceneManager = null;
    this.hierarchy = null;
    delete (window as unknown as Record<string, unknown>).__MEDIS_LAB__;
    this.host.innerHTML = '';
  }

  private async runBenchmark(): Promise<void> {
    if (this.disposed || !this.sceneManager) return;
    const result = await this.sceneManager.runBenchmark({
      modelId: this.entry.id,
      onStatus: (t) => showBenchStatus(t),
    });
    showBenchStatus(null);
    if (!result || this.disposed) return;
    (window as unknown as Record<string, unknown>).__MEDIS_BENCH__ = result;
    console.info('[medis-bench]', JSON.stringify(result));
    showBenchCard(result, { rerun: () => void this.runBenchmark() });
  }

  private renderShellSkeleton(): void {
    this.host.innerHTML = `
      <div class="v-root">
        <div class="v-body">
          <div class="v-main">
            <header class="v-top">
              <a class="icon-link" href="#/model/${encodeURIComponent(this.entry.id)}" aria-label="Back to the model page">${icons.arrowLeft(24)}</a>
              <h1 class="v-title">${escapeHtml(shortName(this.entry))}</h1>
              <button class="icon-link" data-act="present" aria-label="Present" aria-keyshortcuts="P" title="Present (P)" disabled>
                <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
                  <path d="M2 4h20M4 4v12h16V4M12 16v5m-4 0h8"/><path d="m10 8 4 2-4 2z" fill="currentColor"/>
                </svg>
              </button>
              <button class="icon-link" data-act="help" aria-label="How to move around">${icons.help(22)}</button>
              <button class="icon-link" data-act="settings" aria-label="Settings">${icons.settings(22)}</button>
              <button class="icon-link" data-act="share" aria-label="Share this view">${icons.share(22)}</button>
            </header>
            <div class="v-stage">
              <div class="viewer-canvas-host" data-canvas-host="1"></div>
              <svg class="v-axes" data-axes="1" viewBox="0 0 48 48" role="img" aria-label="${MARKER_DESCRIPTION}"></svg>
              <div class="v-legend v-flow-legend" data-legend="1" hidden></div>
              <div class="v-float">
                <div class="v-notice" data-notice="1" role="status" hidden></div>
                ${this.playerMarkup()}
              </div>
              <aside class="v-side v-side-right" data-right="1" aria-label="Details" hidden></aside>
              <aside class="v-side v-side-card" data-card="1" aria-label="Parts and motions" hidden></aside>
              <div class="loading-overlay" data-loading-overlay="1">
                <div class="loading-card">
                  <div class="loading-title">${escapeHtml(this.entry.name)}</div>
                  <div class="loading-note">${formatMb(modelBytes(this.entry))} download</div>
                  <div class="loading-bar-bg">
                    <div class="loading-bar-fill" data-loading-fill="1" style="width:6%;"></div>
                  </div>
                  <div class="loading-note" data-loading-msg="1">Starting…</div>
                </div>
              </div>
            </div>
            <div class="v-bottom" data-bottom="1"></div>
            <div class="v-present" data-present-dock role="group" aria-label="Presentation controls" tabindex="-1" hidden>
              <button class="v-dock-button" data-act="play" data-playing="false" aria-keyshortcuts="Space">${playButtonMarkup(false)}</button>
              <button class="v-dock-button" data-act="ping" aria-keyshortcuts="L" aria-pressed="false" title="Ping (L)">${dockButtonMarkup(icons.ping(24), 'Ping', 'L')}</button>
              <button class="v-dock-button" data-act="qr" aria-keyshortcuts="Q" title="QR (Q)">${dockButtonMarkup(icons.qr(24), 'QR', 'Q')}</button>
              <button class="v-dock-button" data-act="present-reset">${dockButtonMarkup(icons.reset(24), 'Reset camera')}</button>
              <button class="v-dock-button" data-act="share">${dockButtonMarkup(icons.share(24), 'Share')}</button>
              <span class="v-dock-divider" aria-hidden="true"></span>
              <button class="v-dock-button" data-act="present" aria-keyshortcuts="Escape" title="Exit (Esc)">${dockButtonMarkup(icons.close(24), 'Exit', 'Esc')}</button>
            </div>
          </div>
        </div>
      </div>
    `;
    this.root = this.host.querySelector<HTMLElement>('.v-root')!;
    this.root.prepend(this.header);
  }

  private playerMarkup(): string {
    return this.motions.length ? '<div class="v-player" data-player="float" hidden></div>' : '';
  }

  private async loadActiveModel(): Promise<void> {
    const overlay = this.host.querySelector<HTMLElement>('[data-loading-overlay]');
    if (overlay) {
      const allowed = await confirmDownload(
        overlay,
        this.entry.id,
        downloadBytes(this.entry),
        () => {
          window.location.hash = `#/model/${encodeURIComponent(this.entry.id)}`;
        }
      );
      if (!allowed || this.disposed) return;
    }
    const fill = this.host.querySelector<HTMLElement>('[data-loading-fill]');
    const msg = this.host.querySelector<HTMLElement>('[data-loading-msg]');

    try {
      const bundle = await this.loader.loadModel(this.entry, this.registry, (p) => {
        if (fill) fill.style.width = `${p.percent}%`;
        if (msg) msg.textContent = p.message;
      });
      if (this.disposed || !this.sceneManager) return;

      this.hierarchy = buildEngineeringHierarchy(bundle.gltf.scene, bundle.contract);
      this.visualManager.attachHierarchy(this.hierarchy);
      const embeddedStudy = (bundle.gltf.scene.userData?.study ?? {}) as {
        systems?: NonNullable<typeof bundle.contract>['systems'];
        motions?: NonNullable<typeof bundle.contract>['motions'];
      };
      const studySystems = bundle.contract?.systems?.length ? bundle.contract.systems : (embeddedStudy.systems ?? []);
      const studyMotions = bundle.contract?.motions?.length ? bundle.contract.motions : (embeddedStudy.motions ?? []);
      const stagesByMotion = new Map(
        studyMotions
          .filter((m) => typeof m.id === 'string' && Array.isArray(m.stages))
          .map((m) => [
            m.id,
            m.stages!,
          ])
      );
      const operating = this.motions.find(m => m.role === 'operating');
      const clip = bundle.gltf.animations.find(c => c.name === operating?.clip);
      if (clip) {
        const display = studyMotions.find(m => m.id === clip.name)?.display;
        const ids = operatingParts(this.hierarchy, clip, display?.focus ?? display?.visiblePartIds);
        if (ids.length && ids.length < this.hierarchy.parts.size) this.motionParts.set(clip.name, ids);
      }
      for (const system of studySystems) {
        if (typeof system.motionId !== 'string' || !Array.isArray(system.componentIds)) continue;
        const reveal = new Set(Array.isArray(system.revealGhostIds) ? system.revealGhostIds : []);
        const ids = resolveMotionParts(this.hierarchy, system.componentIds.filter(id => !reveal.has(id)));
        const participants = resolveMotionParts(this.hierarchy, system.componentIds);
        if (ids.length && participants.length < this.hierarchy.parts.size) {
          this.motionParts.set(system.motionId, participants);
        }
        const view = motionView(this.hierarchy, system, (axis, at) => this.sceneManager!.sectionPositionAt(axis, at));
        // A motion with its own view leaves the fading to X-ray, so Solid shows every part.
        if (view) this.motionViews.set(system.motionId, view);
        else if (ids.length) this.flowFocus.set(system.motionId, ids);
        if (typeof system.systemId === 'string') this.flowSystems.set(system.motionId, system.systemId);
        const colors = Object.entries(system.fluidColors ?? {}).filter(
          (entry): entry is [string, string] => typeof entry[1] === 'string' && entry[1].length > 0
        );
        const stages = (stagesByMotion.get(system.motionId) ?? []).map(stage =>
          motionStage(this.entry.id, system.motionId, stage, system.componentIds));
        if (colors.length || stages.length) {
          this.flowMeta.set(system.motionId, {
            label: system.label ?? system.motionId,
            description: system.description ?? '',
            colors,
            stages,
          });
        }
      }
      this.sceneManager.setModel(
        bundle.gltf.scene,
        bundle.gltf.animations,
        {
          transferBytes: bundle.transferBytes,
          decodedBytes: bundle.decodedBytes,
          loadTimeMs: bundle.loadTimeMs,
        },
        this.entry.defaultView
      );

      // Hydrate shareable URL scene state if present.
      this.openPick(partsPick(this.hasTeardownLayers()));
      if (this.initialState) {
        this.applySceneState(this.initialState);
      }

      this.root.querySelector<HTMLButtonElement>('.v-top [data-act="present"]')!.disabled = false;
      if (overlay) overlay.style.display = 'none';
      this.syncChrome();
      (window as unknown as Record<string, unknown>).__MEDIS_LAB__ = {
        ready: true,
        modelId: this.entry.id,
        getDiagnostics: () => this.sceneManager?.getDiagnostics() ?? null,
        getPartsCount: () => this.hierarchy?.parts.size ?? 0,
        getHiddenCount: () => this.history.hiddenCount,
        getSelectedId: () => this.selectedAnchorPartId,
        getCamera: () => this.sceneManager?.getCameraState() ?? null,
        captureCanvasPng: () => this.sceneManager?.captureScreenshot() ?? null,
        hidePartById: (id: string) => this.history.hide([id], `Hide ${id}`),
        undo: () => this.history.undo(),
        setVizMode: (m: VisualizationMode) => this.setVizMode(m),
        applyPreset: (p: PresetViewId) => this.sceneManager?.applyPresetView(p, false),
        getShareUrl: () => this.currentShareUrl(),
        getFeatureLabels: () => this.featureOverlay?.describe() ?? [],
      };
    } catch (err) {
      if (err instanceof DOMException && err.name === 'AbortError') return;
      if (overlay) {
        showLoadError(overlay, {
          error: err,
          repository: this.registry.repository,
          onRetry: () => this.onSwitchModel(this.entry.id),
        });
      }
    }
  }

  private applySceneState(state: SceneStateV1): void {
    if (!this.sceneManager || !this.hierarchy) return;
    state = resolveVisibilityMasks(state, this.hierarchy.parts.keys(), this.entry.revision);

    if (state.selectionLevel) {
      // The link says what its sender had in hand; the reader's own pick stays remembered.
      this.openPick(state.selectionLevel === 'feature' ? 'part' : state.selectionLevel);
    }
    if (state.vizMode) {
      this.vizMode = state.vizMode;
      this.syncLinesPalette();
      this.visualManager.setVisualizationMode(state.vizMode);
      this.sceneManager.setRefinerSuspended(state.vizMode === 'lines');
    }

    const validPart = (id: string) => this.hierarchy!.parts.has(id);
    const hidden = (state.hidden ?? []).filter(validPart);
    const translucent = (state.translucent ?? []).filter(validPart);
    const isolated = (state.isolated ?? []).filter(validPart);
    const skippedCount =
      (state.hidden?.length ?? 0) - hidden.length +
      (state.translucent?.length ?? 0) - translucent.length +
      (state.isolated?.length ?? 0) - isolated.length;

    this.history.hydrate({
      hidden,
      translucent,
      isolated: isolated.length > 0 ? isolated : null,
    });

    if (state.selected && validPart(state.selected)) {
      this.selectPartById(state.selected);
    }

    if (state.section && state.section.axis !== 'none') {
      const planes = this.sceneManager.updateSectionPlane(state.section);
      this.visualManager.setClippingPlanes(planes);
    }

    if (state.camera) {
      this.presetView = null;
      this.sceneManager.restoreSharedCamera(state.camera);
    }

    if (state.animation?.clip) {
      const info = this.sceneManager.selectClip(state.animation.clip, Boolean(state.animation.reversed));
      if (info) {
        this.activeClipName = state.animation.clip;
        // A shared link that says how it looked keeps that look.
        if (!state.vizMode && !state.section) this.syncLessonView();
        this.activeClipDuration = info.duration;
        this.activeClipReversed = Boolean(state.animation.reversed);
        this.activeClipPlaying = Boolean(state.animation.playing);
        this.activeClipTime = state.animation.time;
        this.sceneManager.seekAnimation(state.animation.time);
        this.sceneManager.setAnimationPlaying(this.activeClipPlaying);
        this.syncMotionStageEmphasis(true);
        this.syncExplorerVisuals();
      }
    }

    if (state.selectionLevel === 'feature' && state.selected && validPart(state.selected)
      && featureSheetFor(this.entry.id, state.selected)) {
      // The link brought its own view: there is nothing earlier to go back to but the whole model.
      this.study = {
        partId: state.selected, isolated: null, undoDepth: -2, camera: null, motion: null,
        partsOpen: this.partsOpen, fromList: false, selected: null, scroll: 0, cardFromList: false,
      };
    }

    if (state.visibilityWarning) {
      showToast("Shared visibility could not be restored (different revision or incomplete link)");
    } else if (skippedCount > 0) {
      showToast(`Opened the shared view (${skippedCount} parts changed in this revision)`);
    } else if (state.camera || hidden.length > 0 || state.selected) {
      showToast('Opened the shared view');
    }
  }

  private currentShareUrl(): string {
    return buildShareableUrl(this.captureCurrentSceneState(), window.location.href, this.hierarchy?.parts.keys());
  }

  private captureCurrentSceneState(): SceneStateV1 {
    const cam = this.sceneManager?.getCameraState();
    const sec = this.sceneManager?.currentSectionState;
    const anim = this.sceneManager?.getAnimationState() ?? null;

    return {
      schema: 'medis.scene-state/v1',
      v: 1,
      model: this.entry.id,
      rev: this.entry.revision,
      camera: cam,
      selected: this.study?.partId ?? this.selectedAnchorPartId,
      selectionLevel: this.study ? 'feature' : this.selectionLevel,
      hidden: Array.from(this.history.hiddenIds),
      translucent: Array.from(this.history.translucentIds),
      isolated: this.history.isolatedIds ? Array.from(this.history.isolatedIds) : undefined,
      vizMode: this.vizMode,
      section: sec && sec.axis !== 'none' ? sec : undefined,
      animation: anim,
    };
  }

  /** What a tap takes hold of. Features belong to one part, so at that level a tap takes the part. */
  private targetLevel(): 'part' | 'subassembly' | 'system' {
    return this.selectionLevel === 'feature' ? 'part' : this.selectionLevel;
  }

  private resolveTarget(partId: string): { targetId: string; targetLabel: string; partIds: string[] } | null {
    if (!this.hierarchy) return null;
    const target = resolveSelectionTargetIds(this.hierarchy, partId, this.targetLevel());
    // "General" is the placeholder for parts with no assembly of their own.
    const part = this.hierarchy.parts.get(partId);
    if (target?.targetLabel === 'General' && part) {
      const label = this.hasNamedAssemblies(part.systemId)
        ? `${part.systemLabel}, other parts`
        : part.systemLabel;
      return { ...target, targetLabel: label };
    }
    return target;
  }

  private hasNamedAssemblies(systemId: string): boolean {
    return Array.from(this.hierarchy?.parts.values() ?? []).some(
      (part) => part.systemId === systemId && part.subassemblyLabel !== 'General'
    );
  }

  private getActiveSelectionTarget(): { targetId: string; targetLabel: string; partIds: string[] } | null {
    return this.selectedAnchorPartId ? this.resolveTarget(this.selectedAnchorPartId) : null;
  }

  /** `sync: false` highlights the part but leaves the controls as they are for now. */
  private selectPartById(partId: string | null, sync = true): void {
    if (partId !== this.selectedAnchorPartId) this.partExpanded = false;
    this.cardHeldBack = false;
    this.partFromList = false;
    this.returnedToList = false;
    // A part picked while the View card is up is what the reader now wants to read about.
    if (partId) this.viewsOpen = false;
    this.selectedAnchorPartId = partId;
    this.partDetailsForced = false;
    if (!partId) this.selectionLevel = this.tapLevel();
    if (!partId || !this.hierarchy) {
      // Nothing left to move to.
      this.sceneManager?.cancelFocus();
      this.visualManager.setSelection([]);
      this.sceneManager?.requestRender();
      this.syncChrome();
      return;
    }

    const resolved = resolveSelectionTargetIds(this.hierarchy, partId, this.targetLevel());
    if (!resolved) return;

    this.visualManager.setSelection(resolved.partIds);
    this.highlightOff = false;
    this.sceneManager?.requestRender();
    if (sync) this.syncChrome();
  }

  /**
   * One tap, one layer: a part is selected; empty space clears the feature being studied, unselects,
   * closes the motion picker, then hides or shows the controls. An open Parts list or section panel
   * keeps them in place. With tap-to-toggle turned off in the View sheet, taps leave the controls as
   * they are: hidden ones come back from the long-press menu, Escape, or leaving full screen.
   */
  private handlePickSelect(clientX: number, clientY: number): void {
    if (this.pinging) {
      this.sceneManager?.pingAt(clientX, clientY);
      return;
    }
    const dismissedMenu = performance.now() - this.contextMenu.dismissedAt < 1000;
    this.contextMenu.dismissedAt = 0;
    this.contextMenu.hide();
    this.cancelPendingTap();
    if (!this.sceneManager || !this.hierarchy) return;
    const systemIds = this.activeSystemId
      ? new Set(canonicalSystemPartIds(this.hierarchy, this.activeSystemId)) : null;
    const mesh = this.sceneManager.pickMeshAt(clientX, clientY, systemIds
      ? candidate => systemIds.has(this.hierarchy!.meshToPartId.get(candidate) ?? '') : undefined);
    const partId = mesh ? (this.hierarchy.meshToPartId.get(mesh) ?? null) : null;
    if (this.presenting) {
      this.selectionLevel = this.tapLevel();
      if (!this.study) this.selectPartById(partId);
      return;
    }
    this.tappedPartId = partId;

    if (this.study) {
      // The part stays in hand while its features are open; a tap off it folds the open feature.
      if (!partId && !dismissedMenu) {
        if (this.activeFeatureId) this.setActiveFeature(null);
        else if (tapTogglesControls()) this.setImmersive(!this.immersive);
      }
      return;
    }

    if (partId) {
      // Highlight at once. The details wait: opening them resizes the view under a second tap.
      this.selectionLevel = this.tapLevel();
      this.selectPartById(partId, false);
      this.pendingTap = window.setTimeout(() => {
        this.pendingTap = null;
        if (!this.wide.matches) this.motionsOpen = false;
        // Respect the tap-controls preference while exposing details in Systems mode.
        if (tapTogglesControls()) {
          if (this.activeSystemId && this.hierarchy?.parts.has(partId)) {
            this.partDetailsForced = true;
            if (!this.wide.matches) this.partsOpen = false;
          }
          if (selectionDetails() || this.partDetailsForced) this.setImmersive(false);
        }
        this.syncChrome();
        // Not before: a view that moves on the first tap would carry the part from under a second.
        this.followSelection(true);
      }, TAP_SETTLE_MS);
    } else if (dismissedMenu) {
      return;
    } else if (this.selectedAnchorPartId) {
      this.selectPartById(null);
    } else if (this.motionsOpen && !this.immersive) {
      this.motionsOpen = false;
      this.syncChrome();
    } else if (tapTogglesControls() && (this.immersive || (!this.partsOpen && !this.sectionOpen))) {
      this.pendingTap = window.setTimeout(() => {
        this.pendingTap = null;
        this.setImmersive(!this.immersive);
      }, TAP_SETTLE_MS);
    }
  }

  /** Double tap: hides the part first tapped, or on empty space brings the last one back. */
  private handleDoubleTap(): void {
    if (this.presenting) return;
    this.cancelPendingTap();
    this.contextMenu.hide();
    const partId = this.tappedPartId;
    this.tappedPartId = null;
    // Hiding the only part on show would leave nothing to study.
    if (this.study) return;
    if (partId) {
      const resolved = this.resolveTarget(partId);
      if (resolved) this.history.hide(resolved.partIds, `Hide ${resolved.targetLabel}`);
      return;
    }
    const undone = this.history.restoreLastHidden();
    if (undone) {
      showToast(undone.startsWith('Hide ') ? `${undone.slice(5)} brought back` : 'Brought back');
    }
  }

  private cancelPendingTap(): void {
    if (this.pendingTap !== null) window.clearTimeout(this.pendingTap);
    this.pendingTap = null;
  }

  private setImmersive(on: boolean): void {
    if (this.immersive === on) return;
    this.immersive = on;
    if (!on) this.askedFullscreen = false;
    this.fadeChrome(on);
    this.backLayers?.sync();
    if (on && !this.immersiveHintShown) {
      this.immersiveHintShown = true;
      const touch = window.matchMedia('(pointer: coarse)').matches;
      showToast(
        tapTogglesControls()
          ? `${touch ? 'Tap' : 'Click'} empty space to show the controls`
          : `${touch ? 'Press and hold' : 'Right-click'} the model to show the controls`
      );
    }
  }

  /**
   * Hiding fades the controls out, then takes them out of the layout so the model fills the screen;
   * showing puts them back see-through, then fades them in. Reduce motion skips the fade.
   */
  private fadeChrome(hide: boolean): void {
    this.clearChromeFade();
    const classes = this.root.classList;
    if (reduceMotion()) {
      classes.toggle('is-chrome-faded', hide);
      classes.toggle('is-immersive', hide);
      return;
    }
    if (hide) {
      classes.add('is-chrome-faded');
      this.chromeFadeTimer = window.setTimeout(() => {
        this.chromeFadeTimer = null;
        classes.add('is-immersive');
      }, CHROME_FADE_MS);
    } else {
      classes.add('is-chrome-faded');
      classes.remove('is-immersive');
      // Lay the controls out see-through first, so taking the class off below fades them in.
      void this.root.offsetWidth;
      classes.remove('is-chrome-faded');
    }
  }

  private clearChromeFade(): void {
    if (this.chromeFadeTimer !== null) window.clearTimeout(this.chromeFadeTimer);
    this.chromeFadeTimer = null;
  }

  private handleContextAction(clientX: number, clientY: number, touch: boolean): void {
    if (this.presenting) return;
    this.cancelPendingTap();
    if (!this.sceneManager || !this.hierarchy) return;
    const mesh = this.sceneManager.pickMeshAt(clientX, clientY);
    const partId = mesh ? (this.hierarchy.meshToPartId.get(mesh) ?? null) : null;
    // The menu and the part's card say the same things, so only one is up at a time.
    const cardWasUp = partId !== null && partId === this.selectedAnchorPartId && this.cardShowing();
    if (partId) {
      if (partId !== this.selectedAnchorPartId) {
        this.selectionLevel = this.tapLevel();
        this.selectPartById(partId, false);
      }
      this.cardHeldBack = true;
      this.syncChrome();
    }
    const restoreCard = () => {
      if (!cardWasUp) return;
      this.cardHeldBack = false;
      this.syncChrome();
    };

    // Over empty space the menu holds only Restore all and the controls.
    const target = partId ? this.getActiveSelectionTarget() : null;
    const hasHiddenOrIsolated = this.history.hiddenCount > 0 || this.history.isolatedIds !== null;
    const controls = { hidden: this.immersive, onToggle: () => this.setImmersive(!this.immersive) };
    if (!target) {
      this.contextMenu.show(clientX, clientY, null, this.contextHandlers(null), controls, hasHiddenOrIsolated, touch);
      return;
    }

    const allTranslucent = target.partIds.every((id) => this.history.translucentIds.has(id));
    this.contextMenu.show(
      clientX,
      clientY,
      {
        label: target.targetLabel,
        id: target.targetId,
        levelLabel: this.targetLevel(),
        detail: target.partIds.length === 1
          ? this.hierarchy.parts.get(target.partIds[0])?.partNumber
          : `${target.partIds.length} parts`,
        isTranslucent: allTranslucent,
        hasHiddenOrIsolated,
        hasFeatures: targetHasFeatures(target.partIds, (partId) => featureSheetFor(this.entry.id, partId)),
      },
      { ...this.contextHandlers(target), onClose: restoreCard },
      controls,
      hasHiddenOrIsolated,
      touch
    );
  }

  private contextHandlers(target: { partIds: string[]; targetLabel: string } | null): ContextMenuActionHandlers {
    return {
      onDetails: () => this.openSelectionDetails(),
      onHide: () => this.hideSelection(),
      onIsolate: () => this.isolateSelection(),
      onToggleTranslucent: () => {
        if (target) this.history.toggleTranslucent(target.partIds, `Translucent ${target.targetLabel}`);
      },
      onFocus: () => this.changeFocusMode(true),
      onFeatures: () => {
        if (target?.partIds.length === 1) this.openFeatures(target.partIds[0]);
      },
      onRestore: () => {
        this.motionIsolated = false;
        this.syncExplorerVisuals();
        this.history.restoreAll();
        this.syncChrome();
      },
      onReportIssue: () => this.openReport(),
      onClose: () => {},
    };
  }

  private cardShowing(): boolean {
    return !this.study && !this.cardHeldBack && this.getActiveSelectionTarget() !== null
      && (this.partDetailsForced || selectionDetails());
  }

  private openSelectionDetails(): void {
    this.closeFeatures();
    if (!this.getActiveSelectionTarget()) return;
    this.partDetailsForced = true;
    this.partExpanded = true;
    this.cardHeldBack = false;
    this.sectionOpen = false;
    if (!this.wide.matches) {
      this.partsOpen = false;
      this.motionsOpen = false;
    }
    this.setImmersive(false);
    this.syncChrome();
  }

  private hideSelection(): void {
    const target = this.getActiveSelectionTarget();
    if (target) this.history.hide(target.partIds, `Hide ${target.targetLabel}`);
  }

  private isolateSelection(): void {
    const target = this.getActiveSelectionTarget();
    if (!target) return;
    this.history.isolate(target.partIds, `Isolate ${target.targetLabel}`);
    this.followSelection();
  }

  /** Selecting only highlights a part, unless Focus mode is on. `seen`: it was tapped on the model. */
  private followSelection(seen = false): void {
    if (focusMode()) this.focusSelected(seen);
  }

  private focusSelected(seen = false): void {
    if (!this.sceneManager || !this.hierarchy) return;
    const target = this.getActiveSelectionTarget();
    if (!target) return;
    const meshes: THREE.Mesh[] = [];
    for (const id of target.partIds) {
      const p = this.hierarchy.parts.get(id);
      if (p) meshes.push(...p.meshes);
    }
    this.sceneManager.focusOnMeshes(meshes, true, FOCUS_GLIDE_MS, seen);
  }

  /** Turning it on moves to the part already selected; turning it off stops a move on its way. */
  private changeFocusMode(on: boolean): void {
    setFocusMode(on);
    if (on) this.focusSelected();
    else this.sceneManager?.cancelFocus();
    showToast(on ? 'Focus mode on: the view moves to what you select' : 'Focus mode off');
    this.syncChrome();
  }

  private resetEntireScene(): void {
    this.setImmersive(false);
    this.selectedAnchorPartId = null;
    this.sectionOpen = false;
    this.motionsOpen = false;
    this.activeFeatureId = null;
    this.study = null;
    this.shownFeatures.clear();
    this.activeSystemId = null;
    this.activeTeardownLayer = null;
    this.hideHardware = false;
    this.syncExplorerVisuals();
    this.presetView = 'iso';
    this.visualManager.setSelection([]);
    this.setVizMode('solid');
    if (this.sceneManager) {
      this.setSection('none');
      this.motionIsolated = false;
      this.leaveStep();
      this.sceneManager.stopAnimation();
      this.activeClipName = null;
      this.activeClipPlaying = false;
      this.activeClipTime = 0;
      this.lessonView.forget();
      this.syncExplorerVisuals();
      this.sceneManager.setProjection('perspective');
      this.sceneManager.applyPresetView('iso', true);
    }
    this.history.reset();
    this.syncChrome();
    showToast('View reset');
  }

  /**
   * Only the model: hides the controls, and takes the whole screen where the browser allows it
   * (an iPhone does not). The page, not the viewer, goes full screen so sheets and messages show.
   */
  private toggleFullscreen(): void {
    if (document.fullscreenElement || this.askedFullscreen) {
      if (document.fullscreenElement) void document.exitFullscreen();
      this.setImmersive(false);
    } else {
      this.setImmersive(true);
      this.askedFullscreen = true;
      document.documentElement.requestFullscreen?.().catch(() => {});
    }
  }

  private syncTriad(): void {
    this.host.querySelector('[data-axes]')?.toggleAttribute('hidden', !showTriad());
    this.updateAxes();
  }

  private syncLinesPalette(): void {
    const dark = isDarkTheme();
    const fill = dark ? themeColor('surface-base', 0x0f172a).getHex() : 0xf8fafc;
    this.visualManager.setLinesPalette(
      dark ? { ...DARK_LINES_PALETTE, fill } : { ...LIGHT_LINES_PALETTE, fill }
    );
  }

  private setVizMode(mode: VisualizationMode): void {
    this.vizMode = mode;
    this.syncLinesPalette();
    this.visualManager.setVisualizationMode(mode);
    // Suspend temporal still-refinement jitter in Lines mode so 1px feature edges stay crisp.
    this.sceneManager?.setRefinerSuspended(mode === 'lines');
    this.sceneManager?.requestRender();
    this.syncChrome();
  }

  private setSection(axis: SectionAxis, position?: number, inverted?: boolean): void {
    if (!this.sceneManager) return;
    const current = this.sceneManager.currentSectionState;
    const planes = this.sceneManager.updateSectionPlane({
      axis,
      position: axis === 'none' ? 0 : (position ?? current.position),
      inverted: inverted ?? current.inverted,
    });
    this.visualManager.setClippingPlanes(planes);
  }

  private syncLessonView(): void {
    if (!this.sceneManager) return;
    const clip = this.activeClipName;
    const next = this.lessonView.enter(clip, clip ? this.motionViews.get(clip) : undefined, {
      vizMode: this.vizMode,
      section: { ...this.sceneManager.currentSectionState },
    });
    if (!next) return;
    this.setVizMode(next.vizMode);
    this.setSection(next.section.axis, next.section.position, next.section.inverted);
  }

  private openSection(): void {
    if (!this.sceneManager) return;
    this.sectionOpen = true;
    if (!this.wide.matches) this.motionsOpen = false;
    if (this.sceneManager.currentSectionState.axis === 'none') this.setSection('z', 0);
    this.syncChrome();
  }

  private closeSection(keepCut: boolean): void {
    this.sectionOpen = false;
    if (!keepCut) this.setSection('none');
    this.syncChrome();
  }

  private selectMotion(role: string, play: boolean): void {
    const motion = this.motions.find((m) => m.role === role);
    if (!motion || !this.sceneManager) return;
    this.leaveStep();
    const info = this.sceneManager.selectClip(motion.clip, motion.reversed);
    if (!info) return;
    this.motionIsolated = false;
    this.activeClipName = motion.clip;
    this.activeClipReversed = motion.reversed;
    this.activeClipDuration = info.duration;
    this.activeClipTime = motion.reversed ? info.duration : 0;
    this.activeClipPlaying = play;
    this.syncLessonView();
    this.lastMotionRole = role;
    if (!this.wide.matches) this.motionsOpen = false;
    this.sceneManager.setAnimationPlaying(play);
    this.syncMotionStageEmphasis(true);
    this.syncExplorerVisuals();
    this.syncChrome();
  }

  /** Stops the motion and returns the model to rest. */
  private closeMotion(): void {
    this.motionIsolated = false;
    this.leaveStep();
    this.sceneManager?.stopAnimation();
    this.activeClipName = null;
    this.activeClipPlaying = false;
    this.activeClipTime = 0;
    this.motionsOpen = false;
    this.syncLessonView();
    this.syncExplorerVisuals();
    this.syncChrome();
  }

  private togglePlay(): void {
    if (!this.activeClipName) {
      this.selectMotion(this.motions[0]?.role ?? '', true);
      return;
    }
    this.activeClipPlaying = !this.activeClipPlaying;
    this.sceneManager?.setAnimationPlaying(this.activeClipPlaying);
    this.syncChrome();
  }

  private scrub(progress: number): void {
    if (!this.activeClipName) this.selectMotion(this.motions[0]?.role ?? '', false);
    this.activeClipTime = clipTime(progress, this.activeClipDuration, this.activeClipReversed);
    this.sceneManager?.seekAnimation(this.activeClipTime);
  }

  private syncMotionStageEmphasis(immediate = false): void {
    if (!this.sceneManager) return;
    if (!this.activeClipName) {
      this.sceneManager.setActiveMotionStage(null, immediate);
      return;
    }
    const meta = this.flowMeta.get(this.activeClipName);
    if (!meta?.stages.length) {
      this.sceneManager.setActiveMotionStage(null, immediate);
      return;
    }
    const progress = clipProgress(this.activeClipTime, this.activeClipDuration, this.activeClipReversed);
    const active = this.stepIndex ?? stageAt(meta.stages, progress, takesTurns(this.activeClipName));
    this.sceneManager.setActiveMotionStage(active >= 0 ? active : null, immediate);
  }

  private syncScrubber(): void {
    this.syncMotionStageEmphasis();
    this.syncPlayers();
  }

  /** The motions in the order the list shows them and the arrows follow. */
  private standardMotions(): Motion[] {
    return groupMotions(this.motions, this.flowSystems).flatMap((group) => group.motions);
  }

  private orderChoice(): MotionOrderChoice {
    this.motionChoice ??= motionOrderChoice(this.entry.id);
    return this.motionChoice;
  }

  private saveOrderChoice(choice: MotionOrderChoice): void {
    this.motionChoice = choice;
    setMotionOrderChoice(this.entry.id, choice);
    this.syncChrome();
  }

  private motionOrder(): Motion[] {
    return orderMotions(this.standardMotions(), this.orderChoice()).played;
  }

  /** From a drop or a key: the played rows' new order, with the skipped ones after. */
  private reorderMotions(role: string, to: number): void {
    const { played, skipped } = orderMotions(this.standardMotions(), this.orderChoice());
    const order = moveRole(fullOrder(played, skipped), role, to);
    this.saveOrderChoice({ ...this.orderChoice(), mine: true, order });
  }

  private activeMotion(): Motion | undefined {
    return this.motions.find(
      (m) => m.clip === this.activeClipName && m.reversed === this.activeClipReversed
    );
  }

  /** An upright phone, where the detail player is a sheet in the dock's place. */
  private upright(): boolean {
    return !this.wide.matches && !this.sideways.matches;
  }

  private playerState(mode: PlayerMode, sheet: boolean): PlayerState | null {
    const motion = this.activeMotion();
    if (!motion) return null;
    const order = this.motionOrder();
    // Captions belong to the system flows; a whole-engine clip has none.
    const meta = this.flowMeta.get(motion.clip);
    return {
      mode,
      stepIndex: this.stepIndex,
      sheet,
      speed: this.sceneManager?.playbackSpeed ?? 1,
      isolated: this.motionParts.has(motion.clip) ? this.motionIsolated : undefined,
      key: motion.role,
      name: motion.label,
      position: order.indexOf(motion) + 1,
      total: order.length,
      playing: this.activeClipPlaying,
      progress: clipProgress(this.activeClipTime, this.activeClipDuration, this.activeClipReversed),
      stages: meta?.stages ?? [],
      turns: takesTurns(motion.clip),
      description: meta?.description ?? '',
      colors: meta?.colors ?? [],
    };
  }

  /** Fills whichever players are on the page, and the colour key over the model. */
  private syncPlayers(): void {
    if (!this.root) return;
    const floating = this.root.querySelector<HTMLElement>('[data-player="float"]');
    const sheet = this.root.querySelector<HTMLElement>('[data-player="sheet"]');
    // A phone's list covers the lower screen, so the player steps aside; a sheet replaces it.
    const listing = !this.wide.matches && this.motionsOpen;
    // Another panel on an upright phone leaves the one-row player above it.
    const mode: PlayerMode = this.upright() ? 'row' : this.playerMode;
    const state = this.playerState(mode, false);
    if (floating) {
      floating.hidden = !state || listing || sheet !== null;
      if (state && !floating.hidden) renderPlayerView(floating, state);
    }
    const detail = sheet ? this.playerState('detail', true) : null;
    if (sheet && detail) renderPlayerView(sheet, detail);

    const legend = this.root.querySelector<HTMLElement>('[data-legend]');
    if (legend) {
      const colors = state?.colors ?? [];
      legend.hidden = this.upright() || listing || !colors.length;
      const markup = legend.hidden ? '' : legendMarkup(colors);
      if (legend.dataset.colors !== markup) {
        legend.dataset.colors = markup;
        legend.innerHTML = markup;
      }
    }
  }

  private stepMotion(direction: 1 | -1): void {
    const order = this.motionOrder();
    if (!order.length) return;
    const at = order.indexOf(this.activeMotion()!);
    // A motion the reader has skipped is not in their order: the arrows start from its end.
    const next = at < 0 ? (direction > 0 ? 0 : order.length - 1) : (at + direction + order.length) % order.length;
    this.selectMotion(order[next].role, this.activeClipPlaying);
  }

  private leaveStep(): void {
    if (this.stepIndex === null) return;
    this.stepIndex = null;
    this.sceneManager?.setStageLoop(null);
    this.sceneManager?.cancelFocus();
  }

  private seekStage(stages: readonly Stage[], index: number, step = this.stepIndex !== null): void {
    const stage = stages[index];
    if (!stage || !this.sceneManager) return;
    const [start, end] = stageWindow(stages, index);
    if (step) {
      this.stepIndex = index;
      const seconds = (p: number) => clipTime(p, this.activeClipDuration, this.activeClipReversed);
      this.sceneManager.setStageLoop([seconds(start), seconds(end)]);
      this.sceneManager.cancelFocus();
    }
    this.scrub(start);
    this.syncScrubber();
    // Only explicit navigation frames a stage. Repeats preserve the student's view.
    if (step && stage.focusParts?.length && this.hierarchy) {
      const meshes = resolveMotionParts(this.hierarchy, stage.focusParts)
        .flatMap(id => this.hierarchy!.parts.get(id)?.meshes ?? []);
      if (meshes.length) this.sceneManager.focusOnMeshes(meshes, !reduceMotion(), FOCUS_GLIDE_MS, true, stage.cameraDir);
    }
  }

  private stepStage(direction: 1 | -1): void {
    const state = this.playerState(this.playerMode, false);
    if (!state?.stages.length) return;
    const at = this.stepIndex ?? stageAt(state.stages, state.progress, state.turns);
    this.seekStage(state.stages, Math.max(0, Math.min(state.stages.length - 1, at + direction)));
  }

  /** The dock's Motions button: the list, or straight to a player, as the reader chose. */
  private openMotionsTab(): void {
    const opensTo = motionsOpenTo();
    if (!this.motionsOpen && !this.activeClipName && opensTo !== 'list') {
      this.playerMode = opensTo;
      this.selectMotion(this.lastMotionRole ?? this.motionOrder()[0]?.role ?? '', true);
      return;
    }
    this.toggleMotionList();
  }

  private toggleMotionList(): void {
    this.motionsOpen = !this.motionsOpen;
    // One list at a time: it takes the Parts list's place.
    if (this.motionsOpen) {
      this.partsOpen = false;
      if (!this.wide.matches) this.sectionOpen = false;
    }
    this.syncChrome();
  }

  /** What the phone's Back button should close first; null lets it leave the viewer. */
  private topLayer(): (() => void) | null {
    if (this.wide.matches) return null;
    const qr = this.root.querySelector<HTMLDialogElement>('dialog.v-qr[open]');
    if (qr) return () => qr.close();
    const sheet = document.querySelector<HTMLElement>('.sheet-backdrop [data-close]');
    if (sheet) return () => sheet.click();
    if (this.contextMenu.isOpen) return () => this.contextMenu.dismiss();
    if (this.presenting) return () => this.togglePresent();
    if (this.immersive) return () => this.setImmersive(false);
    if (this.study) return () => (this.activeFeatureId ? this.setActiveFeature(null) : this.closeFeatures());
    if (this.sectionOpen) return () => this.closeSection(true);
    if (this.motionsOpen) return () => this.toggleMotionList();
    if (this.partsOpen && this.systemFocused() && !this.systemBrowsing) return () => this.clearSystemFocus();
    if (this.partsOpen) {
      return () => {
        this.partsOpen = false;
        if (this.returnedToList) this.selectPartById(null);
        else this.syncChrome();
      };
    }
    if (this.selectedAnchorPartId) return () => (this.partFromList ? this.backToList() : this.selectPartById(null));
    if (this.activeClipName && this.playerMode === 'detail') {
      return () => { this.playerMode = 'row'; this.syncChrome(); };
    }
    if (this.activeClipName) return () => this.closeMotion();
    return null;
  }

  /** A swipe may end in a click on what it started on; that one click is not a press. */
  private swallowClick(): void {
    this.swiped = true;
    window.setTimeout(() => { this.swiped = false; }, 0);
  }

  /** A sideways swipe on the player changes motion; up and down change its size. */
  private endSwipe(x: number, y: number): void {
    const start = this.swipeStart;
    this.swipeStart = null;
    if (!start) return;
    const dx = x - start.x;
    const dy = y - start.y;
    if (Math.abs(dx) > 48 && Math.abs(dx) > Math.abs(dy)) {
      this.swallowClick();
      this.stepMotion(dx < 0 ? 1 : -1);
    } else if (Math.abs(dy) > 32 && Math.abs(dy) > Math.abs(dx)) {
      this.swallowClick();
      this.playerMode = dy < 0 ? 'detail' : 'row';
      this.syncChrome();
    }
  }

  private updatePing(action: 'ping' | 'present'): void {
    this.pinging = nextPingState(this.presenting, this.pinging, action);
    this.root.querySelector('[data-act="ping"]')!.setAttribute('aria-pressed', String(this.pinging));
    if (!this.pinging) this.sceneManager?.clearPings();
  }

  /**
   * Present takes the whole screen where the browser allows it (an iPhone does not, so it still
   * fills the page there). This runs inside the click or key press that started Present, which
   * the browser requires. The page, not the viewer, goes full screen so sheets and the QR card show.
   */
  private syncPresentFullscreen(): void {
    const action = presentFullscreenAction(
      this.presenting,
      Boolean(document.fullscreenElement),
      this.presentTookFullscreen
    );
    if (action === 'enter') {
      const request = document.documentElement.requestFullscreen?.();
      this.presentTookFullscreen = request !== undefined;
      request?.then(
        () => {
          // Present was already closed by the time the browser agreed: give the screen back.
          if (!this.presenting && document.fullscreenElement) void document.exitFullscreen();
        },
        () => { this.presentTookFullscreen = false; }
      );
    } else if (action === 'exit') {
      void document.exitFullscreen();
    }
    if (!this.presenting) this.presentTookFullscreen = false;
  }

  private togglePresent(): void {
    this.updatePing('present');
    const entry = this.root.querySelector<HTMLButtonElement>('.v-top [data-act="present"]')!;
    if (entry.disabled) return;
    this.contextMenu.dismiss();
    this.cancelPendingTap();
    this.presenting = !this.presenting;
    this.syncPresentFullscreen();
    this.syncChrome();
    if (this.presenting) this.root.querySelector<HTMLElement>('[data-present-dock]')!.focus();
    else if (!this.immersive) entry.focus();
    this.sceneManager?.requestRender();
  }

  private act(action: string, id = ''): void {
    switch (action) {
      case 'present':
        this.togglePresent();
        break;
      case 'ping':
        this.updatePing('ping');
        break;
      case 'qr':
        if (this.presenting) showQr(this.root, this.currentShareUrl());
        break;
      case 'present-reset':
        this.presetView = 'iso';
        this.sceneManager?.applyPresetView('iso', !reduceMotion());
        break;
      case 'help':
        showGestureGuide();
        break;
      case 'settings':
        openSettingsSheet();
        break;
      case 'share':
        this.openShare();
        break;
      case 'play':
        this.togglePlay();
        break;
      case 'motion':
        this.playerMode = motionsOpenTo() === 'row' ? 'row' : 'detail';
        this.selectMotion(id, true);
        break;
      case 'motion-speed':
        this.sceneManager?.cyclePlaybackSpeed();
        this.syncPlayers();
        break;
      case 'motion-isolate': {
        const ids = this.activeClipName && this.motionParts.get(this.activeClipName);
        if (!ids || !this.hierarchy) break;
        this.motionIsolated = !this.motionIsolated;
        this.syncExplorerVisuals();
        this.syncChrome();
        if (this.motionIsolated) {
          const meshes = ids.filter(id => this.visualManager.isPartVisible(id))
            .flatMap(id => this.hierarchy!.parts.get(id)?.meshes ?? []);
          this.sceneManager?.focusOnMeshes(meshes, !reduceMotion());
        }
        break;
      }
      case 'motion-prev':
        this.stepMotion(-1);
        break;
      case 'motion-next':
        this.stepMotion(1);
        break;
      case 'motion-step-toggle': {
        const state = this.playerState(this.playerMode, false);
        if (!state || !hasStageWindows(state.stages)) break;
        if (id === 'continuous') {
          this.leaveStep();
          this.syncScrubber();
        } else if (this.stepIndex === null) {
          this.seekStage(state.stages, stageAt(state.stages, state.progress, state.turns), true);
        }
        break;
      }
      case 'stage-seek': {
        const stages = this.playerState(this.playerMode, false)?.stages;
        const index = Number(id);
        if (stages) this.seekStage(stages, index);
        break;
      }
      case 'stage-prev':
        this.stepStage(-1);
        break;
      case 'stage-next':
        this.stepStage(1);
        break;
      case 'player-row':
      case 'player-detail':
        this.playerMode = action === 'player-row' ? 'row' : 'detail';
        this.syncChrome();
        break;
      case 'motions-tab':
        this.closeFeatures();
        this.openMotionsTab();
        break;
      case 'order-mode':
        this.saveOrderChoice(id === 'mine'
          ? startOwnOrder(this.standardMotions(), this.orderChoice())
          : { ...this.orderChoice(), mine: false });
        break;
      case 'order-skip':
        this.saveOrderChoice(toggleSkipped(startOwnOrder(this.standardMotions(), this.orderChoice()), id));
        break;
      case 'order-reset':
        this.saveOrderChoice({ ...STANDARD_ORDER, mine: true, order: this.standardMotions().map((m) => m.role) });
        break;
      case 'opens-to':
        setMotionsOpenTo(id as MotionsOpenTo);
        this.syncChrome();
        break;
      case 'motions':
        this.toggleMotionList();
        break;
      case 'motion-stop':
        this.closeMotion();
        break;
      case 'viz':
        this.setVizMode(id as VisualizationMode);
        break;
      case 'parts':
        // From the features view the button always opens the list.
        if (this.study) {
          this.closeFeatures();
          this.partsOpen = false;
        }
        this.partsOpen = !this.partsOpen;
        this.returnedToList = false;
        this.motionsOpen = false;
        if (!this.wide.matches) this.sectionOpen = false;
        this.syncChrome();
        break;
      case 'views':
        if (!this.wide.matches) {
          this.openView();
          break;
        }
        this.closeFeatures();
        this.sectionOpen = false;
        this.viewsOpen = !this.viewsOpen;
        this.syncChrome();
        break;
      case 'report':
        this.openReport();
        break;
      case 'section':
        this.closeFeatures();
        if (this.sectionOpen) this.closeSection(true);
        else this.openSection();
        break;
      case 'section-off':
        this.closeSection(false);
        break;
      case 'section-done':
        this.closeSection(true);
        break;
      case 'section-axis':
        this.setSection(id as SectionAxis);
        this.syncChrome();
        break;
      case 'section-flip':
        this.setSection(
          this.sceneManager?.currentSectionState.axis ?? 'none',
          undefined,
          !this.sceneManager?.currentSectionState.inverted
        );
        break;
      case 'reset':
        this.resetEntireScene();
        break;
      case 'explorer-tier':
        if (this.collapsedTiers.has(id!)) this.collapsedTiers.delete(id!);
        else this.collapsedTiers.add(id!);
        this.syncChrome();
        break;
      case 'explorer-system':
        this.pickExplorerSystem(id!);
        break;
      case 'teardown-back':
      case 'teardown-next': {
        const step = teardownStep(this.teardownLayers(), this.activeTeardownLayer);
        this.setTeardownRemoved(step.removed + (action === 'teardown-next' ? 1 : -1));
        break;
      }
      case 'system-clear':
        this.clearSystemFocus();
        break;
      case 'system-parts':
        this.systemBrowsing = true;
        this.syncChrome();
        break;
      case 'system-isolate':
        this.isolateSystem();
        break;
      case 'system-vis':
        this.toggleSystemVisibility(id);
        break;
      case 'explorer-part':
        this.inspectExplorerPart(id!);
        break;
      case 'hardware':
        this.setHardwareHidden(!this.hideHardware);
        break;
      case 'level':
        this.changePick(id as PartsPick);
        break;
      case 'visible-only':
        this.visibleOnly = !this.visibleOnly;
        this.syncChrome();
        break;
      case 'pick':
        this.pickGroup(id);
        break;
      case 'vis':
        this.toggleGroup(id);
        break;
      case 'group-vis':
        this.toggleSubassembly(id);
        break;
      case 'group-toggle':
        if (this.collapsedGroups.has(id)) this.collapsedGroups.delete(id);
        else this.collapsedGroups.add(id);
        this.syncChrome();
        break;
      case 'select-all':
        this.toggleAllListed();
        break;
      case 'part-back':
        this.backToList();
        break;
      case 'part-details':
        this.partExpanded = !this.partExpanded;
        this.syncChrome();
        break;
      case 'close-part':
        this.selectPartById(null);
        break;
      case 'feature-pick':
        this.setActiveFeature(this.activeFeatureId === id ? null : id);
        break;
      case 'feature-vis':
        this.toggleFeature(id);
        break;
      case 'features-all':
      case 'features-default':
      case 'features-none':
        this.setFeaturesView(action.replace('features-', '') as FeaturesView);
        break;
      case 'features': {
        const target = this.getActiveSelectionTarget();
        if (target?.partIds.length === 1) this.openFeatures(target.partIds[0]);
        break;
      }
      case 'features-of':
        this.openFeatures(id, true);
        break;
      case 'features-back':
        this.closeFeatures();
        break;
      case 'features-close':
        this.closeFeatures(true);
        break;
      case 'feature-label':
        this.openFeature(id);
        break;
      case 'hide':
        this.hideSelection();
        break;
      case 'isolate':
        this.isolateSelection();
        break;
      case 'focus':
        this.changeFocusMode(!focusMode());
        break;
      case 'undo':
        this.history.undo();
        break;
      case 'redo':
        this.history.redo();
        break;
      case 'show-all':
        this.motionIsolated = false;
        this.clearExplorerFocus();
        this.history.restoreAll();
        break;
    }
  }

  private bindChrome(): void {
    // Listeners sit on the viewer root, which goes away with the viewer.
    this.root.addEventListener('click', (event) => {
      // The click that ends a swipe on the player is not a press of what it started on.
      if (this.swiped) {
        this.swiped = false;
        event.preventDefault();
        return;
      }
      const target = event.target as HTMLElement;
      const setting = target.closest<HTMLButtonElement>('[data-views] [data-row]');
      if (setting && !setting.disabled) {
        runViewAction(setting, this.viewOptions());
        this.syncChrome();
        return;
      }
      const link = target.closest<HTMLAnchorElement>('a[href^="#/"]');
      if (link && this.backLayers?.release()) {
        event.preventDefault();
        window.location.replace(link.href);
        return;
      }
      const button = target.closest<HTMLButtonElement>('[data-act]');
      if (button && !button.disabled) this.act(button.dataset.act!, button.dataset.stageIndex ?? button.dataset.id);
    });
    this.root.addEventListener('pointerdown', (event) => {
      const target = event.target as HTMLElement;
      // The flat handle at the top of a phone's list: drag it to change the list's height.
      const bottom = this.root.querySelector<HTMLElement>('[data-bottom]');
      const sheet = target.closest<HTMLElement>('.v-bottom > .v-panel');
      const kind = bottom?.dataset.panel ?? '';
      if (sheet && this.upright() && ['parts', 'motions', 'features'].includes(kind) && target.closest('.v-grab')) {
        const resize = new ResizeDrag(sheet, kind === 'parts' ? phoneLimits(140, PARTS_SHEET_MIN) : phoneLimits());
        resize.begin(event);
        this.sheetDrag = { resize, kind };
        capturePointer(sheet, event.pointerId);
        event.preventDefault();
        return;
      }
      const grip = target.closest<HTMLElement>('[data-grip]');
      if (grip) {
        const row = grip.closest<HTMLElement>('.v-order-row')!;
        this.drag = { row, list: row.parentElement!, grip, id: event.pointerId };
        capturePointer(grip, event.pointerId);
        row.classList.add('is-dragging');
        event.preventDefault();
        return;
      }
      this.swipeStart = event.pointerType !== 'mouse' && target.closest('[data-player]') && !target.closest('input, .v-segments')
        ? { x: event.clientX, y: event.clientY }
        : null;
    });
    this.root.addEventListener('pointermove', (event) => {
      if (this.sheetDrag) {
        this.sheetDrag.resize.move(event);
        return;
      }
      const drag = this.drag;
      if (!drag || event.pointerId !== drag.id) return;
      // The row follows the pointer through its list: before the first row whose middle is below it.
      const rows = [...drag.list.children].filter((r) => r !== drag.row) as HTMLElement[];
      const before = rows.find((r) => {
        const box = r.getBoundingClientRect();
        return event.clientY < box.top + box.height / 2;
      });
      if (before) drag.list.insertBefore(drag.row, before);
      else drag.list.appendChild(drag.row);
    });
    const dropRow = () => {
      const drag = this.drag;
      if (!drag) return;
      this.drag = null;
      drag.row.classList.remove('is-dragging');
      const role = drag.row.dataset.role!;
      const list = [...drag.list.children].map((r) => (r as HTMLElement).dataset.role!);
      // Rows dropped among the played ones are played; the skipped list keeps its own order.
      if (drag.list.dataset.orderList === 'played') this.reorderMotions(role, list.indexOf(role));
      else this.syncChrome();
    };
    const dropSheet = (event: PointerEvent) => {
      const drag = this.sheetDrag;
      if (!drag) return;
      this.sheetDrag = null;
      const height = drag.resize.finish(event);
      if (height === null) this.sheetHeights.delete(drag.kind);
      else this.sheetHeights.set(drag.kind, height);
    };
    this.root.addEventListener('pointerup', (event) => {
      if (this.sheetDrag) return dropSheet(event);
      if (this.drag) return dropRow();
      this.endSwipe(event.clientX, event.clientY);
    });
    this.root.addEventListener('pointercancel', (event) => { this.swipeStart = null; dropSheet(event); dropRow(); });
    this.root.addEventListener('keydown', (event) => {
      const grip = (event.target as HTMLElement).closest<HTMLElement>('[data-grip]');
      if (!grip || (event.key !== 'ArrowUp' && event.key !== 'ArrowDown')) return;
      event.preventDefault();
      const row = grip.closest<HTMLElement>('.v-order-row')!;
      if (row.parentElement?.dataset.orderList !== 'played') return;
      const at = [...row.parentElement.children].indexOf(row);
      this.reorderMotions(row.dataset.role!, at + (event.key === 'ArrowDown' ? 1 : -1));
    });
    this.root.addEventListener('input', (event) => {
      const input = event.target as HTMLInputElement;
      if (input.matches('[data-scrub]')) {
        this.scrub(Number(input.value) / 1000);
      } else if (input.matches('[data-section-pos]')) {
        this.setSection(this.sceneManager?.currentSectionState.axis ?? 'none', Number(input.value));
      } else if (input.matches('[data-teardown-slider]')) {
        this.setTeardownRemoved(Number(input.value));
      } else if (input.matches('[data-search]')) {
        this.partSearch = input.value;
        this.syncChrome();
      }
    });
  }

  private bindKeyboardShortcuts(): void {
    this.keyHandler = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement | null)?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;
      if (document.querySelector('.sheet-backdrop, .modal-backdrop, dialog.v-qr[open]')) return;

      if ((e.target as HTMLElement | null)?.isContentEditable || e.isComposing) return;
      const shortcut = presentShortcut(e, this.presenting, Boolean(this.activeClipName));
      if (shortcut) {
        e.preventDefault();
        if (shortcut !== 'ignore') this.act(shortcut);
        return;
      }
      if (this.presenting) return;
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') {
        e.preventDefault();
        if (e.shiftKey) this.history.redo();
        else this.history.undo();
        return;
      }
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'y') {
        e.preventDefault();
        this.history.redo();
        return;
      }
      if (e.key === 'Escape') {
        this.contextMenu.dismiss();
        if (this.immersive) {
          this.setImmersive(false);
        } else if (this.motionsOpen) {
          this.motionsOpen = false;
          this.syncChrome();
        } else if (this.study) {
          if (this.activeFeatureId) this.setActiveFeature(null);
          else this.closeFeatures();
        } else if (this.viewsOpen) {
          this.viewsOpen = false;
          this.syncChrome();
        } else if (this.selectedAnchorPartId) this.selectPartById(null);
        return;
      }
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key.toLowerCase() === 'f') {
        e.preventDefault();
        if (!e.repeat) this.toggleFullscreen();
      } else if (e.key.toLowerCase() === 'c') {
        if (!e.repeat) this.changeFocusMode(!focusMode());
      } else if (e.key.toLowerCase() === 'h') {
        this.hideSelection();
      } else if (e.key.toLowerCase() === 'i') {
        this.isolateSelection();
      }
    };
    window.addEventListener('keydown', this.keyHandler);
  }

  private syncChrome(): void {
    if (!this.root) return;
    const wide = this.wide.matches;
    const right = this.root.querySelector<HTMLElement>('[data-right]')!;
    const bottom = this.root.querySelector<HTMLElement>('[data-bottom]')!;
    // The features view takes the place of every other panel.
    const studying = this.study !== null;
    const showDetails = this.cardShowing();

    const card = this.root.querySelector<HTMLElement>('[data-card]')!;
    if (wide) {
      // One card at each side: lists on the left; what is being looked at or set on the right.
      this.showPanel(card, studying ? null : this.motionsOpen ? 'motions' : this.partsOpen ? 'parts' : null);
      this.showPanel(right, studying ? 'features' : this.sectionOpen ? 'section'
        : this.viewsOpen ? 'views' : showDetails ? 'part'
          : this.partsOpen && this.systemFocused() ? 'system' : null);
      this.renderDock(bottom);
    } else {
      this.showPanel(card, null);
      const panel: Panel | null = studying
        ? 'features'
        : this.sectionOpen
        ? 'section'
        : this.motionsOpen
          ? 'motions'
          : this.partsOpen
          ? (this.systemFocused() && !this.systemBrowsing ? 'system' : 'parts')
          : showDetails
            ? 'part'
            : this.upright() && this.playerMode === 'detail' && this.activeMotion()
              ? 'player'
              : null;
      // On its side a phone keeps the rail, and a part's card floats at the bottom left.
      const floating = this.sideways.matches && panel === 'part';
      this.showPanel(right, floating ? 'part' : null);
      this.renderBottom(bottom, floating ? null : panel);
    }
    if (wide) this.floatPanel(this.root.querySelector<HTMLElement>('[data-bottom]')!, 0);
    this.renderNotice();
    this.syncControls();
    syncPresentDock(this.root, this.presenting, Boolean(this.activeClipName), this.activeClipPlaying);
    this.syncLevelLabels();
    this.syncFeatures();
    this.backLayers?.sync();
  }

  /** The part whose features are on show: the one selected, or else the only one isolated. */
  private featureSubject(): { partId: string; sheet: FeatureSheet } | null {
    const partId = this.study?.partId;
    if (!partId) return null;
    const sheet = featureSheetFor(this.entry.id, partId);
    return sheet ? { partId, sheet } : null;
  }

  private shownFor(sheet: FeatureSheet): Set<string> {
    let shown = this.shownFeatures.get(sheet.id);
    if (!shown) {
      shown = new Set(sheet.features.filter((f) => f.defaultVisible).map((f) => f.id));
      this.shownFeatures.set(sheet.id, shown);
    }
    return shown;
  }

  private syncFeatures(): void {
    if (!this.featureOverlay) return;
    const subject = this.featureSubject();
    this.syncHighlight(subject !== null && this.history.isolatedIds?.size === 1);
    const mesh =
      subject && this.visualManager.isPartVisible(subject.partId)
        ? this.hierarchy?.parts.get(subject.partId)?.meshes[0]
        : undefined;
    if (mesh && !mesh.geometry.boundingBox) mesh.geometry.computeBoundingBox();
    const front = mesh?.geometry.boundingBox?.max.x ?? 0;
    const changed = this.featureOverlay.setState(
      subject && mesh
        ? {
            mesh,
            activeId: this.activeFeatureId,
            features: subject.sheet.features
              .filter((f) => this.shownFor(subject.sheet).has(f.id))
              .map((f) => ({ id: f.id, label: featureLabel(f), colour: f.colour, places: placesInMesh(f, front) })),
          }
        : null
    );
    // Labels are placed after a frame, when the view has taken its new size.
    if (changed) this.sceneManager?.requestRender();
  }

  /** A part on its own needs no highlight, and its surfaces show better without the tint. */
  private syncHighlight(off: boolean): void {
    if (off === this.highlightOff) return;
    this.highlightOff = off;
    this.visualManager.setSelection(off ? [] : (this.getActiveSelectionTarget()?.partIds ?? []));
    this.sceneManager?.requestRender();
  }

  /** The room labels have: clear of the floating controls, the details card and the triad. */
  private labelArea(): LabelArea {
    const stage = this.root.querySelector<HTMLElement>('.v-stage')!;
    const rise = parseFloat(stage.style.getPropertyValue('--rise')) || 0;
    const float = stage.querySelector<HTMLElement>('.v-float')?.offsetHeight ?? 0;
    const side = stage.querySelector<HTMLElement>('.v-side-right');
    // Zero width covers both a closed card and one taken out of the layout with the controls.
    const covered = side?.offsetWidth ? stage.clientWidth - side.offsetLeft : 0;
    return {
      left: 8,
      right: stage.clientWidth - covered - 8,
      top: 8,
      bottom: stage.clientHeight - rise - (this.wide.matches ? 72 : 0) - (float ? float + 16 : 8),
      rightTop: showTriad() ? 64 : 8,
    };
  }

  private setActiveFeature(id: string | null): void {
    this.activeFeatureId = id;
    const subject = this.featureSubject();
    // Studying a feature that is switched off would mark nothing.
    if (id && subject) this.shownFor(subject.sheet).add(id);
    this.syncChrome();
  }

  /** Every label, the ones the sheet starts with, or none: for adding features one at a time. */
  private setFeaturesView(view: FeaturesView): void {
    const subject = this.featureSubject();
    if (!subject) return;
    this.shownFeatures.set(subject.sheet.id, featureIdsFor(subject.sheet.features, view));
    if (this.activeFeatureId && !this.shownFor(subject.sheet).has(this.activeFeatureId)) this.activeFeatureId = null;
    this.syncChrome();
  }

  private toggleFeature(id: string): void {
    const subject = this.featureSubject();
    if (!subject) return;
    const shown = this.shownFor(subject.sheet);
    if (shown.delete(id)) {
      if (this.activeFeatureId === id) this.activeFeatureId = null;
    } else {
      shown.add(id);
    }
    this.syncChrome();
  }

  /** Opens a feature in the list, from its label on the model. */
  private openFeature(id: string): void {
    this.setImmersive(false);
    this.setActiveFeature(id);
    // Bring the row to the top of the list, so its text shows. `scrollIntoView` would move the page too.
    const row = this.root.querySelector('.v-feature.is-selected');
    const scroller = row?.closest('.v-panel-scroll');
    if (row && scroller) {
      scroller.scrollTop += row.getBoundingClientRect().top - scroller.getBoundingClientRect().top;
    }
  }

  /** Puts a part on its own and lists its features, remembering the view to come back to. */
  private openFeatures(partId: string, fromList = false): void {
    const part = this.hierarchy?.parts.get(partId);
    if (!part || this.study || !featureSheetFor(this.entry.id, partId)) return;
    const motion = this.activeMotion();
    const isolated = this.history.isolatedIds ? [...this.history.isolatedIds] : null;
    const camera = this.sceneManager?.getCameraState();
    this.study = {
      partId,
      isolated,
      undoDepth: this.history.undoCount,
      camera: camera ? { pos: camera.pos, target: camera.target } : null,
      motion: motion
        ? {
            role: motion.role,
            playing: this.activeClipPlaying,
            progress: clipProgress(this.activeClipTime, this.activeClipDuration, this.activeClipReversed),
          }
        : null,
      partsOpen: this.partsOpen,
      fromList,
      selected: this.selectedAnchorPartId,
      scroll: this.partsScroll(),
      cardFromList: this.partFromList,
    };
    // Labels sit on the part at rest, so a motion stands aside until the features are closed.
    if (motion) this.closeMotion();
    this.motionsOpen = false;
    this.viewsOpen = false;
    this.setImmersive(false);
    if (!(isolated?.length === 1 && isolated[0] === partId)) this.history.isolate([partId], `Isolate ${part.label}`);
    this.selectPartById(partId, false);
    this.syncChrome();
    // Close in, unlike a tap's gentle move: the part is all there is to look at.
    this.sceneManager?.focusOnMeshes(part.meshes, true);
  }

  /** Closes the features view and puts back what was there: visibility, motion and camera. */
  private closeFeatures(deselect = false): void {
    const study = this.study;
    if (!study) return;
    this.study = null;
    this.activeFeatureId = null;
    this.partsOpen = study.partsOpen;
    const now = this.history.isolatedIds;
    const wasAlone = study.isolated?.length === 1 && study.isolated[0] === study.partId;
    // Leave visibility be where the part was already on its own, or has since been let out.
    if (!wasAlone && now?.size === 1 && now.has(study.partId)) {
      if (this.history.undoCount === study.undoDepth + 1) this.history.undo();
      else if (study.isolated) this.history.isolate(study.isolated);
      else this.history.clearIsolation();
    }
    if (study.motion) {
      this.selectMotion(study.motion.role, study.motion.playing);
      this.scrub(study.motion.progress);
    }
    if (study.camera) {
      this.sceneManager?.setCameraPose(
        new THREE.Vector3(...study.camera.pos),
        new THREE.Vector3(...study.camera.target),
        true
      );
    }
    if (deselect) {
      this.selectPartById(null);
    } else if (study.fromList) {
      this.selectPartById(study.selected);
      const list = this.root.querySelector('.v-panel-parts .v-panel-scroll');
      if (list) list.scrollTop = study.scroll;
    } else {
      this.partDetailsForced = true;
      this.partFromList = study.cardFromList;
      this.syncChrome();
    }
  }

  private partsScroll(): number {
    return this.root.querySelector('.v-panel-parts .v-panel-scroll')?.scrollTop ?? 0;
  }

  /** From a part picked in the list, back to the same results at the same place. */
  private backToList(): void {
    this.partFromList = false;
    this.returnedToList = true;
    this.partsOpen = true;
    this.syncChrome();
    const list = this.root.querySelector('.v-panel-parts .v-panel-scroll');
    if (list) list.scrollTop = this.listScroll;
  }

  /** The shortcut on a list row, for a part that has features recorded. */
  private featuresShortcut(partId: string, label: string): string {
    const sheet = featureSheetFor(this.entry.id, partId);
    return sheet
      ? `<button class="icon-link v-features-of" data-act="features-of" data-id="${escapeHtml(partId)}" aria-label="Show the ${sheet.features.length} features of ${escapeHtml(label)}">${icons.callout(20)}</button>`
      : '';
  }

  /**
   * The Parts button names the level that taps select: Parts, Assemblies or Systems. The dock is
   * drawn once and kept (see `renderDock`), so its label is rewritten here rather than rebuilt.
   */
  private syncLevelLabels(): void {
    const { toolbarLabel } = selectionLevelLabels(this.tapLevel());
    this.root.querySelectorAll('[data-level-label]').forEach((label) => {
      if (label.textContent !== toolbarLabel) label.textContent = toolbarLabel;
    });
  }

  /**
   * The dock, or the panel that takes its place. A part's details float up over the model, so
   * selecting never resizes the view. The parts list and section cut are opened on purpose and get
   * room of their own.
   */
  private renderBottom(bottom: HTMLElement, panel: Panel | null): void {
    const over = panel === 'part' && !this.sideways.matches;
    this.floatPanel(bottom, 0);
    let dockHeight = 0;
    if (!panel || over) {
      this.renderDock(bottom);
      dockHeight = bottom.offsetHeight;
    }
    if (!panel) return;
    this.renderPanel(bottom, panel);
    if (panel === 'parts' || panel === 'motions' || panel === 'features') this.ensureGrab(bottom);
    const saved = this.sheetHeights.get(panel);
    const sheet = bottom.querySelector<HTMLElement>('.v-panel');
    if (saved && sheet && this.upright()) {
      sheet.style.height = `${saved}px`;
      sheet.style.maxHeight = 'none';
    }
    if (over) this.floatPanel(bottom, dockHeight);
  }

  /** The strip at the top of a phone's list that a finger takes hold of to change the list's height. */
  private ensureGrab(bottom: HTMLElement): void {
    const sheet = bottom.querySelector<HTMLElement>(':scope > .v-panel');
    if (!sheet || sheet.querySelector(':scope > .v-grab')) return;
    const grab = document.createElement('div');
    grab.className = 'v-grab';
    grab.setAttribute('aria-hidden', 'true');
    sheet.prepend(grab);
  }

  /** Holds the bottom bar at `height` with its panel rising above it; 0 lets it size itself. */
  private floatPanel(bottom: HTMLElement, height: number): void {
    const stage = this.root.querySelector<HTMLElement>('.v-stage')!;
    bottom.classList.toggle('is-over', height > 0);
    bottom.style.height = height > 0 ? `${height}px` : '';
    const panel = bottom.firstElementChild as HTMLElement | null;
    const rise = height > 0 && panel ? Math.max(0, panel.offsetHeight - height) : 0;
    stage.style.setProperty('--rise', `${rise}px`);
  }

  private showPanel(side: HTMLElement, panel: Panel | null): void {
    side.hidden = panel === null;
    if (panel) {
      this.renderPanel(side, panel);
    } else {
      side.innerHTML = '';
      delete side.dataset.panel;
    }
  }

  private renderPanel(container: HTMLElement, panel: Panel): void {
    if (panel === 'parts') this.renderPartsPanel(container);
    else if (panel === 'motions') this.renderMotions(container);
    else if (panel === 'player') this.renderPlayerSheet(container);
    else if (panel === 'features') this.renderFeaturesPanel(container);
    else if (panel === 'views') this.renderViewsPanel(container);
    else if (panel === 'system') this.renderSystemPanel(container);
    else if (panel === 'part') this.renderPartPanel(container);
    else this.renderSectionPanel(container);
  }

  private renderMotions(container: HTMLElement): void {
    const stages = new Map([...this.flowMeta].map(([clip, meta]) => [clip, meta.stages.length]));
    renderMotionList(container, groupMotions(this.motions, this.flowSystems), stages);
    // The groups are drawn once; the reader's own order is an editor drawn again as it changes.
    const body = container.querySelector<HTMLElement>('[data-motion-body]')!;
    const choice = this.orderChoice();
    const { played, skipped } = orderMotions(this.standardMotions(), choice);
    const markup = choice.mine
      ? orderEditorMarkup(played, skipped)
      : motionListMarkup(groupMotions(this.motions, this.flowSystems), stages);
    if (this.drag || body.dataset.drawn === markup) return;
    body.dataset.drawn = markup;
    const focused = document.activeElement instanceof HTMLElement && body.contains(document.activeElement)
      ? document.activeElement : null;
    const again = focused?.dataset.grip ? `[data-role="${focused.closest('li')?.dataset.role}"] [data-grip]`
      : focused?.dataset.act === 'order-skip' ? `[data-act="order-skip"][data-id="${focused.dataset.id}"]` : null;
    body.innerHTML = markup;
    if (again) body.querySelector<HTMLElement>(again)?.focus();
  }

  private renderPlayerSheet(container: HTMLElement): void {
    if (container.dataset.panel === 'player') return;
    container.dataset.panel = 'player';
    container.innerHTML = '<div class="v-panel v-panel-player"><div class="v-player" data-player="sheet"></div></div>';
  }

  private renderViewsPanel(container: HTMLElement): void {
    if (container.dataset.panel !== 'views') {
      container.dataset.panel = 'views';
      container.innerHTML = `
        <div class="v-panel v-panel-views">
          <div class="v-panel-head">
            <h2>View</h2>
            <button class="icon-link" data-act="views" aria-label="Close">${icons.close(20)}</button>
          </div>
          <div class="v-panel-scroll" data-views></div>
        </div>`;
    }
    const body = container.querySelector<HTMLElement>('[data-views]')!;
    const markup = viewMarkup(this.viewOptions(), true);
    if (body.dataset.drawn === markup) return;
    body.dataset.drawn = markup;
    // Redrawing must not drop the keyboard's place.
    const focused = document.activeElement instanceof HTMLElement && body.contains(document.activeElement)
      ? document.activeElement.dataset
      : null;
    const again = focused?.row ? `[data-row="${focused.row}"]${focused.id ? `[data-id="${focused.id}"]` : ''}` : null;
    body.innerHTML = markup;
    if (again) body.querySelector<HTMLElement>(again)?.focus();
  }

  private renderDock(container: HTMLElement): void {
    if (container.dataset.panel === 'dock') return;
    container.dataset.panel = 'dock';
    const partsLabel = selectionLevelLabels(this.tapLevel()).toolbarLabel;
    container.innerHTML = `
      <div class="v-dock">
        <div class="v-tools">
          <button data-act="parts">${icons.layers(22)}<span data-level-label>${partsLabel}</span></button>
          ${this.motions.length ? `<button data-act="motions-tab">${icons.play(22)}<span>Motions</span></button>` : ''}
          <button data-act="views">${icons.cube(22)}<span>Views</span></button>
          <button data-act="report">${icons.flag(22)}<span>Report</span></button>
        </div>
      </div>
    `;
  }

  /** Pressed states and the play button, wherever those controls currently are. */
  private syncControls(): void {
    const press = (selector: string, on: boolean) =>
      this.root.querySelectorAll(selector).forEach((b) => b.setAttribute('aria-pressed', String(on)));
    const active = this.activeMotion();
    for (const motion of this.motions) press(`[data-act="motion"][data-id="${motion.role}"]`, motion === active);
    for (const mode of ['standard', 'mine']) {
      press(`[data-act="order-mode"][data-id="${mode}"]`, this.orderChoice().mine === (mode === 'mine'));
    }
    for (const choice of ['list', 'detail', 'row']) {
      press(`[data-act="opens-to"][data-id="${choice}"]`, motionsOpenTo() === choice);
    }
    press('[data-act="motions-tab"]', this.motionsOpen || this.activeClipName !== null);
    press('.v-tools [data-act="parts"]', this.wide.matches && this.partsOpen);
    press('.v-tools [data-act="views"]', this.wide.matches && this.viewsOpen);
    press('.v-part-actions [data-act="focus"]', focusMode());
    this.syncScrubber();
  }

  /** The assemblies, named and sorted, each with the parts it holds. */
  private subassemblyGroups(): PartGroup[] {
    const hierarchy = this.hierarchy;
    if (!hierarchy) return [];
    return Array.from(hierarchy.subassemblies, ([key, group]) => {
      const part = hierarchy.parts.get(group.partIds[0]);
      const system = part?.systemLabel ?? '';
      // Parts without their own assembly are all called "General"; name those by their system.
      return group.label === 'General'
        ? {
            key,
            label: system,
            note: part && this.hasNamedAssemblies(part.systemId) ? 'Other parts' : '',
            ids: group.partIds,
          }
        : { key, label: group.label, note: system, ids: group.partIds };
    }).sort((a, b) => a.label.localeCompare(b.label));
  }

  private partGroups(): PartGroup[] {
    const hierarchy = this.hierarchy;
    if (!hierarchy) return [];
    if (this.listLevel === 'system') {
      return hierarchy.orderedSystemIds.map((id) => {
        const system = hierarchy.systems.get(id)!;
        return { key: id, label: system.label, note: '', ids: system.partIds };
      });
    }
    if (this.listLevel === 'subassembly') return this.subassemblyGroups();
    return Array.from(hierarchy.parts.values(), (part) => ({
      key: part.id,
      label: part.label,
      note: part.subassemblyLabel === 'General' ? part.systemLabel : part.subassemblyLabel,
      ids: [part.id],
    }));
  }

  /**
   * The Part list under its assemblies: what the search matches (a whole assembly when its name
   * does) and what the hardware switch leaves.
   */
  private groupedPartRows(): PartGroup[] {
    const hierarchy = this.hierarchy;
    if (!hierarchy) return [];
    const query = this.partSearch.trim().toLowerCase();
    const partMatches = (id: string) => {
      const part = hierarchy.parts.get(id);
      return [id, part?.label, part?.partNumber].some((text) => text?.toLowerCase().includes(query));
    };
    return this.subassemblyGroups().flatMap((group) => {
      const whole = !query || group.label.toLowerCase().includes(query);
      const ids = this.listed(group.ids).filter((id) => whole || partMatches(id));
      return ids.length ? [{ ...group, ids }] : [];
    });
  }

  /** A header for each assembly, with the way to fold it away and an eye for all of it. */
  private groupedPartMarkup(parts: PartGroup[], rowFor: (group: PartGroup) => string): string[] {
    const byId = new Map(parts.map((part) => [part.key, part]));
    const searching = this.partSearch.trim().length > 0;
    return this.groupedPartRows().flatMap((group) => {
      const state = showingState(group.ids, (id) => this.isPartHidden(id));
      const folded = !searching && this.collapsedGroups.has(group.key);
      const count = group.ids.length === 1 ? '1 part' : `${group.ids.length} parts`;
      const note = [count, group.note, showingNote(state)].filter(Boolean).join(' · ');
      const head = `
        <li class="v-group-head ${state === 'none' ? 'is-hidden' : ''}">
          <button class="v-group-main" data-act="group-toggle" data-id="${escapeHtml(group.key)}" aria-expanded="${!folded}">
            <span class="v-group-chevron" aria-hidden="true">${icons.chevron(16)}</span>
            <span class="v-group-name">${escapeHtml(group.label)}</span><small>${escapeHtml(note)}</small>
          </button>
          <button class="icon-link" data-act="group-vis" data-id="${escapeHtml(group.key)}" aria-label="${escapeHtml(eyeLabel(state, group.label))}">
            ${eyeIcon(state)}
          </button>
        </li>`;
      if (folded) return [head];
      const rows = group.ids.map((id) => byId.get(id)).filter((part): part is PartGroup => part !== undefined);
      return [head, ...rows.map(rowFor)];
    });
  }

  /** Hides or shows every part of an assembly in the Part list. */
  private toggleSubassembly(key: string): void {
    const group = this.groupedPartRows().find((g) => g.key === key);
    if (group) this.setShowing(group.ids, group.label);
  }

  /** The eye's rule: hide what is all on screen; anything less is shown in full. */
  private setShowing(ids: string[], label: string): void {
    if (!ids.length) return;
    const materializeIsolationFrom = this.hierarchy?.parts.keys();
    if (eyeAction(showingState(ids, (id) => this.isPartHidden(id))) === 'hide') {
      this.history.hide(ids, `Hide ${label}`, { materializeIsolationFrom });
    } else {
      this.history.restore(ids, `Show ${label}`, { materializeIsolationFrom });
    }
  }

  private sharedCount(ids: string[], systemId: string): number {
    const parts = this.hierarchy?.parts;
    if (!parts) return 0;
    return ids.filter((id) => {
      const part = parts.get(id);
      return part ? isSharedSystemInterface(part, systemId) : false;
    }).length;
  }

  private renderPartsPanel(container: HTMLElement): void {
    if (container.dataset.panel !== 'parts') {
      container.dataset.panel = 'parts';
      container.innerHTML = `
        <div class="v-panel v-panel-parts">
          <div class="v-panel-head v-parts-head">
            <h2 data-parts-heading></h2>
            <button class="icon-link" data-act="parts" data-parts-close>${icons.close(20)}</button>
          </div>
          <div class="v-teardown" data-teardown hidden></div>
          <div class="v-search-row" data-search-row>
            <label class="v-search">
              ${icons.search(18)}
              <input type="search" data-search="1" aria-label="Search parts" />
            </label>
            <button class="chip v-visible-only" data-act="visible-only" aria-pressed="false" title="List only the parts on screen" hidden></button>
          </div>
          <div class="v-segmented v-parts-picker" role="group" aria-label="What to select" data-parts-picker>
            ${PARTS_PICKS.map((l) => `<button data-act="level" data-id="${l.id}">${l.label}</button>`).join('')}
          </div>
          <div class="v-select-all" data-select-all-row hidden>
            <span class="v-select-all-label" data-select-all-label></span>
            <button class="v-switch" data-act="hardware" role="switch" aria-checked="true" title="Fasteners and seals" hidden>
              <span>Hardware</span><span class="switch" aria-hidden="true"></span>
            </button>
            <button class="icon-link" data-act="select-all" data-select-all-eye aria-label="Hide all"></button>
          </div>
          <div class="v-panel-scroll"><ul class="v-list"></ul></div>
        </div>
      `;
      container.querySelector<HTMLInputElement>('[data-search]')!.value = this.partSearch;
    }

    const legacy = this.explorerMode === 'parts';
    const pick = this.currentPick();
    container.querySelectorAll<HTMLButtonElement>('[data-act="level"]').forEach((button) => {
      button.hidden = button.dataset.id === 'teardown' && !this.hasTeardownLayers();
      button.setAttribute('aria-pressed', String(button.dataset.id === pick));
    });
    const all = [...(this.hierarchy?.parts.keys() ?? [])];
    const filter = visibleFilter(all.length, all.filter((id) => !this.isPartHidden(id)).length);
    if (!filter.offered) this.visibleOnly = false;
    const visibleOnly = container.querySelector<HTMLButtonElement>('[data-act="visible-only"]')!;
    visibleOnly.hidden = !filter.offered;
    visibleOnly.textContent = filter.label;
    visibleOnly.setAttribute('aria-pressed', String(this.visibleOnly));
    const hardware = container.querySelector<HTMLButtonElement>('[data-act="hardware"]')!;
    hardware.hidden = !this.hasHardwareRoles();
    hardware.setAttribute('aria-checked', String(!this.hideHardware));
    const { title } = PARTS_PICKS.find((p) => p.id === pick)!;
    container.querySelector<HTMLElement>('[data-parts-heading]')!.textContent = title;
    container.querySelector<HTMLElement>('[data-parts-close]')!.setAttribute('aria-label', `Close ${title.toLowerCase()}`);
    const teardown = this.explorerMode === 'teardown';
    container.querySelector<HTMLElement>('.v-panel-parts')!.classList.toggle('is-teardown', teardown);
    container.querySelector<HTMLElement>('[data-search-row]')!.hidden = teardown;
    container.querySelector<HTMLElement>('.v-panel-scroll')!.hidden = teardown;
    container.querySelector<HTMLElement>('[data-teardown]')!.hidden = !teardown;
    if (teardown) {
      container.querySelector<HTMLElement>('[data-select-all-row]')!.hidden = true;
      this.renderTeardown(container.querySelector<HTMLElement>('[data-teardown]')!);
      return;
    }
    const search = container.querySelector<HTMLInputElement>('[data-search]')!;
    search.setAttribute('aria-label', 'Search parts');
    search.placeholder = !this.hierarchy
      ? 'Loading parts…'
      : filter.offered
        ? 'Search'
        : `Search ${this.hierarchy.parts.size.toLocaleString()} parts`;

    if (!legacy) {
      search.setAttribute('aria-label', 'Search systems and parts');
      search.placeholder = filter.offered ? 'Search' : 'Search systems and parts';
      this.renderExplorerList(container);
      return;
    }
    const filteredGroups = this.filteredPartGroups();
    const allListedIds = filteredGroups.flatMap((group) => group.ids);
    const selectAll = selectAllState({
      listedIds: allListedIds,
      isHidden: (id) => this.isPartHidden(id),
      filtered: this.partSearch.trim().length > 0,
      matchedGroups: filteredGroups.length,
      level: this.listLevel,
    });
    const selectAllRow = container.querySelector<HTMLElement>('[data-select-all-row]')!;
    const selectAllLabel = container.querySelector<HTMLElement>('[data-select-all-label]')!;
    const selectAllEye = container.querySelector<HTMLButtonElement>('[data-select-all-eye]')!;
    const listedState = showingState(allListedIds, (id) => this.isPartHidden(id));
    selectAllRow.hidden = filteredGroups.length === 0;
    selectAllLabel.textContent = selectAll.label;
    selectAllEye.innerHTML = eyeIcon(listedState);
    selectAllEye.setAttribute('aria-label', eyeLabel(listedState, selectAll.label));

    const selected = new Set(this.getActiveSelectionTarget()?.partIds ?? []);
    // In the Part list the assembly is a header and its parts sit under it, so a part needs no second line.
    const nested = this.listLevel === 'part';
    const rowFor = (group: PartGroup): string => {
      const state = showingState(group.ids, (id) => this.isPartHidden(id));
      const count = group.ids.length === 1 ? '1 part' : `${group.ids.length} parts`;
      const features = nested ? featureSheetFor(this.entry.id, group.key)?.features.length : 0;
      const note = [nested ? '' : count, nested ? '' : group.note, features ? `${features} features` : '', showingNote(state)]
        .filter(Boolean)
        .join(' · ');
      const isSelected = selected.size > 0 && group.ids.every((id) => selected.has(id));
      return `
        <li class="v-row ${nested ? 'v-grouped-part' : ''} ${state === 'none' ? 'is-hidden' : ''} ${isSelected ? 'is-selected' : ''}">
          <button class="v-row-main" data-act="pick" data-id="${escapeHtml(group.key)}">
            <span>${escapeHtml(group.label)}</span>${note || !nested ? `<small>${escapeHtml(note)}</small>` : ''}
          </button>
          ${nested ? this.featuresShortcut(group.key, group.label) : ''}
          <button class="icon-link" data-act="vis" data-id="${escapeHtml(group.key)}" aria-label="${escapeHtml(eyeLabel(state, group.label))}">
            ${eyeIcon(state)}
          </button>
        </li>`;
    };
    const rows = nested ? this.groupedPartMarkup(filteredGroups, rowFor) : filteredGroups.map(rowFor);

    patchList(
      container.querySelector<HTMLElement>('.v-list')!,
      rows.length ? rows : this.hierarchy ? ['<li class="empty-note">No parts match.</li>'] : []
    );
  }

  private hasCanonicalMembership(): boolean {
    return [...this.hierarchy?.parts.values() ?? []].some(p => p.primarySystem || p.installationGroup || p.secondarySystems?.length);
  }

  private hasTeardownLayers(): boolean {
    return [...this.hierarchy?.parts.values() ?? []].some(p => p.teardownLayer !== undefined);
  }

  private hasHardwareRoles(): boolean {
    return [...this.hierarchy?.parts.values() ?? []].some(isHardwarePart);
  }

  private filterHardware(ids: string[]): string[] {
    return this.hideHardware ? ids.filter(id => !isHardwarePart(this.hierarchy?.parts.get(id))) : ids;
  }

  private syncExplorerVisuals(): void {
    const hierarchy = this.hierarchy;
    const view = this.activeClipName ? this.motionViews.get(this.activeClipName) : undefined;
    this.visualManager.setExplorerState({
      coverIds: view?.coverIds ?? null,
      wholeIds: view?.wholeIds ?? null,
      motionPartIds: this.motionIsolated && this.activeClipName ? this.motionParts.get(this.activeClipName) : null,
      systemPartIds: (this.activeClipName ? this.flowFocus.get(this.activeClipName) : undefined)
        ?? (hierarchy && this.activeSystemId ? canonicalSystemPartIds(hierarchy, this.activeSystemId) : null),
      peeledPartIds: hierarchy && this.activeTeardownLayer !== null
        ? partsBeforeTeardownLayer(hierarchy, this.activeTeardownLayer) : [],
      hideHardware: this.hideHardware,
    });
    if (this.selectedAnchorPartId && !this.visualManager.isPartVisible(this.selectedAnchorPartId)) {
      this.selectedAnchorPartId = null;
      this.visualManager.setSelection([]);
    }
    this.sceneManager?.requestRender();
  }

  private setHardwareHidden(hidden: boolean): void {
    this.hideHardware = hidden;
    this.syncExplorerVisuals();
    this.syncChrome();
  }

  private currentPick(): PartsPick {
    if (this.explorerMode === 'teardown') return 'teardown';
    if (this.explorerMode === 'systems') return 'system';
    return this.listLevel === 'feature' ? 'part' : this.listLevel;
  }

  /** The size of thing a tap takes hold of. Inside one system, and between layers, that is a part. */
  private tapLevel(): SelectionLevel {
    return this.explorerMode === 'teardown' || this.activeSystemId !== null ? 'part' : this.listLevel;
  }

  /** Sets what is in hand, without touching what is selected or remembered. */
  private openPick(pick: PartsPick): void {
    this.explorerMode = pick === 'teardown' ? 'teardown'
      : pick === 'system' && this.hasCanonicalMembership() ? 'systems' : 'parts';
    this.listLevel = pick === 'teardown' ? 'part' : pick;
    this.selectionLevel = this.tapLevel();
  }

  private changePick(pick: PartsPick): void {
    if (!PARTS_PICKS.some((p) => p.id === pick) || pick === this.currentPick()) return;
    const mode = this.explorerMode;
    this.systemBrowsing = false;
    this.activeSystemId = null;
    this.activeTeardownLayer = null;
    this.openPick(pick);
    setPartsPick(pick);
    if (mode !== this.explorerMode) this.syncExplorerVisuals();
    // The part in hand widens to its assembly or system; taking layers off starts with nothing in hand.
    this.selectPartById(pick === 'teardown' ? null : this.selectedAnchorPartId);
  }

  /** While the search is typed into, the sheet stands on the keyboard, so the parts found stay in view. */
  private readonly syncKeyboard = (): void => {
    const view = window.visualViewport;
    const typing = this.upright() && document.activeElement?.matches('[data-search]') && this.root.contains(document.activeElement);
    const room = view && typing ? keyboardRoom(window.innerHeight, view.height, view.scale) : null;
    this.root.classList.toggle('is-typing', room !== null);
    if (!room) return;
    this.root.style.setProperty('--keyboard', `${room.covered}px`);
    this.root.style.setProperty('--typing-sheet', `${room.sheet}px`);
    // Safari slides the page up to show the box, which has already made its own way up.
    if (view!.offsetTop > 0) window.scrollTo(0, 0);
  };

  private clearExplorerFocus(): void {
    this.systemBrowsing = false;
    this.activeSystemId = null;
    this.activeTeardownLayer = null;
    this.syncExplorerVisuals();
    this.selectPartById(null);
  }

  private pickExplorerSystem(id: string): void {
    if (!this.hierarchy || !this.filterHardware(canonicalSystemPartIds(this.hierarchy, id)).length) return;
    if (this.activeSystemId !== id) this.listScroll = this.partsScroll();
    this.systemBrowsing = false;
    this.activeSystemId = this.activeSystemId === id ? null : id;
    this.activeTeardownLayer = null;
    this.syncExplorerVisuals();
    this.selectPartById(null);
  }

  private systemFocused(): boolean {
    return this.explorerMode === 'systems' && this.activeSystemId !== null && this.hierarchy !== null;
  }

  /** The focused system: its parts, how many it shares with others, and whether it is isolated. */
  private focusedSystem(): { id: string; label: string; ids: string[]; shared: number; isolated: boolean } | null {
    const hierarchy = this.hierarchy;
    const id = this.activeSystemId;
    if (!hierarchy || !id) return null;
    const ids = this.filterHardware(canonicalSystemPartIds(hierarchy, id));
    const label = SYSTEM_LABELS.get(id) ?? id;
    const now = this.history.isolatedIds;
    return {
      id,
      label,
      ids,
      shared: ids.filter((partId) => {
        const part = hierarchy.parts.get(partId);
        return part ? isSharedSystemInterface(part, id) : false;
      }).length,
      isolated: now !== null && ids.length > 0 && now.size === ids.length && ids.every((partId) => now.has(partId)),
    };
  }

  /** Back from one system to all of them, to the same place in the list. */
  private clearSystemFocus(): void {
    this.clearExplorerFocus();
    const list = this.root.querySelector('.v-panel-parts .v-panel-scroll');
    if (list) list.scrollTop = this.listScroll;
  }

  private isolateSystem(): void {
    const system = this.focusedSystem();
    if (!system || !system.ids.length) return;
    if (system.isolated) this.history.clearIsolation();
    else this.history.isolate(system.ids, `Isolate ${system.label}`);
  }

  /** Hide or show every part of one system. */
  private toggleSystemVisibility(id: string): void {
    if (!this.hierarchy) return;
    const ids = this.listed(canonicalSystemPartIds(this.hierarchy, id));
    if (!ids.length) return;
    this.setShowing(ids, SYSTEM_LABELS.get(id) ?? id);
  }

  private toggleAllExplorer(): void {
    const ids = this.explorerPartIds();
    this.setShowing(ids, this.partSearch.trim() ? `${ids.length} matching` : 'all parts');
  }

  /** The parts under the systems listed: all of a system the search names, or the parts it matches. */
  private explorerPartIds(): string[] {
    const hierarchy = this.hierarchy;
    if (!hierarchy) return [];
    const query = this.partSearch.trim().toLowerCase();
    if (!query) return this.listed([...hierarchy.parts.keys()]);
    const ids = systemExplorerTiers(hierarchy).flatMap((tier) => tier.groups).flatMap((group) =>
      group.partIds.filter((id) => group.label.toLowerCase().includes(query) || this.partMatches(id, query)));
    return this.listed([...new Set(ids)]);
  }

  private partMatches(id: string, query: string): boolean {
    const part = this.hierarchy?.parts.get(id);
    return [id, part?.label, part?.partNumber].some((text) => text?.toLowerCase().includes(query));
  }

  private renderSystemPanel(container: HTMLElement): void {
    const system = this.focusedSystem();
    if (!system) return;
    const parts = `${system.ids.length} parts`;
    const close = `<button class="icon-link" data-act="system-clear" aria-label="Close ${escapeHtml(system.label)}">${icons.close(20)}</button>`;
    const isolate = `<button class="v-tool" data-act="system-isolate" aria-pressed="${system.isolated}">${system.isolated ? 'Show all again' : 'Isolate'}</button>`;
    container.dataset.panel = 'system';
    if (this.wide.matches) {
      container.innerHTML = `
        <div class="v-panel v-system-card">
          <div class="v-panel-head">
            <div><h2>${escapeHtml(system.label)}</h2><p class="v-part-sub">${parts}${sharedPill(system.shared)}</p></div>${close}
          </div>
          <div class="v-part-actions">${isolate}</div>
        </div>`;
      return;
    }
    container.innerHTML = `
      <div class="v-panel v-part-bar v-system-bar">
        <div class="v-part-back"><button class="v-player-back" data-act="system-clear"><span class="v-arrow is-left">${icons.chevron(16)}</span><span>All systems</span></button>${close}</div>
        <div class="v-panel-head"><h2>${escapeHtml(system.label)}</h2></div>
        <p class="v-part-sub">${parts}${sharedPill(system.shared)}</p>
        <div class="v-part-actions"><button class="v-tool" data-act="system-parts">Parts</button>${isolate}</div>
      </div>`;
  }

  private inspectExplorerPart(id: string): void {
    if (!this.hierarchy?.parts.has(id)) return;
    // Reveal a manually hidden part, but never silently override the hardware or peel filters.
    if (this.hideHardware && isHardwarePart(this.hierarchy.parts.get(id))) return;
    if (this.isPartHidden(id)) this.history.restore([id], 'Show part', {
      materializeIsolationFrom: this.hierarchy.parts.keys(),
    });
    if (!this.visualManager.isPartVisible(id)) return;
    this.selectionLevel = 'part';
    const scroll = this.partsScroll();
    if (!this.wide.matches) this.partsOpen = false;
    this.selectPartById(id, false);
    this.partDetailsForced = true;
    this.partFromList = !this.wide.matches;
    this.listScroll = scroll;
    this.syncChrome();
    this.followSelection();
  }

  private teardownLayers(): number[] {
    return this.hierarchy ? teardownExplorerLayers(this.hierarchy).map((group) => group.layer) : [];
  }

  /** Set how many layers are off, holding the first one still on. */
  private setTeardownRemoved(removed: number): void {
    const layers = this.teardownLayers();
    const next = layerAfter(layers, removed);
    if (next === this.activeTeardownLayer) return;
    this.activeTeardownLayer = next;
    this.activeSystemId = null;
    this.syncExplorerVisuals();
    this.selectPartById(null);
  }

  /** Drawn once, then updated, so a drag on the slider is not interrupted by redrawing it. */
  private renderTeardown(el: HTMLElement): void {
    const hierarchy = this.hierarchy;
    if (!hierarchy) return;
    const layers = teardownExplorerLayers(hierarchy);
    const numbers = layers.map((group) => group.layer);
    const step = teardownStep(numbers, this.activeTeardownLayer);
    if (el.dataset.built !== String(numbers.length)) {
      el.dataset.built = String(numbers.length);
      const last = Math.max(1, numbers.length - 1);
      const ticks = numbers.map((_, i) => `<i style="left:calc(8px + (100% - 16px) * ${i / last})"></i>`).join('');
      el.innerHTML = `
        <div class="v-teardown-status">
          <h2 data-td-title></h2>
          <p class="v-part-sub" data-td-next></p>
        </div>
        <div class="v-teardown-track">
          <span>Layers</span>
          <div class="v-player-track">
            <input type="range" data-teardown-slider min="0" max="${numbers.length - 1}" step="1" aria-label="Layers removed" />
            <span class="v-ticks" aria-hidden="true">${ticks}</span>
          </div>
        </div>
        <div class="v-part-actions">
          <button class="v-tool" data-act="teardown-back">Put back</button>
          <button class="v-tool is-primary" data-act="teardown-next">Peel next</button>
        </div>`;
    }
    const nextIds = step.next === null ? [] : this.filterHardware(layers.find((g) => g.layer === step.next)?.partIds ?? []);
    const words = teardownWords(step, nextIds.length);
    const set = (selector: string, text: string) => {
      const node = el.querySelector<HTMLElement>(selector)!;
      if (node.textContent !== text) node.textContent = text;
    };
    set('[data-td-title]', words.title);
    set('[data-td-next]', words.next);
    const slider = el.querySelector<HTMLInputElement>('[data-teardown-slider]')!;
    if (!slider.matches(':active')) slider.value = String(step.removed);
    el.querySelector<HTMLButtonElement>('[data-act="teardown-back"]')!.disabled = !step.canPutBack;
    el.querySelector<HTMLButtonElement>('[data-act="teardown-next"]')!.disabled = !step.canPeel;
    const unknown = [...hierarchy.parts.values()].filter((p) => p.teardownLayer === undefined).length;
    el.dataset.unknown = String(unknown);
  }

  private renderExplorerList(container: HTMLElement): void {
    const list = container.querySelector<HTMLElement>('.v-list')!;
    const hierarchy = this.hierarchy;
    const everything = this.explorerPartIds();
    const allRow = container.querySelector<HTMLElement>('[data-select-all-row]')!;
    allRow.hidden = !hierarchy;
    const everythingState = showingState(everything, (id) => this.isPartHidden(id));
    container.querySelector<HTMLElement>('[data-select-all-label]')!.textContent =
      this.partSearch.trim() ? `All matching (${everything.length.toLocaleString('en-US')})` : `${everything.length.toLocaleString('en-US')} parts`;
    const allEye = container.querySelector<HTMLElement>('[data-select-all-eye]')!;
    allEye.innerHTML = eyeIcon(everythingState);
    allEye.setAttribute('aria-label', eyeLabel(everythingState, 'all parts'));
    if (!hierarchy) return patchList(list, []);
    const query = this.partSearch.trim().toLowerCase();
    const partMatches = (id: string) => this.partMatches(id, query);
    const matches = (label: string, ids: string[]) =>
      !query || label.toLowerCase().includes(query) || ids.some(partMatches);
    const partRows = (ids: string[], system: string | null, groupLabel: string) =>
      this.listed(ids).filter(id => !query || groupLabel.toLowerCase().includes(query) || partMatches(id)).map(id => {
        const p = hierarchy.parts.get(id)!;
        const shared = system && isSharedSystemInterface(p, system);
        return `<li class="v-row v-explorer-part ${this.selectedAnchorPartId === id ? 'is-selected' : ''}">
          <button class="v-row-main" data-act="explorer-part" data-id="${escapeHtml(id)}">
          <span>${escapeHtml(p.label)}</span>${shared ? '<small class="v-interface-pill" title="Shared with another system">Shared</small>' : ''}</button>${this.featuresShortcut(id, p.label)}</li>`;
      });
    const rows: string[] = [];
    if (this.explorerMode === 'systems') {
      for (const tier of systemExplorerTiers(hierarchy)) {
        const groups = tier.groups.filter(group => matches(group.label, group.partIds)
          && (!this.visibleOnly || this.listed(group.partIds).length > 0));
        if (!groups.length && (query || this.visibleOnly)) continue;
        const collapsed = this.collapsedTiers.has(tier.id) && !query;
        rows.push(`<li class="v-explorer-tier"><button class="v-row-main" data-act="explorer-tier"
          data-id="${tier.id}" aria-expanded="${!collapsed}">${collapsed ? '<span aria-hidden="true">▸ </span>' : ''}${escapeHtml(tier.label)}</button></li>`);
        if (collapsed) continue;
        for (const group of groups) {
          const ids = this.listed(group.partIds);
          const active = this.activeSystemId === group.id;
          const state = showingState(ids, (id) => this.isPartHidden(id));
          const note = showingNote(state);
          rows.push(`<li class="v-row v-system-row ${active ? 'is-selected' : ''} ${state === 'none' ? 'is-hidden' : ''}"><button class="v-row-main"
            data-act="explorer-system" data-id="${group.id}" aria-pressed="${active}" ${ids.length ? '' : 'disabled'}>
            <span>${escapeHtml(group.label)}</span><span class="v-sub-line"><small>${ids.length} parts${note ? ` · ${note}` : ''}</small>${sharedPill(this.sharedCount(ids, group.id))}</span></button>
            <button class="icon-link" data-act="system-vis" data-id="${group.id}" aria-label="${escapeHtml(eyeLabel(state, group.label))}" ${ids.length ? '' : 'disabled'}>
              ${eyeIcon(state)}
            </button></li>`);
          if (active) rows.push(...partRows(ids, group.id, group.label));
        }
      }
      const unmapped = [...hierarchy.parts.values()].filter(p => !p.primarySystem && !p.installationGroup && !p.secondarySystems?.length).length;
      if (unmapped) rows.push(`<li class="empty-note">${unmapped} unclassified parts remain available under Part.</li>`);
    }
    patchList(list, rows.length ? rows : ['<li class="empty-note">No parts match.</li>']);
  }

  /** The features of the part in hand, or the parts that have features to look at. */
  private renderFeaturesPanel(container: HTMLElement): void {
    if (container.dataset.panel !== 'features') {
      container.dataset.panel = 'features';
      container.innerHTML = featuresPanelMarkup();
    }
    const subject = this.featureSubject();
    if (!subject) return;
    const shown = this.shownFor(subject.sheet);
    const back = this.study?.fromList ? 'Back to parts' : 'Back to part';
    container.querySelector<HTMLElement>('.v-features-back-text')!.textContent = back;
    container.querySelector<HTMLElement>('.v-features-back')!.setAttribute('aria-label', back);
    container.querySelector<HTMLElement>('[data-features-title]')!.textContent = `${subject.sheet.title} features`;
    container.querySelector<HTMLElement>('[data-features-count]')!.textContent =
      `${shown.size} of ${subject.sheet.features.length} labels on`;
    const features = subject.sheet.features;
    container.querySelectorAll<HTMLButtonElement>('.v-features-actions [data-act]').forEach((button) => {
      const view = button.dataset.act!.replace('features-', '') as FeaturesView;
      button.setAttribute('aria-pressed', String(featuresViewMatches(features, shown, view)));
    });
    // "Default" is not a choice of its own where it would be the same as all or none.
    const defaults = featureIdsFor(features, 'default').size;
    const defaultButton = container.querySelector<HTMLButtonElement>('[data-features-default]')!;
    defaultButton.textContent = `Default · ${defaults}`;
    defaultButton.hidden = defaults === 0 || defaults === features.length;
    patchList(
      container.querySelector<HTMLElement>('.v-list')!,
      featureListRows(subject.sheet.features, shown, this.activeFeatureId)
    );
  }

  private isPartHidden(id: string): boolean {
    return (
      !this.visualManager.isPartVisible(id) ||
      this.history.hiddenIds.has(id) ||
      (this.history.isolatedIds !== null && !this.history.isolatedIds.has(id))
    );
  }

  /** What the panel may list of `ids`: the hardware switch and the Visible filter take parts out. */
  private listed(ids: string[]): string[] {
    const kept = this.filterHardware(ids);
    return this.visibleOnly ? kept.filter((id) => !this.isPartHidden(id)) : kept;
  }

  private filteredPartGroups(): PartGroup[] {
    // The Part list is every part under its assembly; the parts are what a press acts on.
    if (this.listLevel === 'part' && this.hierarchy) {
      const parts = this.hierarchy.parts;
      return this.groupedPartRows()
        .flatMap((group) => group.ids)
        .map((id) => ({ key: id, label: parts.get(id)!.label, note: '', ids: [id] }));
    }
    const query = this.partSearch.trim().toLowerCase();
    const matches = (group: PartGroup) =>
      !query ||
      group.label.toLowerCase().includes(query) ||
      group.ids.some((id) => {
        const part = this.hierarchy?.parts.get(id);
        return [id, part?.label, part?.partNumber].some((text) => text?.toLowerCase().includes(query));
      });
    return this.partGroups().map(group => ({ ...group, ids: this.listed(group.ids) }))
      .filter(group => group.ids.length && matches(group));
  }

  private toggleAllListed(): void {
    if (this.explorerMode !== 'parts') return this.toggleAllExplorer();
    const groups = this.filteredPartGroups();
    const allListedIds = Array.from(new Set(groups.flatMap((group) => group.ids)));
    if (allListedIds.length === 0) return;

    const query = this.partSearch.trim();
    this.setShowing(allListedIds, query ? `${allListedIds.length} matching` : 'all parts');
  }

  private pickGroup(key: string): void {
    const group = this.filteredPartGroups().find((g) => g.key === key);
    if (!group) return;
    if (group.ids.every((id) => this.isPartHidden(id))) {
      this.history.restore(group.ids, `Show ${group.label}`, {
        materializeIsolationFrom: this.hierarchy?.parts.keys(),
      });
    }
    this.selectionLevel = this.listLevel;
    const scroll = this.partsScroll();
    if (!this.wide.matches) this.partsOpen = false;
    this.selectPartById(group.ids[0], false);
    if (!this.wide.matches) {
      this.partFromList = true;
      this.partDetailsForced = true;
      this.listScroll = scroll;
    }
    this.syncChrome();
    this.followSelection();
  }

  private toggleGroup(key: string): void {
    const group = this.filteredPartGroups().find((g) => g.key === key);
    if (!group) return;
    this.setShowing(group.ids, group.label);
  }

  private renderPartPanel(container: HTMLElement): void {
    const target = this.getActiveSelectionTarget();
    const part = this.selectedAnchorPartId ? this.hierarchy?.parts.get(this.selectedAnchorPartId) : null;
    if (!target || !part) return;
    container.dataset.panel = 'part';

    const engineId = hasIpcForEngine(this.entry.id) ? this.entry.id : CATALOGUE_ENGINE[this.entry.id];
    const found = engineId
      ? findCatalogueItem(
          getAllIpcFigures().filter((f) => f.engineId === engineId),
          target.partIds,
          (id) => THREE.PropertyBinding.sanitizeNodeName(id)
        )
      : null;

    const single = target.partIds.length === 1;
    const sheet = single ? featureSheetFor(this.entry.id, target.partIds[0]) : null;
    const record = (label: string, value: string) =>
      `<div class="record-row"><dt>${label}</dt><dd>${escapeHtml(value)}</dd></div>`;
    const rows = found
      ? [
          record('Part number', found.item.partNumber),
          record('Quantity', String(found.item.qtyPerAssy)),
          record('Catalogue figure', found.item.figureCallout),
          record('Evidence', found.item.evidenceTier.replace(/^./, (c) => c.toUpperCase())),
        ]
      : [
          single && part.partNumber ? record('Part number', part.partNumber) : '',
          this.selectionLevel === 'system' ? '' : record('System', part.systemLabel),
          this.selectionLevel === 'system' || part.subassemblyLabel === 'General'
            ? ''
            : record('Assembly', part.subassemblyLabel),
          single ? '' : record('Parts', String(target.partIds.length)),
        ];
    const catalogueHash = found
      ? `#/ipc/${encodeURIComponent(engineId)}/${encodeURIComponent(found.figureId)}?item=${encodeURIComponent(found.item.id)}`
      : '';

    const shared = this.activeSystemId && isSharedSystemInterface(part, this.activeSystemId)
      ? `<div class="v-shared-interface"><span class="v-interface-pill">Shared Interface</span>
          ${part.interfaceNote ? `<p>${escapeHtml(part.interfaceNote)}</p>` : ''}</div>`
      : '';
    const features = sheet
      ? `<button class="v-tool v-features-button" data-act="features">${icons.callout(18)} Features · ${sheet.features.length}<span class="v-arrow">${icons.chevron(16)}</span></button>`
      : '';
    const close = `<button class="icon-link" data-act="close-part" aria-label="Close">${icons.close(20)}</button>`;
    const hide = `<button class="v-tool" data-act="hide">${icons.eyeOff(18)} Hide</button>`;
    const isolate = `<button class="v-tool" data-act="isolate">${icons.isolate(18)} Isolate</button>`;
    const focus = `<button class="v-tool" data-act="focus" aria-pressed="${focusMode()}">${icons.focus(18)} Focus</button>`;
    const links = `${found ? `<a class="button-primary" href="${catalogueHash}">Show in parts catalogue</a>` : ''}
          <button class="text-button sheet-center" data-act="report">Report an issue</button>`;

    if (this.wide.matches) {
      container.innerHTML = `
        <div class="v-panel">
          <div class="v-panel-head">
            <h2>${escapeHtml(target.targetLabel)}</h2>${close}
          </div>
          <div class="v-panel-scroll">
            ${shared}
            <dl class="record">${rows.join('')}</dl>
            ${features}
            <div class="v-part-actions">${hide}${isolate}${focus}</div>
            ${links}
          </div>
        </div>`;
      return;
    }

    // A phone has a short bar over the model; Details opens out the rest.
    const number = found ? found.item.partNumber : single ? part.partNumber : `${target.partIds.length} parts`;
    const summary = [this.selectionLevel === 'system' ? '' : part.systemLabel, number].filter(Boolean).join(' · ');
    container.innerHTML = `
      <div class="v-panel v-part-bar">
        ${this.partFromList
          ? `<div class="v-part-back"><button class="v-player-back" data-act="part-back"><span class="v-arrow is-left">${icons.chevron(16)}</span><span>Back to parts</span></button>${close}</div>`
          : ''}
        <div class="v-panel-head">
          <h2>${escapeHtml(target.targetLabel)}</h2>${this.partFromList ? '' : close}
        </div>
        <p class="v-part-sub">${escapeHtml(summary)}</p>
        ${shared}
        ${features}
        <div class="v-part-actions"><button class="v-tool" data-act="part-details" aria-expanded="${this.partExpanded}">${icons.book(18)} Details</button>${hide}${isolate}</div>
        ${this.partExpanded
          ? `<div class="v-panel-scroll"><dl class="record">${rows.join('')}</dl><div class="v-part-actions">${focus}</div>${links}</div>`
          : ''}
      </div>`;
  }

  private renderSectionPanel(container: HTMLElement): void {
    const section = this.sceneManager?.currentSectionState;
    if (!section) return;
    if (container.dataset.panel !== 'section') {
      container.dataset.panel = 'section';
      container.innerHTML = `
        <div class="v-panel">
          <div class="v-panel-head">
            <h2>Section cut</h2>
            <button class="icon-link" data-act="section-off" aria-label="Remove the cut">${icons.close(20)}</button>
          </div>
          <div class="v-segmented" role="group" aria-label="Cut direction">
            ${SECTION_AXES.map((a) => `<button data-act="section-axis" data-id="${a.id}">${a.label}</button>`).join('')}
          </div>
          <label class="v-position">
            <span>Position</span>
            <input type="range" data-section-pos="1" min="-1" max="1" step="0.01" value="${section.position}" />
          </label>
          <div class="v-pair">
            <button class="v-tool" data-act="section-flip">Flip side</button>
            <button class="button-primary" data-act="section-done">Done</button>
          </div>
        </div>
      `;
    }
    container
      .querySelectorAll<HTMLButtonElement>('[data-act="section-axis"]')
      .forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.id === section.axis)));
  }

  private renderNotice(): void {
    const notice = this.root.querySelector<HTMLElement>('[data-notice]')!;
    // The features view isolates its own part, and its Back puts things right.
    if (this.study) {
      notice.hidden = true;
      notice.innerHTML = '';
      return;
    }
    const hidden = this.history.hiddenCount;
    const translucent = this.history.translucentIds.size;
    const isolated = this.history.isolatedIds?.size ?? 0;
    const changed = hidden + translucent + isolated > 0;
    // The bar is there only while something is hidden or see-through, to keep the model clear.
    const cut =
      !this.sectionOpen && (this.sceneManager?.currentSectionState.axis ?? 'none') !== 'none';

    if (changed) {
      const log = this.history.getUndoHistoryPreview();
      const label = visibilityLabel({
        hidden,
        translucent,
        isolated,
        lastAction: log[log.length - 1]?.actionLabel ?? '',
      });
      notice.hidden = false;
      notice.innerHTML = `
        <span>${escapeHtml(label)}</span>
        <button class="icon-link" data-act="undo" aria-label="Undo" ${this.history.canUndo ? '' : 'disabled'}>${icons.undo(20)}</button>
        <button class="icon-link" data-act="redo" aria-label="Redo" ${this.history.canRedo ? '' : 'disabled'}>${icons.redo(20)}</button>
        <button class="text-button" data-act="show-all">Show all</button>
      `;
    } else if (cut) {
      notice.hidden = false;
      notice.innerHTML = `<span>Section cut on</span><button class="text-button" data-act="section-off">Remove</button>`;
    } else {
      notice.hidden = true;
      notice.innerHTML = '';
    }
  }

  private updateAxes(): void {
    const svg = this.host.querySelector('[data-axes]');
    const camera = this.sceneManager?.getCameraState();
    const style = orientationMarker();
    if (!svg || !camera || style === 'off') return;
    svg.innerHTML = `<circle cx="24" cy="24" r="24" class="v-axes-disc"/>${markerMarkup(style, viewBasis(camera.pos, camera.target))}`;
  }

  private openView(): void {
    openViewSheet(this.viewOptions());
  }

  private viewOptions(): ViewOptions {
    const target = this.getActiveSelectionTarget();
    return {
      viz: this.vizMode,
      cameraLabel: CAMERA_VIEWS.find((v) => v.id === this.presetView)?.label ?? 'Custom',
      sectionOn: (this.sceneManager?.currentSectionState.axis ?? 'none') !== 'none',
      isolated: this.history.isolatedIds !== null,
      canIsolate: target !== null,
      fullscreen: document.fullscreenElement !== null,
      marker: orientationMarker(),
      floor: showFloorGrid(),
      focus: focusMode(),
      selectionDetails: selectionDetails(),
      tapToggle: tapTogglesControls(),
      hardwareVisible: !this.hideHardware,
      canFilterHardware: this.hasHardwareRoles(),
      onHardware: (on) => this.setHardwareHidden(!on),
      aboutHash: `#/model/${encodeURIComponent(this.entry.id)}`,
      onViz: (mode) => this.setVizMode(mode),
      onCamera: () => this.openCamera(),
      onSection: (on) => (on ? this.openSection() : this.closeSection(false)),
      onIsolate: (on) => {
        if (on) this.isolateSelection();
        else this.history.clearIsolation();
      },
      onReset: () => this.resetEntireScene(),
      onGestures: () => showGestureGuide(),
      onStats: () => {
        const diagnostics = this.sceneManager?.getDiagnostics();
        if (diagnostics) openPerformanceSheet(diagnostics, this.hierarchy?.parts.size ?? 0);
      },
      onFullscreen: () => this.toggleFullscreen(),
      onMarker: (choice) => {
        setOrientationMarker(choice);
        this.syncTriad();
      },
      onFocus: (on) => this.changeFocusMode(on),
      onSelectionDetails: (on) => {
        setSelectionDetails(on);
        if (!on) this.partDetailsForced = false;
        this.syncChrome();
      },
      onTapToggle: (on) => {
        setTapTogglesControls(on);
      },
      onFloor: (on) => {
        setShowFloorGrid(on);
        this.sceneManager?.setFloorGridVisible(on);
      },
    };
  }

  private openCamera(): void {
    openCameraSheet({
      current: this.presetView,
      orthographic: this.sceneManager?.projectionMode === 'orthographic',
      renderThumbnails: (views) => this.sceneManager?.renderViewThumbnails(views) ?? [],
      onView: (view) => {
        this.presetView = view;
        this.sceneManager?.applyPresetView(view, true);
      },
      onProjection: (orthographic) =>
        this.sceneManager?.setProjection(orthographic ? 'orthographic' : 'perspective'),
      onFit: () => this.sceneManager?.fitToView(true),
    });
  }

  private openShare(): void {
    const state = this.captureCurrentSceneState();
    openShareSheet({
      url: shareLink(buildShareableUrl(state, window.location.href, this.hierarchy?.parts.keys())),
      onSavePicture: () => this.takeScreenshot(),
      onSaveScene: () =>
        triggerFileDownload(
          `${this.entry.id}-scene-state.json`,
          JSON.stringify(state, null, 2),
          'application/json'
        ),
    });
  }

  private takeScreenshot(): void {
    if (!this.sceneManager) return;
    const dataUrl = this.sceneManager.captureScreenshot();
    const stamp = new Date().toISOString().slice(0, 19).replace(/[:T]/g, '-');
    triggerDataUrlDownload(`${this.entry.id}-${stamp}.png`, dataUrl);
    showToast('Picture saved');
  }

  private openReport(): void {
    const state = this.captureCurrentSceneState();
    const target = this.getActiveSelectionTarget();
    openReportSheet({
      repository: this.registry.repository,
      entry: this.entry,
      part: target ? { id: target.targetId, label: target.targetLabel } : null,
      state,
      shareUrl: buildShareableUrl(state, window.location.href, this.hierarchy?.parts.keys()),
      onSavePicture: () => this.takeScreenshot(),
    });
  }
}
