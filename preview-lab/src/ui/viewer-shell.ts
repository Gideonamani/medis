import * as THREE from 'three';
import type { ModelRegistry, PreviewModelEntry } from '../types/registry.ts';
import type {
  SceneStateV1,
  SectionAxis,
  SelectionLevel,
  VisualizationMode,
} from '../types/scene-state.ts';
import type { EngineeringHierarchy, FeedbackCategory, PresetViewId } from '../types/viewer.ts';
import { ModelAssetLoader } from '../assets/model-loader.ts';
import { SceneManager } from '../scene/scene-manager.ts';
import { attachCanvasGestures } from '../interaction/gesture-controller.ts';
import {
  buildEngineeringHierarchy,
  resolveSelectionTargetIds,
} from '../selection/hierarchy-resolver.ts';
import { SelectionVisualManager } from '../selection/selection-manager.ts';
import { VisibilityHistory } from '../history/visibility-history.ts';
import { buildShareableUrl } from '../state/scene-serializer.ts';
import { getAllIpcFigures, hasIpcForEngine } from '../ipc/ipc-catalog.ts';
import {
  buildGitHubIssueDraftUrl,
  createFeedbackReport,
  FEEDBACK_CATEGORIES,
  formatFeedbackMarkdown,
  triggerDataUrlDownload,
  triggerFileDownload,
} from '../feedback/feedback-reporter.ts';
import { ComponentContextMenu } from './context-menu.ts';
import { shouldAutoShowGestureGuide, showGestureGuide } from './gesture-guide.ts';
import { showBenchCard, showBenchStatus } from '../perf/bench-card.ts';
import { escapeHtml, formatMb } from './html.ts';
import { icons } from './icons.ts';
import { shortName } from './model-text.ts';
import { isDarkTheme, THEME_EVENT } from './theme.ts';
import { showToast } from './toast.ts';
import {
  clipProgress,
  clipTime,
  findCatalogueItem,
  motionsFor,
  visibilityLabel,
  type Motion,
} from './viewer-helpers.ts';
import {
  CAMERA_VIEWS,
  VIZ_MODES,
  openCameraSheet,
  openPerformanceSheet,
  openShareSheet,
  openViewSheet,
} from './viewer-sheets.ts';

/** Models that share part ids with an engine whose catalogue exists. */
const CATALOGUE_ENGINE: Record<string, string> = {
  'c172p-o320-d2j-installation': 'lycoming-o320-d2j',
};

const LEVELS: Array<{ id: SelectionLevel; label: string }> = [
  { id: 'part', label: 'Part' },
  { id: 'subassembly', label: 'Assembly' },
  { id: 'system', label: 'System' },
];

const SECTION_AXES: Array<{ id: SectionAxis; label: string }> = [
  { id: 'x', label: 'Front–back' },
  { id: 'y', label: 'Top–bottom' },
  { id: 'z', label: 'Left–right' },
];

/** Aircraft directions in the model's coordinates (glTF Y-up, +X forward, -Z left). */
const AXES: Array<[string, THREE.Vector3]> = [
  ['UP', new THREE.Vector3(0, 1, 0)],
  ['LEFT', new THREE.Vector3(0, 0, -1)],
  ['FWD', new THREE.Vector3(1, 0, 0)],
];

type Panel = 'parts' | 'part' | 'section';

interface PartGroup {
  key: string;
  label: string;
  note: string;
  ids: string[];
}

export class ViewerShell {
  private readonly host: HTMLElement;
  private readonly registry: ModelRegistry;
  private readonly entry: PreviewModelEntry;
  private readonly initialState: SceneStateV1 | null;
  private readonly header: HTMLElement;
  private readonly onNavigateLibrary: () => void;
  private readonly onSwitchModel: (modelId: string) => void;

  private readonly loader = new ModelAssetLoader();
  private readonly history = new VisibilityHistory();
  private readonly visualManager = new SelectionVisualManager();
  private readonly contextMenu = new ComponentContextMenu();
  private readonly motions: Motion[];
  private readonly wide = window.matchMedia('(min-width: 821px) and (min-height: 521px)');

  private root!: HTMLElement;
  private sceneManager: SceneManager | null = null;
  private disposeGestures: (() => void) | null = null;
  private hierarchy: EngineeringHierarchy | null = null;

  private selectedAnchorPartId: string | null = null;
  private selectionLevel: SelectionLevel = 'part';
  private listLevel: SelectionLevel = 'system';
  private vizMode: VisualizationMode = 'solid';
  private presetView: PresetViewId | null = 'iso';
  private partsOpen = this.wide.matches;
  private sectionOpen = false;
  private partSearch = '';

  private activeClipName: string | null = null;
  private activeClipDuration = 0;
  private activeClipTime = 0;
  private activeClipPlaying = false;
  private activeClipReversed = false;

  private disposed = false;

  private keyHandler: ((e: KeyboardEvent) => void) | null = null;
  private readonly themeHandler = () => this.sceneManager?.setBackgroundTheme(isDarkTheme());
  private readonly layoutHandler = () => {
    this.partsOpen = this.wide.matches;
    this.syncChrome();
  };

  constructor(params: {
    host: HTMLElement;
    registry: ModelRegistry;
    entry: PreviewModelEntry;
    initialState: SceneStateV1 | null;
    header: HTMLElement;
    onNavigateLibrary: () => void;
    onSwitchModel: (modelId: string) => void;
  }) {
    this.host = params.host;
    this.registry = params.registry;
    this.entry = params.entry;
    this.initialState = params.initialState;
    this.header = params.header;
    this.onNavigateLibrary = params.onNavigateLibrary;
    this.onSwitchModel = params.onSwitchModel;
    this.motions = motionsFor(params.entry.animations);
  }

  async mount(): Promise<void> {
    document.body.classList.add('viewer-locked');
    this.renderShellSkeleton();

    const canvasHost = this.host.querySelector<HTMLElement>('[data-canvas-host]')!;
    this.sceneManager = new SceneManager({
      container: canvasHost,
      onRender: () => this.updateAxes(),
      onAnimationTime: (time, duration) => {
        this.activeClipTime = time;
        this.activeClipDuration = duration;
        this.syncScrubber();
      },
    });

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

    const gestures = attachCanvasGestures(this.sceneManager.canvas, {
      onSingleTap: (pt) => this.handlePickSelect(pt.clientX, pt.clientY),
      onDoubleTap: (pt) => this.handlePickHide(pt.clientX, pt.clientY),
      onTripleTap: () => {
        if (this.history.undo()) {
          showToast('Undid the last hide');
        }
      },
      onContextAction: (pt) => this.handleContextAction(pt.clientX, pt.clientY),
    });
    this.disposeGestures = gestures.dispose;
    // After the camera is dragged the picker no longer matches a named view.
    this.sceneManager.canvas.addEventListener('pointermove', (e) => {
      if (e.buttons) this.presetView = null;
    });

    this.bindChrome();
    this.bindKeyboardShortcuts();
    window.addEventListener(THEME_EVENT, this.themeHandler);
    this.wide.addEventListener('change', this.layoutHandler);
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
    this.disposed = true;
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
    this.wide.removeEventListener('change', this.layoutHandler);
    this.disposeGestures?.();
    this.visualManager.dispose();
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
          <aside class="v-side v-side-left" data-left="1" aria-label="Parts" hidden></aside>
          <div class="v-main">
            <header class="v-top">
              <a class="icon-link" href="#/model/${encodeURIComponent(this.entry.id)}" aria-label="Back to the model page">${icons.arrowLeft(24)}</a>
              <h1 class="v-title">${escapeHtml(shortName(this.entry))}</h1>
              <button class="icon-link" data-act="share" aria-label="Share this view">${icons.share(22)}</button>
            </header>
            <div class="v-stage">
              <div class="viewer-canvas-host" data-canvas-host="1"></div>
              <svg class="v-axes" data-axes="1" viewBox="0 0 76 64" aria-hidden="true"></svg>
              <div class="v-notice" data-notice="1" role="status" hidden></div>
              <div class="loading-overlay" data-loading-overlay="1">
                <div class="loading-card">
                  <div class="loading-title">${escapeHtml(this.entry.name)}</div>
                  <div class="loading-note">${formatMb(this.entry.asset.transferBytes)} download</div>
                  <div class="loading-bar-bg">
                    <div class="loading-bar-fill" data-loading-fill="1" style="width:6%;"></div>
                  </div>
                  <div class="loading-note" data-loading-msg="1">Starting…</div>
                </div>
              </div>
            </div>
            <div class="v-bottom" data-bottom="1"></div>
          </div>
          <aside class="v-side v-side-right" data-right="1" aria-label="Details" hidden></aside>
        </div>
      </div>
    `;
    this.root = this.host.querySelector<HTMLElement>('.v-root')!;
    this.root.prepend(this.header);
  }

  private async loadActiveModel(): Promise<void> {
    const overlay = this.host.querySelector<HTMLElement>('[data-loading-overlay]');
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
      if (this.initialState) {
        this.applySceneState(this.initialState);
      }

      if (overlay) overlay.style.display = 'none';
      this.syncChrome();
      (window as unknown as Record<string, unknown>).__MEDIS_LAB__ = {
        ready: true,
        modelId: this.entry.id,
        getDiagnostics: () => this.sceneManager?.getDiagnostics() ?? null,
        getPartsCount: () => this.hierarchy?.parts.size ?? 0,
        getHiddenCount: () => this.history.hiddenCount,
        getSelectedId: () => this.selectedAnchorPartId,
        captureCanvasPng: () => this.sceneManager?.captureScreenshot() ?? null,
        hidePartById: (id: string) => this.history.hide([id], `Hide ${id}`),
        undo: () => this.history.undo(),
        setVizMode: (m: VisualizationMode) => this.setVizMode(m),
        applyPreset: (p: PresetViewId) => this.sceneManager?.applyPresetView(p, false),
        getShareUrl: () => buildShareableUrl(this.captureCurrentSceneState(), window.location.href),
      };
    } catch (err) {
      if (err instanceof DOMException && err.name === 'AbortError') return;
      const errMsg = err instanceof Error ? err.message : String(err);
      if (overlay) {
        overlay.innerHTML = `
          <div class="loading-card">
            <div class="loading-title" style="color:var(--danger);">Unable to load 3D model</div>
            <p class="loading-note">${escapeHtml(errMsg)}</p>
            <p class="loading-note">
              For local development, run <code>npm run fetch:assets</code> inside <code>preview-lab/</code> to fetch verified release GLBs.
            </p>
            <div style="display:flex; gap:8px; justify-content:flex-end;">
              <button class="btn btn-sm" data-err-back="1">Back to Explore</button>
              <button class="btn btn-primary btn-sm" data-err-retry="1">Retry</button>
            </div>
          </div>
        `;
        overlay.querySelector('[data-err-back]')?.addEventListener('click', () => this.onNavigateLibrary());
        overlay.querySelector('[data-err-retry]')?.addEventListener('click', () => {
          this.onSwitchModel(this.entry.id);
        });
      }
    }
  }

  private applySceneState(state: SceneStateV1): void {
    if (!this.sceneManager || !this.hierarchy) return;

    if (state.selectionLevel) {
      this.selectionLevel = state.selectionLevel;
      this.listLevel = state.selectionLevel;
    }
    if (state.vizMode) {
      this.vizMode = state.vizMode;
      this.visualManager.setVisualizationMode(state.vizMode);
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
      if (state.camera.projection) {
        this.sceneManager.setProjection(state.camera.projection);
      }
      this.sceneManager.setCameraPose(
        new THREE.Vector3(...state.camera.pos),
        new THREE.Vector3(...state.camera.target),
        false
      );
    }

    if (state.animation?.clip) {
      const info = this.sceneManager.selectClip(state.animation.clip, Boolean(state.animation.reversed));
      if (info) {
        this.activeClipName = state.animation.clip;
        this.activeClipDuration = info.duration;
        this.activeClipReversed = Boolean(state.animation.reversed);
        this.activeClipPlaying = Boolean(state.animation.playing);
        this.activeClipTime = state.animation.time;
        this.sceneManager.seekAnimation(state.animation.time);
        this.sceneManager.setAnimationPlaying(this.activeClipPlaying);
      }
    }

    if (skippedCount > 0) {
      showToast(`Opened the shared view (${skippedCount} parts changed in this revision)`);
    } else if (state.camera || hidden.length > 0 || state.selected) {
      showToast('Opened the shared view');
    }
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
      selected: this.selectedAnchorPartId,
      selectionLevel: this.selectionLevel,
      hidden: Array.from(this.history.hiddenIds),
      translucent: Array.from(this.history.translucentIds),
      isolated: this.history.isolatedIds ? Array.from(this.history.isolatedIds) : undefined,
      vizMode: this.vizMode,
      section: sec && sec.axis !== 'none' ? sec : undefined,
      animation: anim,
    };
  }

  private resolveTarget(partId: string): { targetId: string; targetLabel: string; partIds: string[] } | null {
    if (!this.hierarchy) return null;
    const target = resolveSelectionTargetIds(this.hierarchy, partId, this.selectionLevel);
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

  private selectPartById(partId: string | null): void {
    this.selectedAnchorPartId = partId;
    if (!partId || !this.hierarchy) {
      this.visualManager.setSelection([]);
      this.sceneManager?.requestRender();
      this.syncChrome();
      return;
    }

    const resolved = resolveSelectionTargetIds(this.hierarchy, partId, this.selectionLevel);
    if (!resolved) return;

    this.visualManager.setSelection(resolved.partIds);
    this.sceneManager?.requestRender();
    this.syncChrome();
  }

  private handlePickSelect(clientX: number, clientY: number): void {
    this.contextMenu.hide();
    if (!this.sceneManager || !this.hierarchy) return;
    const mesh = this.sceneManager.pickMeshAt(clientX, clientY);
    this.selectPartById(mesh ? (this.hierarchy.meshToPartId.get(mesh) ?? null) : null);
  }

  private handlePickHide(clientX: number, clientY: number): void {
    this.contextMenu.hide();
    if (!this.sceneManager || !this.hierarchy) return;
    const mesh = this.sceneManager.pickMeshAt(clientX, clientY);
    if (!mesh) return;
    const partId = this.hierarchy.meshToPartId.get(mesh);
    if (!partId) return;

    const resolved = this.resolveTarget(partId);
    if (!resolved) return;

    this.history.hide(resolved.partIds, `Hide ${resolved.targetLabel}`);
  }

  private handleContextAction(clientX: number, clientY: number): void {
    if (!this.sceneManager || !this.hierarchy) return;
    const mesh = this.sceneManager.pickMeshAt(clientX, clientY);
    if (mesh) {
      const partId = this.hierarchy.meshToPartId.get(mesh);
      if (partId) this.selectPartById(partId);
    }

    const target = this.getActiveSelectionTarget();
    if (!target) {
      showToast('Tap a part first');
      return;
    }

    const allTranslucent = target.partIds.every((id) => this.history.translucentIds.has(id));
    this.contextMenu.show(
      clientX,
      clientY,
      {
        label: target.targetLabel,
        id: target.targetId,
        levelLabel: this.selectionLevel,
        isTranslucent: allTranslucent,
        hasHiddenOrIsolated: this.history.hiddenCount > 0 || this.history.isolatedIds !== null,
      },
      {
        onHide: () => this.hideSelection(),
        onIsolate: () => this.isolateSelection(),
        onToggleTranslucent: () => {
          this.history.toggleTranslucent(target.partIds, `Translucent ${target.targetLabel}`);
        },
        onFocus: () => this.focusSelected(),
        onRestore: () => this.history.restoreAll(),
        onReportIssue: () => this.openFeedbackModal(),
        onClose: () => {},
      }
    );
  }

  private hideSelection(): void {
    const target = this.getActiveSelectionTarget();
    if (target) this.history.hide(target.partIds, `Hide ${target.targetLabel}`);
  }

  private isolateSelection(): void {
    const target = this.getActiveSelectionTarget();
    if (!target) return;
    this.history.isolate(target.partIds, `Isolate ${target.targetLabel}`);
    this.focusSelected();
  }

  private focusSelected(): void {
    if (!this.sceneManager || !this.hierarchy) return;
    const target = this.getActiveSelectionTarget();
    if (!target) {
      this.sceneManager.fitToView(true);
      return;
    }
    const meshes: THREE.Mesh[] = [];
    for (const id of target.partIds) {
      const p = this.hierarchy.parts.get(id);
      if (p) meshes.push(...p.meshes);
    }
    this.sceneManager.focusOnMeshes(meshes, true);
  }

  private resetEntireScene(): void {
    this.selectedAnchorPartId = null;
    this.sectionOpen = false;
    this.presetView = 'iso';
    this.visualManager.setSelection([]);
    this.setVizMode('solid');
    if (this.sceneManager) {
      this.setSection('none');
      this.sceneManager.stopAnimation();
      this.activeClipName = null;
      this.activeClipPlaying = false;
      this.activeClipTime = 0;
      this.sceneManager.setProjection('perspective');
      this.sceneManager.applyPresetView('iso', true);
    }
    this.history.reset();
    this.syncChrome();
    showToast('View reset');
  }

  private setVizMode(mode: VisualizationMode): void {
    this.vizMode = mode;
    this.visualManager.setVisualizationMode(mode);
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

  private openSection(): void {
    if (!this.sceneManager) return;
    this.sectionOpen = true;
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
    const info = this.sceneManager.selectClip(motion.clip, motion.reversed);
    if (!info) return;
    this.activeClipName = motion.clip;
    this.activeClipReversed = motion.reversed;
    this.activeClipDuration = info.duration;
    this.activeClipTime = motion.reversed ? info.duration : 0;
    this.activeClipPlaying = play;
    this.sceneManager.setAnimationPlaying(play);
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

  private syncScrubber(): void {
    const slider = this.host.querySelector<HTMLInputElement>('[data-scrub]');
    if (!slider || slider.matches(':active')) return;
    const progress = this.activeClipName
      ? clipProgress(this.activeClipTime, this.activeClipDuration, this.activeClipReversed)
      : 0;
    slider.value = String(Math.round(progress * 1000));
  }

  private act(action: string, id = ''): void {
    switch (action) {
      case 'share':
        this.openShare();
        break;
      case 'play':
        this.togglePlay();
        break;
      case 'motion':
        this.selectMotion(id, true);
        break;
      case 'viz':
        this.setVizMode(id as VisualizationMode);
        break;
      case 'xray':
        this.setVizMode(this.vizMode === 'xray' ? 'solid' : 'xray');
        break;
      case 'parts':
        this.partsOpen = !this.partsOpen;
        if (!this.wide.matches) this.sectionOpen = false;
        this.syncChrome();
        break;
      case 'views':
        if (this.wide.matches) this.openCamera();
        else this.openView();
        break;
      case 'more':
        this.openView();
        break;
      case 'report':
        this.openFeedbackModal();
        break;
      case 'section':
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
      case 'level':
        this.listLevel = id as SelectionLevel;
        this.selectionLevel = this.listLevel;
        if (this.selectedAnchorPartId) this.selectPartById(this.selectedAnchorPartId);
        else this.syncChrome();
        break;
      case 'pick':
        this.pickGroup(id);
        break;
      case 'vis':
        this.toggleGroup(id);
        break;
      case 'close-part':
        this.selectPartById(null);
        break;
      case 'hide':
        this.hideSelection();
        break;
      case 'isolate':
        this.isolateSelection();
        break;
      case 'focus':
        this.focusSelected();
        break;
      case 'undo':
        this.history.undo();
        break;
      case 'redo':
        this.history.redo();
        break;
      case 'show-all':
        this.history.restoreAll();
        break;
    }
  }

  private bindChrome(): void {
    // Listeners sit on the viewer root, which goes away with the viewer.
    this.root.addEventListener('click', (event) => {
      const button = (event.target as HTMLElement).closest<HTMLButtonElement>('[data-act]');
      if (button && !button.disabled) this.act(button.dataset.act!, button.dataset.id);
    });
    this.root.addEventListener('input', (event) => {
      const input = event.target as HTMLInputElement;
      if (input.matches('[data-scrub]')) {
        this.scrub(Number(input.value) / 1000);
      } else if (input.matches('[data-section-pos]')) {
        this.setSection(this.sceneManager?.currentSectionState.axis ?? 'none', Number(input.value));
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
      if (document.querySelector('.sheet-backdrop, .modal-backdrop')) return;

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
        this.contextMenu.hide();
        if (this.selectedAnchorPartId) this.selectPartById(null);
        return;
      }
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key.toLowerCase() === 'f') {
        e.preventDefault();
        this.focusSelected();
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
    const left = this.root.querySelector<HTMLElement>('[data-left]')!;
    const right = this.root.querySelector<HTMLElement>('[data-right]')!;
    const bottom = this.root.querySelector<HTMLElement>('[data-bottom]')!;
    const selected = this.getActiveSelectionTarget() !== null;

    if (wide) {
      this.showPanel(left, this.partsOpen ? 'parts' : null);
      this.showPanel(right, this.sectionOpen ? 'section' : selected ? 'part' : null);
      this.renderDock(bottom);
    } else {
      this.showPanel(left, null);
      this.showPanel(right, null);
      const panel: Panel | null = this.sectionOpen
        ? 'section'
        : this.partsOpen
          ? 'parts'
          : selected
            ? 'part'
            : null;
      if (panel) this.renderPanel(bottom, panel);
      else this.renderDock(bottom);
    }
    this.renderNotice();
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
    else if (panel === 'part') this.renderPartPanel(container);
    else this.renderSectionPanel(container);
  }

  private renderDock(container: HTMLElement): void {
    if (container.dataset.panel !== 'dock') {
      container.dataset.panel = 'dock';
      const motion = this.motions.length
        ? `
        <div class="v-motion">
          <div class="v-segmented" role="group" aria-label="Motion">
            ${this.motions.map((m) => `<button data-act="motion" data-id="${m.role}">${m.label}</button>`).join('')}
          </div>
          <div class="v-scrub">
            <button class="icon-link" data-act="play"></button>
            <input type="range" data-scrub="1" min="0" max="1000" value="0" aria-label="Position in the motion" />
          </div>
        </div>`
        : '';
      container.innerHTML = `
        <div class="v-dock">
          ${motion}
          <div class="v-tools">
            <button data-act="parts">${icons.layers(22)}<span>Parts</span></button>
            <button data-act="xray">${icons.eye(22)}<span>X-ray</span></button>
            <button data-act="views">${icons.cube(22)}<span>Views</span></button>
            <button data-act="report">${icons.flag(22)}<span>Report</span></button>
          </div>
          <div class="v-desk-tools">
            <div class="v-segmented" role="group" aria-label="Display">
              ${VIZ_MODES.map((m) => `<button data-act="viz" data-id="${m.id}">${m.label}</button>`).join('')}
            </div>
            <button class="v-tool" data-act="parts">${icons.layers(18)} Parts</button>
            <button class="v-tool" data-act="views">${icons.cube(18)} Views</button>
            <button class="v-tool" data-act="section">${icons.scissors(18)} Section</button>
            <button class="v-tool" data-act="reset">${icons.reset(18)} Reset</button>
            <button class="v-tool" data-act="more">${icons.sliders(18)} More</button>
          </div>
        </div>
      `;
    }

    const press = (selector: string, on: boolean) =>
      container.querySelectorAll(selector).forEach((b) => b.setAttribute('aria-pressed', String(on)));
    for (const motion of this.motions) {
      const chosen = this.activeClipName
        ? this.activeClipName === motion.clip && this.activeClipReversed === motion.reversed
        : motion === this.motions[0];
      press(`[data-act="motion"][data-id="${motion.role}"]`, chosen);
    }
    const play = container.querySelector('[data-act="play"]');
    if (play) {
      play.innerHTML = this.activeClipPlaying ? icons.pause(22) : icons.play(22);
      play.setAttribute('aria-label', this.activeClipPlaying ? 'Pause' : 'Play');
    }
    for (const mode of VIZ_MODES) press(`[data-act="viz"][data-id="${mode.id}"]`, this.vizMode === mode.id);
    press('[data-act="xray"]', this.vizMode === 'xray');
    press('.v-desk-tools [data-act="parts"]', this.partsOpen);
    press('[data-act="section"]', this.sectionOpen);
    this.syncScrubber();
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
    if (this.listLevel === 'subassembly') {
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
    return Array.from(hierarchy.parts.values(), (part) => ({
      key: part.id,
      label: part.label,
      note: part.subassemblyLabel === 'General' ? part.systemLabel : part.subassemblyLabel,
      ids: [part.id],
    }));
  }

  private renderPartsPanel(container: HTMLElement): void {
    if (container.dataset.panel !== 'parts') {
      container.dataset.panel = 'parts';
      container.innerHTML = `
        <div class="v-panel v-panel-parts">
          <div class="v-panel-head">
            <h2>Parts</h2>
            <button class="icon-link" data-act="parts" aria-label="Close parts">${icons.close(20)}</button>
          </div>
          <label class="v-search">
            ${icons.search(18)}
            <input type="search" data-search="1" aria-label="Search parts" />
          </label>
          <div class="v-segmented" role="group" aria-label="Group parts by">
            ${LEVELS.map((l) => `<button data-act="level" data-id="${l.id}">${l.label}</button>`).join('')}
          </div>
          <div class="v-panel-scroll"><ul class="v-list"></ul></div>
        </div>
      `;
      container.querySelector<HTMLInputElement>('[data-search]')!.value = this.partSearch;
    }

    container.querySelector<HTMLInputElement>('[data-search]')!.placeholder = this.hierarchy
      ? `Search ${this.hierarchy.parts.size.toLocaleString()} parts`
      : 'Loading parts…';
    container
      .querySelectorAll<HTMLButtonElement>('[data-act="level"]')
      .forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.id === this.listLevel)));

    const query = this.partSearch.trim().toLowerCase();
    const matches = (group: PartGroup) =>
      !query ||
      group.label.toLowerCase().includes(query) ||
      group.ids.some((id) => {
        const part = this.hierarchy!.parts.get(id);
        return [id, part?.label, part?.partNumber].some((text) => text?.toLowerCase().includes(query));
      });
    const selected = new Set(this.getActiveSelectionTarget()?.partIds ?? []);
    const rows = this.partGroups()
      .filter(matches)
      .map((group) => {
        const hidden = group.ids.every((id) => this.history.hiddenIds.has(id));
        const count = group.ids.length === 1 ? '1 part' : `${group.ids.length} parts`;
        const note = [this.listLevel === 'part' ? '' : count, group.note, hidden ? 'hidden' : '']
          .filter(Boolean)
          .join(' · ');
        const isSelected = selected.size > 0 && group.ids.every((id) => selected.has(id));
        return `
          <li class="v-row ${hidden ? 'is-hidden' : ''} ${isSelected ? 'is-selected' : ''}">
            <button class="v-row-main" data-act="pick" data-id="${escapeHtml(group.key)}">
              <span>${escapeHtml(group.label)}</span><small>${escapeHtml(note)}</small>
            </button>
            <button class="icon-link" data-act="vis" data-id="${escapeHtml(group.key)}" aria-label="${hidden ? 'Show' : 'Hide'} ${escapeHtml(group.label)}">
              ${hidden ? icons.eyeOff(20) : icons.eye(20)}
            </button>
          </li>`;
      });

    const scroller = container.querySelector<HTMLElement>('.v-panel-scroll')!;
    const scrollTop = scroller.scrollTop;
    container.querySelector('.v-list')!.innerHTML =
      rows.join('') || (this.hierarchy ? '<li class="empty-note">No parts match.</li>' : '');
    scroller.scrollTop = scrollTop;
  }

  private pickGroup(key: string): void {
    const group = this.partGroups().find((g) => g.key === key);
    if (!group) return;
    if (group.ids.every((id) => this.history.hiddenIds.has(id))) {
      this.history.restore(group.ids, `Show ${group.label}`);
    }
    this.selectionLevel = this.listLevel;
    if (!this.wide.matches) this.partsOpen = false;
    this.selectPartById(group.ids[0]);
    this.focusSelected();
  }

  private toggleGroup(key: string): void {
    const group = this.partGroups().find((g) => g.key === key);
    if (!group) return;
    if (group.ids.every((id) => this.history.hiddenIds.has(id))) {
      this.history.restore(group.ids, `Show ${group.label}`);
    } else {
      this.history.hide(group.ids, `Hide ${group.label}`);
    }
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

    container.innerHTML = `
      <div class="v-panel">
        <div class="v-panel-head">
          <h2>${escapeHtml(target.targetLabel)}</h2>
          <button class="icon-link" data-act="close-part" aria-label="Close">${icons.close(20)}</button>
        </div>
        <div class="v-panel-scroll">
          <dl class="record">${rows.join('')}</dl>
          <div class="v-part-actions">
            <button class="v-tool" data-act="hide">${icons.eyeOff(18)} Hide</button>
            <button class="v-tool" data-act="isolate">${icons.isolate(18)} Isolate</button>
            <button class="v-tool" data-act="focus">${icons.focus(18)} Focus</button>
          </div>
          ${found ? `<a class="button-primary" href="${catalogueHash}">Show in parts catalogue</a>` : ''}
          <button class="text-button sheet-center" data-act="report">Report an issue</button>
        </div>
      </div>
    `;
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
    const hidden = this.history.hiddenCount;
    const translucent = this.history.translucentIds.size;
    const isolated = this.history.isolatedIds?.size ?? 0;
    const changed = hidden + translucent + isolated > 0;
    const cut =
      !this.sectionOpen && (this.sceneManager?.currentSectionState.axis ?? 'none') !== 'none';

    if (changed || this.history.canUndo || this.history.canRedo) {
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
        <button class="text-button" data-act="show-all" ${changed ? '' : 'disabled'}>Show all</button>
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
    if (!svg || !camera) return;
    const forward = new THREE.Vector3(...camera.target).sub(new THREE.Vector3(...camera.pos)).normalize();
    const right = new THREE.Vector3().crossVectors(forward, new THREE.Vector3(0, 1, 0)).normalize();
    const up = new THREE.Vector3().crossVectors(right, forward);
    svg.innerHTML = AXES.map(([label, axis]) => {
      const x = 30 + axis.dot(right) * 20;
      const y = 36 - axis.dot(up) * 20;
      const anchor = x < 28 ? 'end' : 'start';
      const dx = x < 28 ? -4 : 4;
      return `<line x1="30" y1="36" x2="${x.toFixed(1)}" y2="${y.toFixed(1)}"/><circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="1.8"/><text x="${(x + dx).toFixed(1)}" y="${(y + 3).toFixed(1)}" text-anchor="${anchor}">${label}</text>`;
    }).join('');
  }

  private openView(): void {
    const target = this.getActiveSelectionTarget();
    openViewSheet({
      viz: this.vizMode,
      cameraLabel: CAMERA_VIEWS.find((v) => v.id === this.presetView)?.label ?? 'Custom',
      sectionOn: (this.sceneManager?.currentSectionState.axis ?? 'none') !== 'none',
      isolated: this.history.isolatedIds !== null,
      canIsolate: target !== null,
      canFullscreen: this.wide.matches && document.fullscreenEnabled,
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
      onFullscreen: () => {
        if (document.fullscreenElement) void document.exitFullscreen?.();
        else this.root.requestFullscreen?.().catch(() => {});
      },
    });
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
      url: buildShareableUrl(state, window.location.href),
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

  private openFeedbackModal(): void {
    const state = this.captureCurrentSceneState();
    const shareUrl = buildShareableUrl(state, window.location.href);
    const target = this.getActiveSelectionTarget();

    const backdrop = document.createElement('div');
    backdrop.className = 'modal-backdrop';
    backdrop.innerHTML = `
      <div class="modal-card" role="dialog" aria-modal="true" aria-label="Report observation or design issue">
        <div class="modal-head">
          <h3>Report Observation / Propose Improvement</h3>
          <button class="icon-btn" data-close="1">${icons.close(18)}</button>
        </div>
        <p style="margin:0 0 12px; font-size:0.81rem; color:var(--text-secondary);">
          Automatically captures model <strong>${escapeHtml(this.entry.id)}</strong> (<code>${escapeHtml(this.entry.revision)}</code>),
          ${target ? `component <strong>${escapeHtml(target.targetLabel)}</strong>, ` : ''}and your exact shareable 3D perspective. No login or API token is stored in the browser.
        </p>
        <div class="form-field">
          <label for="fb-cat">Contribution Category</label>
          <select id="fb-cat" data-fb-cat="1">
            ${FEEDBACK_CATEGORIES.map((c) => `<option value="${escapeHtml(c)}">${escapeHtml(c)}</option>`).join('')}
          </select>
        </div>
        <div class="form-field">
          <label for="fb-desc">Observation / Engineering Description</label>
          <textarea id="fb-desc" data-fb-desc="1" placeholder="Describe the geometry discrepancy, missing hardware, routing conflict, or suggested improvement…"></textarea>
        </div>
        <div class="form-field">
          <label for="fb-ref">Supporting Reference (Optional — IPC figure, manual page, photo)</label>
          <input id="fb-ref" type="text" data-fb-ref="1" placeholder="e.g., Cessna P696-12 Fig. 68C, Lycoming PC-O-320-D2J p. 3-4" />
        </div>
        <div style="display:flex; gap:8px; justify-content:flex-end; flex-wrap:wrap;">
          <button class="btn btn-sm" data-fb-shot="1">${icons.camera(14)} Save Screenshot</button>
          <button class="btn btn-sm" data-fb-md="1">Download Report (.md)</button>
          <button class="btn btn-sm" data-fb-json="1">Download JSON</button>
          <button class="btn btn-primary btn-sm" data-fb-gh="1">Open GitHub Issue Draft ${icons.externalLink(13)}</button>
        </div>
      </div>
    `;

    const buildReport = () =>
      createFeedbackReport({
        repository: this.registry.repository,
        entry: this.entry,
        category: (backdrop.querySelector<HTMLSelectElement>('[data-fb-cat]')?.value as FeedbackCategory) ?? 'Geometry inaccuracies',
        description: backdrop.querySelector<HTMLTextAreaElement>('[data-fb-desc]')?.value ?? '',
        referenceEvidence: backdrop.querySelector<HTMLInputElement>('[data-fb-ref]')?.value ?? '',
        selectedComponentId: target?.targetId ?? null,
        selectedComponentLabel: target?.targetLabel ?? null,
        shareableUrl: shareUrl,
        sceneState: state,
      });

    backdrop.addEventListener('click', (e) => {
      if (e.target === backdrop || (e.target as HTMLElement).closest('[data-close]')) {
        backdrop.remove();
      }
    });
    backdrop.querySelector('[data-fb-shot]')?.addEventListener('click', () => this.takeScreenshot());
    backdrop.querySelector('[data-fb-md]')?.addEventListener('click', () => {
      const report = buildReport();
      triggerFileDownload(
        `medis-feedback-${this.entry.id}.md`,
        formatFeedbackMarkdown(report),
        'text/markdown'
      );
      showToast('Downloaded Markdown feedback report');
    });
    backdrop.querySelector('[data-fb-json]')?.addEventListener('click', () => {
      const report = buildReport();
      triggerFileDownload(
        `medis-feedback-${this.entry.id}.json`,
        JSON.stringify(report, null, 2),
        'application/json'
      );
      showToast('Downloaded JSON feedback report');
    });
    backdrop.querySelector('[data-fb-gh]')?.addEventListener('click', () => {
      const report = buildReport();
      const issueUrl = buildGitHubIssueDraftUrl(report);
      window.open(issueUrl, '_blank', 'noopener');
    });

    document.body.appendChild(backdrop);
  }
}
