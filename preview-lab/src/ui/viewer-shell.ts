import * as THREE from 'three';
import type { ModelRegistry, PreviewModelEntry } from '../types/registry.ts';
import type {
  SceneStateV1,
  SectionAxis,
  SelectionLevel,
  VisualizationMode,
} from '../types/scene-state.ts';
import type {
  AssetVariant,
  EngineeringHierarchy,
  FeedbackCategory,
  PerformanceDiagnostics,
  PresetViewId,
  QualityTier,
} from '../types/viewer.ts';
import {
  detectDefaultAssetVariant,
  ModelAssetLoader,
  selectModelAssetSource,
} from '../assets/model-loader.ts';
import { clearAssetCache } from '../assets/asset-cache.ts';
import { SceneManager } from '../scene/scene-manager.ts';
import { attachCanvasGestures } from '../interaction/gesture-controller.ts';
import {
  buildEngineeringHierarchy,
  resolveSelectionTargetIds,
} from '../selection/hierarchy-resolver.ts';
import { SelectionVisualManager } from '../selection/selection-manager.ts';
import { VisibilityHistory } from '../history/visibility-history.ts';
import { buildShareableUrl } from '../state/scene-serializer.ts';
import {
  buildGitHubIssueDraftUrl,
  createFeedbackReport,
  FEEDBACK_CATEGORIES,
  formatFeedbackMarkdown,
  triggerDataUrlDownload,
  triggerFileDownload,
} from '../feedback/feedback-reporter.ts';
import { ComponentContextMenu } from './context-menu.ts';
import { shouldAutoShowGestureGuide, showGestureGuideModal } from './gesture-guide.ts';
import { icons } from './icons.ts';

type InspectorTab = 'inspect' | 'parts' | 'history' | 'view' | 'stats';

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function formatMb(bytes: number): string {
  return `${(bytes / 1048576).toFixed(2)} MB`;
}

export class ViewerShell {
  private readonly host: HTMLElement;
  private readonly registry: ModelRegistry;
  private readonly entry: PreviewModelEntry;
  private readonly initialState: SceneStateV1 | null;
  private readonly onNavigateLibrary: () => void;
  private readonly onNavigatePipeline: () => void;
  private readonly onSwitchModel: (modelId: string) => void;

  private readonly loader = new ModelAssetLoader();
  private readonly history = new VisibilityHistory();
  private readonly visualManager = new SelectionVisualManager();
  private readonly contextMenu = new ComponentContextMenu();

  private sceneManager: SceneManager | null = null;
  private disposeGestures: (() => void) | null = null;
  private hierarchy: EngineeringHierarchy | null = null;

  private selectedAnchorPartId: string | null = null;
  private selectionLevel: SelectionLevel = 'part';
  private vizMode: VisualizationMode = 'solid';
  private darkCanvas = false;
  private drawerOpen = window.innerWidth > 900;
  private activeTab: InspectorTab = 'inspect';
  private partSearch = '';

  private activeClipName: string | null = null;
  private activeClipDuration = 0;
  private activeClipTime = 0;
  private activeClipPlaying = false;
  private activeClipReversed = false;

  private assetVariant: AssetVariant = 'hd';
  private diagnostics: PerformanceDiagnostics | null = null;
  private toastTimer: number | null = null;
  private disposed = false;

  private keyHandler: ((e: KeyboardEvent) => void) | null = null;

  constructor(params: {
    host: HTMLElement;
    registry: ModelRegistry;
    entry: PreviewModelEntry;
    initialState: SceneStateV1 | null;
    onNavigateLibrary: () => void;
    onNavigatePipeline: () => void;
    onSwitchModel: (modelId: string) => void;
  }) {
    this.host = params.host;
    this.registry = params.registry;
    this.entry = params.entry;
    this.initialState = params.initialState;
    this.onNavigateLibrary = params.onNavigateLibrary;
    this.onNavigatePipeline = params.onNavigatePipeline;
    this.onSwitchModel = params.onSwitchModel;
    this.assetVariant = detectDefaultAssetVariant(params.entry);
  }

  async mount(): Promise<void> {
    document.body.classList.add('viewer-locked');
    this.renderShellSkeleton();

    const canvasHost = this.host.querySelector<HTMLElement>('[data-canvas-host]')!;
    this.sceneManager = new SceneManager({
      container: canvasHost,
      onDiagnostics: (diag) => {
        this.diagnostics = diag;
        if (this.activeTab === 'stats') {
          this.renderInspectorBody();
        }
      },
      onQualityAutoDowngraded: (from, to, avgFrameMs) => {
        this.showToast(`Auto-switched to ${to.toUpperCase()} quality from ${from.toUpperCase()} (${avgFrameMs} ms/frame)`);
        this.syncChrome();
      },
      onAnimationTime: (time, duration) => {
        this.activeClipTime = time;
        this.activeClipDuration = duration;
        const slider = this.host.querySelector<HTMLInputElement>('[data-anim-slider]');
        const label = this.host.querySelector<HTMLElement>('[data-anim-time]');
        if (slider && duration > 0) {
          slider.value = String(time);
        }
        if (label) {
          label.textContent = `${time.toFixed(1)}s / ${duration.toFixed(1)}s`;
        }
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
          this.showToast('Undo latest hide (triple-tap shortcut)');
        }
      },
      onContextAction: (pt) => this.handleContextAction(pt.clientX, pt.clientY),
    });
    this.disposeGestures = gestures.dispose;

    this.bindStaticButtons();
    this.bindKeyboardShortcuts();

    await this.loadActiveModel();

    if (!this.disposed && shouldAutoShowGestureGuide()) {
      showGestureGuideModal();
    }
  }

  dispose(): void {
    this.disposed = true;
    document.body.classList.remove('viewer-locked');
    this.loader.abortPending();
    this.contextMenu.hide();
    if (this.keyHandler) {
      window.removeEventListener('keydown', this.keyHandler);
      this.keyHandler = null;
    }
    if (this.toastTimer !== null) {
      window.clearTimeout(this.toastTimer);
      this.toastTimer = null;
    }
    this.disposeGestures?.();
    this.visualManager.dispose();
    this.sceneManager?.dispose();
    this.sceneManager = null;
    this.hierarchy = null;
    delete (window as unknown as Record<string, unknown>).__MEDIS_LAB__;
    this.host.innerHTML = '';
  }

  private renderShellSkeleton(): void {
    const modelOptions = this.registry.models
      .map(
        (m) =>
          `<option value="${escapeHtml(m.id)}" ${m.id === this.entry.id ? 'selected' : ''}>${escapeHtml(m.name)} (${escapeHtml(m.status)})</option>`
      )
      .join('');

    const { source: initialAssetSource, resolvedVariant: initialVariant } = selectModelAssetSource(
      this.entry,
      this.assetVariant
    );
    const hasMobileLod = Boolean(this.entry.assetMobile);

    this.host.innerHTML = `
      <div class="viewer-root">
        <div class="viewer-canvas-host" data-canvas-host="1"></div>

        <header class="viewer-topbar">
          <div class="glass-bar">
            <button class="icon-btn" data-btn="back" title="Back to Model Library" aria-label="Back to Model Library">
              ${icons.arrowLeft(18)}
            </button>
            <div class="viewer-model-title">
              <div class="viewer-model-name">${escapeHtml(this.entry.name)}</div>
              <div class="viewer-model-sub">
                <span>${escapeHtml(this.entry.revision)}</span>
                <span class="hide-mobile">· ${escapeHtml(this.entry.status)}</span>
              </div>
            </div>
            <select
              data-model-switch="1"
              aria-label="Switch 3D model"
              class="hide-mobile"
              style="border:1px solid var(--border); border-radius:8px; padding:4px 8px; font-size:0.76rem; background:var(--bg-surface); color:var(--text-primary); max-width:190px;"
            >
              ${modelOptions}
            </select>
          </div>

          <div class="glass-bar">
            ${
              hasMobileLod
                ? `<button
                    class="icon-btn ${initialVariant === 'lite' ? 'active' : ''}"
                    data-btn="lod-toggle"
                    title="Switch between Mobile Lite LOD and Full HD geometry"
                    style="font-family:var(--font-mono); font-size:0.74rem; padding:0 8px;"
                  >
                    ${initialVariant === 'lite' ? 'Lite' : 'HD'}
                  </button>`
                : ''
            }
            <button class="icon-btn" data-btn="undo" title="Undo visibility change (Ctrl+Z)" disabled>
              ${icons.undo(17)}<span class="hide-mobile">Undo</span>
            </button>
            <button class="icon-btn hide-mobile" data-btn="redo" title="Redo visibility change (Ctrl+Y)" disabled>
              ${icons.redo(17)}
            </button>
            <button class="icon-btn" data-btn="restore-all" title="Restore all hidden components" disabled>
              ${icons.eye(17)}<span class="hide-mobile">Restore</span>
            </button>
            <span class="bar-divider hide-mobile"></span>
            <button class="icon-btn" data-btn="share" title="Copy shareable scene URL">
              ${icons.share(17)}
            </button>
            <button class="icon-btn hide-mobile" data-btn="screenshot" title="Capture PNG screenshot">
              ${icons.camera(17)}
            </button>
            <button class="icon-btn" data-btn="feedback" title="Report observation or design issue">
              ${icons.flag(17)}
            </button>
            <button class="icon-btn hide-mobile" data-btn="guide" title="Navigation & gesture guide">
              ${icons.help(17)}
            </button>
            <button class="icon-btn ${this.drawerOpen ? 'active' : ''}" data-btn="drawer" title="Toggle inspector panel">
              ${icons.panelRight(17)}
            </button>
          </div>
        </header>

        <div class="viewer-status-strip" data-status-strip="1"></div>

        <div class="viewer-bottom-dock">
          <div class="glass-bar" style="flex-wrap:nowrap;">
            <div class="segmented" role="group" aria-label="Selection granularity" data-level-group="1">
              <button data-level="part" class="active" title="Select individual part">Part</button>
              <button data-level="subassembly" title="Select subassembly group">Subassy</button>
              <button data-level="system" title="Select top-level engineering system">System</button>
            </div>
            <span class="bar-divider"></span>
            <div class="segmented" role="group" aria-label="Visualisation mode" data-viz-group="1">
              <button data-viz="solid" class="active" title="Solid shaded view">Solid</button>
              <button data-viz="xray" title="Translucent X-ray view">X-Ray</button>
              <button data-viz="wireframe" title="Wireframe mesh view">Wire</button>
            </div>
            <span class="bar-divider"></span>
            <button class="icon-btn" data-btn="fit" title="Fit entire model to view">${icons.focus(17)}</button>
            <button class="icon-btn hide-mobile" data-btn="proj" title="Toggle Perspective / Orthographic projection">Persp</button>
            <button class="icon-btn hide-mobile" data-btn="theme" title="Toggle neutral light / dark backdrop">${icons.sunMoon(17)}</button>
            <button class="icon-btn hide-mobile" data-btn="fullscreen" title="Fullscreen mode">${icons.fullscreen(17)}</button>
            <button class="icon-btn" data-btn="reset" title="Reset entire scene">${icons.reset(17)}</button>
          </div>
        </div>

        <aside class="inspector-drawer ${this.drawerOpen ? '' : 'collapsed'}" data-drawer="1" aria-label="Engineering inspector">
          <div class="inspector-tabs" role="tablist">
            <button class="inspector-tab active" data-tab="inspect">Inspect</button>
            <button class="inspector-tab" data-tab="parts">Parts</button>
            <button class="inspector-tab" data-tab="history">Hidden</button>
            <button class="inspector-tab" data-tab="view">View</button>
            <button class="inspector-tab" data-tab="stats">Stats</button>
          </div>
          <div class="inspector-body" data-inspector-body="1"></div>
        </aside>

        <div class="mobile-sheet" data-mobile-sheet="1" style="display:none;"></div>

        <div class="loading-overlay" data-loading-overlay="1">
          <div class="loading-card">
            <div style="font-weight:700; font-size:0.98rem;">${escapeHtml(this.entry.name)}</div>
            <div style="font-size:0.77rem; color:var(--text-muted); font-family:var(--font-mono); margin-top:2px;" data-loading-sub="1">
              ${escapeHtml(this.entry.designation)} · ${formatMb(initialAssetSource.transferBytes)} (${initialVariant === 'lite' ? 'Mobile Lite' : 'HD'})
            </div>
            <div class="loading-bar-bg">
              <div class="loading-bar-fill" data-loading-fill="1" style="width:6%;"></div>
            </div>
            <div style="font-size:0.8rem; color:var(--text-secondary);" data-loading-msg="1">Initializing loader…</div>
          </div>
        </div>
      </div>
    `;
  }

  private async switchAssetVariant(nextVariant: AssetVariant): Promise<void> {
    if (!this.entry.assetMobile || this.assetVariant === nextVariant) return;
    const preserved = this.hierarchy ? this.captureCurrentSceneState() : null;
    const previousVariant = this.assetVariant;
    this.assetVariant = nextVariant;
    // Keep the model that is already shown if the other variant fails to load (PR #25 review).
    const outcome = await this.loadActiveModel(preserved, { keepCurrentOnError: true });
    if (outcome !== 'loaded') {
      this.assetVariant = previousVariant;
      if (!this.disposed) {
        this.syncChrome();
        if (outcome === 'failed') {
          this.showToast(
            `Could not load ${nextVariant === 'lite' ? 'Mobile Lite' : 'HD'} geometry; kept ${previousVariant === 'lite' ? 'Mobile Lite' : 'HD'}`
          );
        }
      }
      return;
    }
    if (!this.disposed) {
      this.showToast(
        nextVariant === 'lite'
          ? 'Switched to Mobile Lite LOD'
          : 'Loaded Full HD geometry'
      );
    }
  }

  private async loadActiveModel(
    restoreState: SceneStateV1 | null = this.initialState,
    opts: { keepCurrentOnError?: boolean } = {}
  ): Promise<'loaded' | 'aborted' | 'failed'> {
    const overlay = this.host.querySelector<HTMLElement>('[data-loading-overlay]');
    const fill = this.host.querySelector<HTMLElement>('[data-loading-fill]');
    const msg = this.host.querySelector<HTMLElement>('[data-loading-msg]');
    const sub = this.host.querySelector<HTMLElement>('[data-loading-sub]');

    const { source: activeAssetSource, resolvedVariant } = selectModelAssetSource(
      this.entry,
      this.assetVariant
    );
    this.assetVariant = resolvedVariant;
    if (overlay) overlay.style.display = 'flex';
    if (fill) fill.style.width = '6%';
    if (sub) {
      sub.textContent = `${this.entry.designation} · ${formatMb(activeAssetSource.transferBytes)} (${resolvedVariant === 'lite' ? 'Mobile Lite' : 'HD'})`;
    }

    try {
      const bundle = await this.loader.loadModel(
        this.entry,
        this.registry,
        (p) => {
          if (fill) fill.style.width = `${p.percent}%`;
          if (msg) msg.textContent = p.message;
        },
        { variant: this.assetVariant }
      );
      if (this.disposed || !this.sceneManager) return 'aborted';

      this.assetVariant = bundle.assetVariant;
      this.hierarchy = buildEngineeringHierarchy(bundle.gltf.scene, bundle.contract);
      const batcher = this.sceneManager.setModel(
        bundle.gltf.scene,
        bundle.gltf.animations,
        this.hierarchy,
        {
          transferBytes: bundle.transferBytes,
          decodedBytes: bundle.decodedBytes,
          loadTimeMs: bundle.loadTimeMs,
          fromCache: bundle.fromCache,
          assetVariant: bundle.assetVariant,
        },
        this.entry.defaultView
      );
      this.visualManager.attachHierarchy(this.hierarchy, batcher);
      this.sceneManager.requestRender();

      // Hydrate shareable URL scene state or preserved LOD-switch state if present.
      if (restoreState) {
        this.applySceneState(restoreState);
      }

      this.diagnostics = this.sceneManager.getDiagnostics();
      if (overlay) overlay.style.display = 'none';
      this.syncChrome();
      (window as unknown as Record<string, unknown>).__MEDIS_LAB__ = {
        ready: true,
        modelId: this.entry.id,
        assetVariant: this.assetVariant,
        getDiagnostics: () => this.sceneManager?.getDiagnostics() ?? null,
        getPartsCount: () => this.hierarchy?.parts.size ?? 0,
        getSubassemblySummary: () =>
          this.hierarchy
            ? Array.from(this.hierarchy.subassemblies.values()).map((s) => ({
                id: s.id,
                label: s.label,
                count: s.partIds.length,
              }))
            : [],
        getHiddenCount: () => this.history.hiddenCount,
        getSelectedId: () => this.selectedAnchorPartId,
        captureCanvasPng: () => this.sceneManager?.captureScreenshot() ?? null,
        selectPartById: (id: string | null) => this.selectPartById(id),
        hidePartById: (id: string) => this.history.hide([id], `Hide ${id}`),
        restoreAll: () => this.history.restoreAll(),
        undo: () => this.history.undo(),
        setQualityTier: (tier: QualityTier) => {
          this.sceneManager?.setQualityTier(tier, true);
          this.syncChrome();
        },
        setAssetVariant: (variant: AssetVariant) => this.switchAssetVariant(variant),
        pickAtViewportFraction: (fx: number, fy: number) => {
          if (!this.sceneManager || !this.hierarchy) return null;
          const rect = this.sceneManager.canvas.getBoundingClientRect();
          const mesh = this.sceneManager.pickMeshAt(rect.left + rect.width * fx, rect.top + rect.height * fy);
          return mesh ? this.hierarchy.meshToPartId.get(mesh) ?? null : null;
        },
        setVizMode: (m: VisualizationMode) => {
          this.vizMode = m;
          this.visualManager.setVisualizationMode(m);
          this.sceneManager?.requestRender();
          this.syncChrome();
        },
        applyPreset: (p: PresetViewId) => this.sceneManager?.applyPresetView(p, false),
        getShareUrl: () => buildShareableUrl(this.captureCurrentSceneState(), window.location.href),
      };
      return 'loaded';
    } catch (err) {
      if (err instanceof DOMException && err.name === 'AbortError') return 'aborted';
      if (opts.keepCurrentOnError && this.hierarchy) {
        if (overlay) overlay.style.display = 'none';
        return 'failed';
      }
      const errMsg = err instanceof Error ? err.message : String(err);
      if (overlay) {
        overlay.innerHTML = `
          <div class="loading-card">
            <div style="font-weight:700; color:var(--danger); margin-bottom:6px;">Unable to load 3D model</div>
            <p style="font-size:0.82rem; color:var(--text-secondary); margin:0 0 12px; line-height:1.45;">
              ${escapeHtml(errMsg)}
            </p>
            <p style="font-size:0.76rem; color:var(--text-muted); margin:0 0 14px;">
              For local development, run <code>npm run fetch:assets</code> inside <code>preview-lab/</code> to fetch verified release GLBs.
            </p>
            <div style="display:flex; gap:8px; justify-content:flex-end;">
              <button class="btn btn-sm" data-err-back="1">Back to Library</button>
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
    return 'failed';
  }

  private applySceneState(state: SceneStateV1): void {
    if (!this.sceneManager || !this.hierarchy) return;

    if (state.selectionLevel) {
      this.selectionLevel = state.selectionLevel;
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
      this.selectPartById(state.selected, false);
    }

    if (state.section && state.section.axis !== 'none') {
      const planes = this.sceneManager.updateSectionPlane(state.section);
      this.visualManager.setClippingPlanes(planes);
    }

    if (state.camera) {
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
        this.visualManager.setAnimationMoving(true);
        this.sceneManager.seekAnimation(state.animation.time);
        this.sceneManager.setAnimationPlaying(this.activeClipPlaying);
      }
    }

    if (skippedCount > 0) {
      this.showToast(`Loaded shared view (${skippedCount} part ID(s) changed in this revision)`);
    } else if (state.camera || hidden.length > 0 || state.selected) {
      this.showToast('Restored shared engineering perspective');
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

  private getActiveSelectionTarget(): { targetId: string; targetLabel: string; partIds: string[] } | null {
    if (!this.hierarchy || !this.selectedAnchorPartId) return null;
    return resolveSelectionTargetIds(this.hierarchy, this.selectedAnchorPartId, this.selectionLevel);
  }

  private selectPartById(partId: string | null, announce = false): void {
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
    if (announce) {
      this.showToast(`Selected ${resolved.targetLabel}`);
    }
    this.syncChrome();
  }

  private handlePickSelect(clientX: number, clientY: number): void {
    this.contextMenu.hide();
    if (!this.sceneManager || !this.hierarchy) return;
    const mesh = this.sceneManager.pickMeshAt(clientX, clientY);
    if (!mesh) {
      this.selectPartById(null);
      return;
    }
    const partId = this.hierarchy.meshToPartId.get(mesh) ?? null;
    this.selectPartById(partId);
  }

  private handlePickHide(clientX: number, clientY: number): void {
    this.contextMenu.hide();
    if (!this.sceneManager || !this.hierarchy) return;
    const mesh = this.sceneManager.pickMeshAt(clientX, clientY);
    if (!mesh) return;
    const partId = this.hierarchy.meshToPartId.get(mesh);
    if (!partId) return;

    const resolved = resolveSelectionTargetIds(this.hierarchy, partId, this.selectionLevel);
    if (!resolved) return;

    this.history.hide(resolved.partIds, `Hide ${resolved.targetLabel}`);
    this.showToast(`Hidden: ${resolved.targetLabel} (Ctrl+Z or Undo to restore)`);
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
      this.showToast('Click or tap a component first for contextual actions');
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
        onHide: () => {
          this.history.hide(target.partIds, `Hide ${target.targetLabel}`);
          this.showToast(`Hidden: ${target.targetLabel}`);
        },
        onIsolate: () => {
          this.history.isolate(target.partIds, `Isolate ${target.targetLabel}`);
          this.focusSelected();
          this.showToast(`Isolated: ${target.targetLabel}`);
        },
        onToggleTranslucent: () => {
          this.history.toggleTranslucent(target.partIds, `Translucent ${target.targetLabel}`);
        },
        onFocus: () => this.focusSelected(),
        onRestore: () => {
          this.history.restoreAll();
          this.showToast('Restored all components');
        },
        onReportIssue: () => this.openFeedbackModal(),
        onClose: () => {},
      }
    );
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
    this.vizMode = 'solid';
    this.visualManager.setVisualizationMode('solid');
    this.visualManager.setSelection([]);
    this.visualManager.setAnimationMoving(false);
    if (this.sceneManager) {
      const planes = this.sceneManager.updateSectionPlane({ axis: 'none', position: 0, inverted: false });
      this.visualManager.setClippingPlanes(planes);
      this.sceneManager.stopAnimation();
      this.activeClipName = null;
      this.activeClipPlaying = false;
      this.sceneManager.setProjection('perspective');
      this.sceneManager.applyPresetView('iso', true);
    }
    this.history.reset();
    this.syncChrome();
    this.showToast('Scene reset to default view');
  }

  private bindStaticButtons(): void {
    this.host.querySelector('[data-btn="back"]')?.addEventListener('click', () => this.onNavigateLibrary());
    this.host.querySelector<HTMLSelectElement>('[data-model-switch]')?.addEventListener('change', (e) => {
      const nextId = (e.target as HTMLSelectElement).value;
      if (nextId && nextId !== this.entry.id) this.onSwitchModel(nextId);
    });
    this.host.querySelector('[data-btn="lod-toggle"]')?.addEventListener('click', () => {
      const next: AssetVariant = this.assetVariant === 'lite' ? 'hd' : 'lite';
      void this.switchAssetVariant(next);
    });

    this.host.querySelector('[data-btn="undo"]')?.addEventListener('click', () => {
      if (this.history.undo()) this.showToast('Undid visibility change');
    });
    this.host.querySelector('[data-btn="redo"]')?.addEventListener('click', () => {
      if (this.history.redo()) this.showToast('Redid visibility change');
    });
    this.host.querySelector('[data-btn="restore-all"]')?.addEventListener('click', () => {
      if (this.history.restoreAll()) this.showToast('Restored all components');
    });
    this.host.querySelector('[data-btn="share"]')?.addEventListener('click', () => this.openShareModal());
    this.host.querySelector('[data-btn="screenshot"]')?.addEventListener('click', () => this.takeScreenshot());
    this.host.querySelector('[data-btn="feedback"]')?.addEventListener('click', () => this.openFeedbackModal());
    this.host.querySelector('[data-btn="guide"]')?.addEventListener('click', () => showGestureGuideModal());
    this.host.querySelector('[data-btn="drawer"]')?.addEventListener('click', () => {
      this.drawerOpen = !this.drawerOpen;
      this.syncChrome();
    });
    this.host.querySelector('[data-btn="fit"]')?.addEventListener('click', () => {
      this.sceneManager?.fitToView(true);
    });
    this.host.querySelector('[data-btn="proj"]')?.addEventListener('click', () => {
      if (!this.sceneManager) return;
      const next = this.sceneManager.projectionMode === 'perspective' ? 'orthographic' : 'perspective';
      this.sceneManager.setProjection(next);
      this.syncChrome();
      this.showToast(`Projection: ${next}`);
    });
    this.host.querySelector('[data-btn="theme"]')?.addEventListener('click', () => {
      this.darkCanvas = !this.darkCanvas;
      this.sceneManager?.setBackgroundTheme(this.darkCanvas);
    });
    this.host.querySelector('[data-btn="fullscreen"]')?.addEventListener('click', () => {
      const root = this.host.querySelector('.viewer-root');
      if (!root) return;
      if (!document.fullscreenElement) {
        root.requestFullscreen?.().catch(() => {});
      } else {
        document.exitFullscreen?.().catch(() => {});
      }
    });
    this.host.querySelector('[data-btn="reset"]')?.addEventListener('click', () => this.resetEntireScene());

    // Selection granularity segmented control
    this.host.querySelectorAll<HTMLButtonElement>('[data-level]').forEach((btn) => {
      btn.addEventListener('click', () => {
        this.selectionLevel = (btn.dataset.level as SelectionLevel) ?? 'part';
        if (this.selectedAnchorPartId) {
          this.selectPartById(this.selectedAnchorPartId);
        } else {
          this.syncChrome();
        }
      });
    });

    // Visualization mode segmented control
    this.host.querySelectorAll<HTMLButtonElement>('[data-viz]').forEach((btn) => {
      btn.addEventListener('click', () => {
        this.vizMode = (btn.dataset.viz as VisualizationMode) ?? 'solid';
        this.visualManager.setVisualizationMode(this.vizMode);
        this.sceneManager?.requestRender();
        this.syncChrome();
      });
    });

    // Inspector tabs
    this.host.querySelectorAll<HTMLButtonElement>('[data-tab]').forEach((btn) => {
      btn.addEventListener('click', () => {
        this.activeTab = (btn.dataset.tab as InspectorTab) ?? 'inspect';
        this.syncChrome();
      });
    });
  }

  private bindKeyboardShortcuts(): void {
    this.keyHandler = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement | null)?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;

      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') {
        e.preventDefault();
        if (e.shiftKey) {
          if (this.history.redo()) this.showToast('Redid visibility change');
        } else if (this.history.undo()) {
          this.showToast('Undid visibility change');
        }
        return;
      }
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'y') {
        e.preventDefault();
        if (this.history.redo()) this.showToast('Redid visibility change');
        return;
      }
      if (e.key === 'Escape') {
        this.contextMenu.hide();
        if (this.selectedAnchorPartId) {
          this.selectPartById(null);
        }
        return;
      }
      if (e.key.toLowerCase() === 'f' && !e.ctrlKey && !e.metaKey && !e.altKey) {
        e.preventDefault();
        this.focusSelected();
        return;
      }
      if (e.key.toLowerCase() === 'h' && !e.ctrlKey && !e.metaKey) {
        const target = this.getActiveSelectionTarget();
        if (target) {
          this.history.hide(target.partIds, `Hide ${target.targetLabel}`);
          this.showToast(`Hidden: ${target.targetLabel}`);
        }
        return;
      }
      if (e.key.toLowerCase() === 'i' && !e.ctrlKey && !e.metaKey) {
        const target = this.getActiveSelectionTarget();
        if (target) {
          this.history.isolate(target.partIds, `Isolate ${target.targetLabel}`);
          this.focusSelected();
          this.showToast(`Isolated: ${target.targetLabel}`);
        }
      }
    };
    window.addEventListener('keydown', this.keyHandler);
  }

  private syncChrome(): void {
    const undoBtn = this.host.querySelector<HTMLButtonElement>('[data-btn="undo"]');
    const redoBtn = this.host.querySelector<HTMLButtonElement>('[data-btn="redo"]');
    const restoreBtn = this.host.querySelector<HTMLButtonElement>('[data-btn="restore-all"]');
    const drawerBtn = this.host.querySelector<HTMLButtonElement>('[data-btn="drawer"]');
    const projBtn = this.host.querySelector<HTMLButtonElement>('[data-btn="proj"]');
    const lodBtn = this.host.querySelector<HTMLButtonElement>('[data-btn="lod-toggle"]');
    const drawer = this.host.querySelector<HTMLElement>('[data-drawer]');

    if (undoBtn) undoBtn.disabled = !this.history.canUndo;
    if (redoBtn) redoBtn.disabled = !this.history.canRedo;
    if (restoreBtn) {
      restoreBtn.disabled =
        this.history.hiddenCount === 0 &&
        this.history.translucentIds.size === 0 &&
        this.history.isolatedIds === null;
    }
    if (drawerBtn) drawerBtn.classList.toggle('active', this.drawerOpen);
    if (drawer) drawer.classList.toggle('collapsed', !this.drawerOpen);
    if (projBtn && this.sceneManager) {
      projBtn.textContent = this.sceneManager.projectionMode === 'orthographic' ? 'Ortho' : 'Persp';
      projBtn.classList.toggle('active', this.sceneManager.projectionMode === 'orthographic');
    }
    if (lodBtn && this.entry.assetMobile) {
      lodBtn.textContent = this.assetVariant === 'lite' ? 'Lite' : 'HD';
      lodBtn.classList.toggle('active', this.assetVariant === 'lite');
      lodBtn.title =
        this.assetVariant === 'lite'
          ? `Mobile Lite LOD (${formatMb(this.entry.assetMobile.transferBytes)}) — tap to load Full HD (${formatMb(this.entry.asset.transferBytes)})`
          : `Full HD (${formatMb(this.entry.asset.transferBytes)}) — tap to switch to Mobile Lite (${formatMb(this.entry.assetMobile.transferBytes)})`;
    }

    this.host.querySelectorAll<HTMLButtonElement>('[data-level]').forEach((b) => {
      b.classList.toggle('active', b.dataset.level === this.selectionLevel);
    });
    this.host.querySelectorAll<HTMLButtonElement>('[data-viz]').forEach((b) => {
      b.classList.toggle('active', b.dataset.viz === this.vizMode);
    });
    this.host.querySelectorAll<HTMLButtonElement>('[data-tab]').forEach((b) => {
      b.classList.toggle('active', b.dataset.tab === this.activeTab);
    });

    this.renderStatusStrip();
    this.renderInspectorBody();
    this.renderMobileBottomSheet();
  }

  private renderStatusStrip(): void {
    const strip = this.host.querySelector<HTMLElement>('[data-status-strip]');
    if (!strip) return;

    const target = this.getActiveSelectionTarget();
    const chips: string[] = [];

    if (target) {
      chips.push(
        `<span class="status-chip"><strong>${escapeHtml(target.targetLabel)}</strong> <span style="color:var(--text-muted);">(${escapeHtml(this.selectionLevel)}${target.partIds.length > 1 ? ` · ${target.partIds.length}` : ''})</span></span>`
      );
    }
    if (this.history.hiddenCount > 0) {
      chips.push(
        `<span class="status-chip" style="cursor:pointer;" data-open-hidden="1">${icons.eyeOff(14)} <strong>${this.history.hiddenCount}</strong> hidden</span>`
      );
    }
    if (this.history.isolatedIds) {
      chips.push(
        `<span class="status-chip" style="cursor:pointer;" data-clear-iso="1">${icons.isolate(14)} Isolated (${this.history.isolatedIds.size}) · Exit</span>`
      );
    }
    if (this.vizMode !== 'solid') {
      chips.push(`<span class="status-chip">Mode: <strong>${escapeHtml(this.vizMode.toUpperCase())}</strong></span>`);
    }

    strip.innerHTML = chips.join('');
    strip.querySelector('[data-open-hidden]')?.addEventListener('click', () => {
      this.drawerOpen = true;
      this.activeTab = 'history';
      this.syncChrome();
    });
    strip.querySelector('[data-clear-iso]')?.addEventListener('click', () => {
      this.history.clearIsolation();
    });
  }

  private renderMobileBottomSheet(): void {
    const sheet = this.host.querySelector<HTMLElement>('[data-mobile-sheet]');
    if (!sheet) return;
    const isNarrow = window.innerWidth <= 820;
    const target = this.getActiveSelectionTarget();

    if (!isNarrow || !target || this.drawerOpen) {
      sheet.style.display = 'none';
      return;
    }

    const allTrans = target.partIds.every((id) => this.history.translucentIds.has(id));
    sheet.style.display = 'block';
    sheet.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
        <div style="min-width:0;">
          <div style="font-weight:700; font-size:0.84rem; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${escapeHtml(target.targetLabel)}</div>
          <div style="font-size:0.71rem; color:var(--text-muted); font-family:var(--font-mono);">${escapeHtml(this.selectionLevel)} · ${target.partIds.length} part(s)</div>
        </div>
        <button class="icon-btn" data-ms-close="1" aria-label="Clear selection">${icons.close(16)}</button>
      </div>
      <div class="mobile-sheet-actions">
        <button class="btn btn-sm" data-ms="hide">${icons.eyeOff(14)} Hide</button>
        <button class="btn btn-sm" data-ms="isolate">${icons.isolate(14)} Isolate</button>
        <button class="btn btn-sm" data-ms="trans">${icons.ghost(14)} ${allTrans ? 'Opaque' : 'Ghost'}</button>
        <button class="btn btn-sm" data-ms="focus">${icons.focus(14)} Focus</button>
        <button class="btn btn-sm" data-ms="report">${icons.flag(14)} Issue</button>
      </div>
    `;

    sheet.querySelector('[data-ms-close]')?.addEventListener('click', () => this.selectPartById(null));
    sheet.querySelector('[data-ms="hide"]')?.addEventListener('click', () => {
      this.history.hide(target.partIds, `Hide ${target.targetLabel}`);
    });
    sheet.querySelector('[data-ms="isolate"]')?.addEventListener('click', () => {
      this.history.isolate(target.partIds, `Isolate ${target.targetLabel}`);
      this.focusSelected();
    });
    sheet.querySelector('[data-ms="trans"]')?.addEventListener('click', () => {
      this.history.toggleTranslucent(target.partIds, `Translucent ${target.targetLabel}`);
    });
    sheet.querySelector('[data-ms="focus"]')?.addEventListener('click', () => this.focusSelected());
    sheet.querySelector('[data-ms="report"]')?.addEventListener('click', () => this.openFeedbackModal());
  }

  private renderInspectorBody(): void {
    const body = this.host.querySelector<HTMLElement>('[data-inspector-body]');
    if (!body) return;

    if (this.activeTab === 'inspect') this.renderInspectTab(body);
    else if (this.activeTab === 'parts') this.renderPartsTab(body);
    else if (this.activeTab === 'history') this.renderHistoryTab(body);
    else if (this.activeTab === 'view') this.renderViewTab(body);
    else this.renderStatsTab(body);
  }

  private renderInspectTab(body: HTMLElement): void {
    const target = this.getActiveSelectionTarget();
    const part = this.selectedAnchorPartId ? this.hierarchy?.parts.get(this.selectedAnchorPartId) : null;
    const allTrans = target ? target.partIds.every((id) => this.history.translucentIds.has(id)) : false;

    body.innerHTML = `
      <div class="inspector-section">
        <div class="inspector-label">
          <span>Selected Component</span>
          <span style="font-family:var(--font-mono);">${escapeHtml(this.selectionLevel)}</span>
        </div>
        ${
          target && part
            ? `
          <div style="font-weight:700; font-size:0.95rem; margin-bottom:4px;">${escapeHtml(target.targetLabel)}</div>
          <div style="font-size:0.74rem; color:var(--text-muted); font-family:var(--font-mono); word-break:break-all; margin-bottom:8px;">
            ID: ${escapeHtml(target.targetId)}
          </div>
          <div style="display:flex; flex-wrap:wrap; gap:5px; margin-bottom:10px;">
            <span class="badge badge-neutral">System: ${escapeHtml(part.systemLabel)}</span>
            <span class="badge badge-neutral">Subassy: ${escapeHtml(part.subassemblyLabel)}</span>
            ${part.partNumber ? `<span class="badge badge-under-review">P/N ${escapeHtml(part.partNumber)}</span>` : ''}
          </div>
          <p style="margin:0 0 12px; font-size:0.79rem; color:var(--text-secondary); line-height:1.45;">
            ${escapeHtml(part.description ?? '')}
          </p>
          <div class="action-grid">
            <button class="btn btn-sm" data-ia="hide">${icons.eyeOff(15)} Hide</button>
            <button class="btn btn-sm" data-ia="isolate">${icons.isolate(15)} Isolate</button>
            <button class="btn btn-sm" data-ia="trans">${icons.ghost(15)} ${allTrans ? 'Opaque' : 'Translucent'}</button>
            <button class="btn btn-sm" data-ia="focus">${icons.focus(15)} Focus (F)</button>
            <button class="btn btn-sm" data-ia="restore">${icons.eye(15)} Restore All</button>
            <button class="btn btn-sm" data-ia="report">${icons.flag(15)} Report Issue</button>
          </div>`
            : `<p style="margin:0; color:var(--text-muted); font-size:0.8rem; line-height:1.5;">
                Single-click or tap any part to inspect its engineering ID, system, and subassembly.
                Double-click/tap a component to hide it and reveal internal assemblies underneath.
              </p>`
        }
      </div>

      <div class="inspector-section">
        <div class="inspector-label"><span>Model Record</span><span>${escapeHtml(this.entry.status)}</span></div>
        <div style="font-size:0.79rem; color:var(--text-secondary); line-height:1.5; margin-bottom:8px;">
          ${escapeHtml(this.entry.engineeringScope)}
        </div>
        <div style="padding:8px 10px; border-radius:8px; background:#fffbeb; border:1px solid #fde68a; color:#92400e; font-size:0.75rem; line-height:1.45;">
          ${escapeHtml(this.entry.disclaimer)}
        </div>
        <div style="margin-top:10px; display:flex; gap:8px; flex-wrap:wrap;">
          <button class="btn btn-sm" data-ia="pipeline">${icons.timeline(14)} View Dev Timeline</button>
          <a class="btn btn-sm" href="https://github.com/${escapeHtml(this.registry.repository)}/tree/main/${escapeHtml(this.entry.sourcePath)}" target="_blank" rel="noopener">
            CAD Source ${icons.externalLink(13)}
          </a>
        </div>
      </div>

      ${
        this.entry.archives && this.entry.archives.length > 0
          ? `
      <div class="inspector-section">
        <div class="inspector-label">
          <span>Archives &amp; Downloads (Google Drive)</span>
          <span>${this.entry.archives.length}</span>
        </div>
        <div style="font-size:0.74rem; color:var(--text-muted); margin-bottom:8px; line-height:1.4;">
          GitHub Pages serves only the latest web export. Previous revisions and archives stay publicly accessible on Google Drive.
        </div>
        <div style="display:flex; flex-direction:column; gap:6px;">
          ${this.entry.archives
            .map(
              (arch) => `
            <a
              href="${escapeHtml(arch.url)}"
              target="_blank"
              rel="noopener"
              style="display:block; padding:8px 10px; border:1px solid var(--border); border-radius:8px; background:var(--bg-surface); color:var(--text-primary); text-decoration:none;"
            >
              <div style="display:flex; justify-content:space-between; align-items:center; gap:6px; font-weight:600; font-size:0.78rem;">
                <span>${escapeHtml(arch.label)}</span>
                <span style="color:var(--accent); flex-shrink:0;">${icons.externalLink(13)}</span>
              </div>
              <div style="font-size:0.7rem; color:var(--text-muted); font-family:var(--font-mono); margin-top:2px;">
                ${escapeHtml(arch.revision)} · ${escapeHtml(arch.format)}${arch.bytes ? ` · ${formatMb(arch.bytes)}` : ''}
              </div>
              ${arch.note ? `<div style="font-size:0.73rem; color:var(--text-secondary); margin-top:3px;">${escapeHtml(arch.note)}</div>` : ''}
            </a>`
            )
            .join('')}
        </div>
      </div>`
          : ''
      }
    `;

    body.querySelector('[data-ia="pipeline"]')?.addEventListener('click', () => this.onNavigatePipeline());
    if (target) {
      body.querySelector('[data-ia="hide"]')?.addEventListener('click', () => {
        this.history.hide(target.partIds, `Hide ${target.targetLabel}`);
      });
      body.querySelector('[data-ia="isolate"]')?.addEventListener('click', () => {
        this.history.isolate(target.partIds, `Isolate ${target.targetLabel}`);
        this.focusSelected();
      });
      body.querySelector('[data-ia="trans"]')?.addEventListener('click', () => {
        this.history.toggleTranslucent(target.partIds, `Translucent ${target.targetLabel}`);
      });
      body.querySelector('[data-ia="focus"]')?.addEventListener('click', () => this.focusSelected());
      body.querySelector('[data-ia="restore"]')?.addEventListener('click', () => this.history.restoreAll());
      body.querySelector('[data-ia="report"]')?.addEventListener('click', () => this.openFeedbackModal());
    }
  }

  private renderPartsTab(body: HTMLElement): void {
    if (!this.hierarchy) {
      body.innerHTML = '<div style="color:var(--text-muted);">Loading assembly hierarchy…</div>';
      return;
    }

    const q = this.partSearch.trim().toLowerCase();
    const groupsHtml = this.hierarchy.orderedSystemIds
      .map((sysId) => {
        const sys = this.hierarchy!.systems.get(sysId)!;
        const matchingParts = sys.partIds
          .map((pid) => this.hierarchy!.parts.get(pid)!)
          .filter((p) => {
            if (!q) return true;
            return (
              p.label.toLowerCase().includes(q) ||
              p.id.toLowerCase().includes(q) ||
              p.subassemblyLabel.toLowerCase().includes(q)
            );
          });
        if (matchingParts.length === 0) return '';

        const hiddenInSys = matchingParts.filter((p) => this.history.hiddenIds.has(p.id)).length;

        return `
          <details class="tree-group" ${q ? 'open' : ''}>
            <summary>
              <span>${escapeHtml(sys.label)}</span>
              <span style="display:inline-flex; align-items:center; gap:6px;">
                <span style="font-size:0.7rem; color:var(--text-muted);">${matchingParts.length - hiddenInSys}/${matchingParts.length}</span>
                <button class="btn btn-sm" style="padding:2px 6px; font-size:0.7rem;" data-sys-toggle="${escapeHtml(sysId)}" title="Toggle system visibility">
                  ${hiddenInSys === matchingParts.length ? 'Show' : 'Hide'}
                </button>
              </span>
            </summary>
            <div class="tree-part-list">
              ${matchingParts
                .map((p) => {
                  const isHidden = this.history.hiddenIds.has(p.id);
                  const isSel = this.selectedAnchorPartId === p.id;
                  return `
                    <div class="tree-part-row ${isSel ? 'selected' : ''} ${isHidden ? 'hidden-part' : ''}">
                      <span class="tree-part-name" data-tree-sel="${escapeHtml(p.id)}" title="${escapeHtml(p.id)}">${escapeHtml(p.label)}</span>
                      <button class="icon-btn" style="height:24px; min-width:24px; padding:0;" data-tree-vis="${escapeHtml(p.id)}" title="${isHidden ? 'Restore part' : 'Hide part'}">
                        ${isHidden ? icons.eye(14) : icons.eyeOff(14)}
                      </button>
                    </div>`;
                })
                .join('')}
            </div>
          </details>
        `;
      })
      .join('');

    body.innerHTML = `
      <div style="margin-bottom:10px;">
        <input
          type="search"
          data-part-search="1"
          class="search-input"
          style="width:100%; min-width:0;"
          placeholder="Filter ${this.hierarchy.parts.size} parts or P/N…"
          value="${escapeHtml(this.partSearch)}"
        />
      </div>
      ${groupsHtml || '<div style="color:var(--text-muted); text-align:center; padding:18px;">No matching parts.</div>'}
    `;

    const search = body.querySelector<HTMLInputElement>('[data-part-search]');
    search?.addEventListener('input', () => {
      this.partSearch = search.value;
      this.renderPartsTab(body);
      const next = body.querySelector<HTMLInputElement>('[data-part-search]');
      if (next) {
        next.focus();
        next.setSelectionRange(this.partSearch.length, this.partSearch.length);
      }
    });

    body.querySelectorAll<HTMLButtonElement>('[data-sys-toggle]').forEach((btn) => {
      btn.addEventListener('click', (e) => {
        e.preventDefault();
        e.stopPropagation();
        const sysId = btn.dataset.sysToggle!;
        const sys = this.hierarchy?.systems.get(sysId);
        if (!sys) return;
        const allHidden = sys.partIds.every((id) => this.history.hiddenIds.has(id));
        if (allHidden) {
          this.history.restore(sys.partIds, `Restore ${sys.label}`);
        } else {
          this.history.hide(sys.partIds, `Hide ${sys.label}`);
        }
      });
    });

    body.querySelectorAll<HTMLElement>('[data-tree-sel]').forEach((el) => {
      el.addEventListener('click', () => {
        const pid = el.dataset.treeSel!;
        if (this.history.hiddenIds.has(pid)) {
          this.history.restore([pid], `Restore ${pid}`);
        }
        this.selectPartById(pid);
        this.focusSelected();
      });
    });

    body.querySelectorAll<HTMLButtonElement>('[data-tree-vis]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const pid = btn.dataset.treeVis!;
        if (this.history.hiddenIds.has(pid)) {
          this.history.restore([pid], `Restore ${pid}`);
        } else {
          this.history.hide([pid], `Hide ${pid}`);
        }
      });
    });
  }

  private renderHistoryTab(body: HTMLElement): void {
    const hiddenIds = Array.from(this.history.hiddenIds);
    const undoLog = this.history.getUndoHistoryPreview();

    body.innerHTML = `
      <div class="inspector-section">
        <div class="inspector-label">
          <span>Hidden Components (${hiddenIds.length})</span>
          <button class="btn btn-sm" data-hist-all="1" ${hiddenIds.length === 0 && !this.history.isolatedIds ? 'disabled' : ''}>Restore All</button>
        </div>
        ${
          hiddenIds.length > 0
            ? `<div style="display:flex; flex-direction:column; gap:5px; max-height:240px; overflow-y:auto;">
                ${hiddenIds
                  .map((id) => {
                    const label = this.hierarchy?.parts.get(id)?.label ?? id;
                    return `
                      <div class="tree-part-row" style="border:1px solid var(--border); background:var(--bg-surface);">
                        <span class="tree-part-name" title="${escapeHtml(id)}">${escapeHtml(label)}</span>
                        <button class="btn btn-sm" style="padding:3px 8px;" data-restore-one="${escapeHtml(id)}">Restore</button>
                      </div>`;
                  })
                  .join('')}
              </div>`
            : '<div style="color:var(--text-muted); font-size:0.79rem;">No components hidden yet. Double-click or double-tap any part to peel back layers.</div>'
        }
      </div>

      <div class="inspector-section">
        <div class="inspector-label">
          <span>Undo / Redo Stack</span>
          <span style="font-family:var(--font-mono);">${this.history.undoCount} undo · ${this.history.redoCount} redo</span>
        </div>
        <div style="display:flex; gap:6px; margin-bottom:10px;">
          <button class="btn btn-sm" style="flex:1;" data-hist-undo="1" ${this.history.canUndo ? '' : 'disabled'}>${icons.undo(14)} Undo</button>
          <button class="btn btn-sm" style="flex:1;" data-hist-redo="1" ${this.history.canRedo ? '' : 'disabled'}>${icons.redo(14)} Redo</button>
          <button class="btn btn-sm" data-hist-reset="1" title="Reset entire scene">${icons.reset(14)}</button>
        </div>
        ${
          undoLog.length > 0
            ? `<ol style="margin:0; padding-left:18px; font-size:0.76rem; color:var(--text-secondary); max-height:150px; overflow-y:auto;">
                ${undoLog
                  .slice(-12)
                  .reverse()
                  .map((s) => `<li style="margin-bottom:3px;">${escapeHtml(s.actionLabel)}</li>`)
                  .join('')}
              </ol>`
            : '<div style="color:var(--text-muted); font-size:0.77rem;">History is independent of camera orbit/zoom.</div>'
        }
      </div>
    `;

    body.querySelector('[data-hist-all]')?.addEventListener('click', () => this.history.restoreAll());
    body.querySelector('[data-hist-undo]')?.addEventListener('click', () => this.history.undo());
    body.querySelector('[data-hist-redo]')?.addEventListener('click', () => this.history.redo());
    body.querySelector('[data-hist-reset]')?.addEventListener('click', () => this.resetEntireScene());
    body.querySelectorAll<HTMLButtonElement>('[data-restore-one]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const id = btn.dataset.restoreOne!;
        this.history.restore([id], `Restore ${this.hierarchy?.parts.get(id)?.label ?? id}`);
      });
    });
  }

  private renderViewTab(body: HTMLElement): void {
    const sec = this.sceneManager?.currentSectionState ?? { axis: 'none' as SectionAxis, position: 0, inverted: false };
    const quality = this.sceneManager?.currentQualityTier ?? 'hd';
    const presets: Array<{ id: PresetViewId; label: string }> = [
      { id: 'front', label: 'Front' },
      { id: 'rear', label: 'Rear' },
      { id: 'top', label: 'Top' },
      { id: 'bottom', label: 'Bottom' },
      { id: 'port', label: 'Port (LH)' },
      { id: 'starboard', label: 'Stbd (RH)' },
    ];

    const lodSection = this.entry.assetMobile
      ? `
      <div class="inspector-section">
        <div class="inspector-label">
          <span>Model Detail (LOD)</span>
          <span style="font-family:var(--font-mono);">${this.assetVariant === 'lite' ? 'Mobile Lite' : 'Full HD'}</span>
        </div>
        <div class="segmented" style="width:100%;">
          <button data-set-lod="lite" style="flex:1;" class="${this.assetVariant === 'lite' ? 'active' : ''}">
            Lite (${formatMb(this.entry.assetMobile.transferBytes)})
          </button>
          <button data-set-lod="hd" style="flex:1;" class="${this.assetVariant === 'hd' ? 'active' : ''}">
            HD (${formatMb(this.entry.asset.transferBytes)})
          </button>
        </div>
      </div>`
      : '';

    const animSection =
      this.entry.animations.length > 0
        ? `
      <div class="inspector-section">
        <div class="inspector-label"><span>Baked Animations</span><span>${this.entry.animations.length} clip(s)</span></div>
        <div style="display:flex; flex-direction:column; gap:6px; margin-bottom:10px;">
          ${this.entry.animations
            .map((clip) => {
              const targetClip = clip.reverseOf ?? clip.name;
              const isReverse = Boolean(clip.reverseOf);
              const isSelected =
                this.activeClipName === targetClip && this.activeClipReversed === isReverse;
              return `
                <button
                  class="btn btn-sm ${isSelected ? 'btn-primary' : ''}"
                  data-clip-name="${escapeHtml(targetClip)}"
                  data-clip-rev="${isReverse ? '1' : '0'}"
                >
                  ${icons.play(14)} ${escapeHtml(clip.name)} (${clip.durationSec}s)
                </button>`;
            })
            .join('')}
        </div>
        ${
          this.activeClipName
            ? `
          <div style="display:flex; align-items:center; gap:8px;">
            <button class="btn btn-sm" data-anim-toggle="1">${this.activeClipPlaying ? icons.pause(14) : icons.play(14)}</button>
            <input type="range" data-anim-slider="1" min="0" max="${this.activeClipDuration}" step="0.05" value="${this.activeClipTime}" style="flex:1;" />
            <span data-anim-time="1" style="font-family:var(--font-mono); font-size:0.72rem; min-width:74px; text-align:right;">
              ${this.activeClipTime.toFixed(1)}s / ${this.activeClipDuration.toFixed(1)}s
            </span>
          </div>`
            : ''
        }
      </div>`
        : `
      <div class="inspector-section">
        <div class="inspector-label"><span>Animations</span><span>None baked</span></div>
        <div style="font-size:0.78rem; color:var(--text-muted); line-height:1.45;">
          This staging GLB contains static verified geometry only. MEDIS does not synthesize arbitrary unverified exploded or functional animations.
        </div>
      </div>`;

    body.innerHTML = `
      <div class="inspector-section">
        <div class="inspector-label"><span>Preset Engineering Views</span></div>
        <div class="preset-grid" style="margin-bottom:8px;">
          ${presets.map((p) => `<button class="btn btn-sm" data-preset="${p.id}">${p.label}</button>`).join('')}
        </div>
        <div style="display:flex; gap:6px;">
          <button class="btn btn-sm" style="flex:1;" data-preset="iso">Isometric</button>
          <button class="btn btn-sm" style="flex:1;" data-view-fit="1">Fit View</button>
        </div>
      </div>

      <div class="inspector-section">
        <div class="inspector-label"><span>Rendering Quality</span><span style="font-family:var(--font-mono);">${quality.toUpperCase()}</span></div>
        <div class="segmented" style="width:100%;">
          <button data-set-quality="eco" style="flex:1;" class="${quality === 'eco' ? 'active' : ''}" title="Lightweight Lambert/Phong + 2-light rig, DPR <= 1.25">Eco</button>
          <button data-set-quality="balanced" style="flex:1;" class="${quality === 'balanced' ? 'active' : ''}" title="PBR materials + 4-light rig, DPR <= 1.5">Balanced</button>
          <button data-set-quality="hd" style="flex:1;" class="${quality === 'hd' ? 'active' : ''}" title="Full PBR + crisp DPR <= 2.0">HD</button>
        </div>
      </div>

      ${lodSection}

      <div class="inspector-section">
        <div class="inspector-label"><span>Projection</span></div>
        <div class="segmented">
          <button data-set-proj="perspective" class="${this.sceneManager?.projectionMode !== 'orthographic' ? 'active' : ''}">Perspective</button>
          <button data-set-proj="orthographic" class="${this.sceneManager?.projectionMode === 'orthographic' ? 'active' : ''}">Orthographic</button>
        </div>
      </div>

      <div class="inspector-section">
        <div class="inspector-label"><span>Section / Clipping Plane</span><span>${sec.axis.toUpperCase()}</span></div>
        <div class="segmented" style="margin-bottom:8px;">
          ${(['none', 'x', 'y', 'z'] as SectionAxis[])
            .map((ax) => `<button data-sec-axis="${ax}" class="${sec.axis === ax ? 'active' : ''}">${ax === 'none' ? 'Off' : ax.toUpperCase()}</button>`)
            .join('')}
        </div>
        ${
          sec.axis !== 'none'
            ? `
          <div style="display:flex; align-items:center; gap:8px;">
            <input type="range" data-sec-pos="1" min="-1" max="1" step="0.01" value="${sec.position}" style="flex:1;" />
            <button class="btn btn-sm" data-sec-inv="1">${sec.inverted ? 'Flipped' : 'Flip'}</button>
          </div>`
            : ''
        }
      </div>

      ${animSection}
    `;

    body.querySelectorAll<HTMLButtonElement>('[data-preset]').forEach((btn) => {
      btn.addEventListener('click', () => {
        this.sceneManager?.applyPresetView(btn.dataset.preset as PresetViewId, true);
      });
    });
    body.querySelector('[data-view-fit]')?.addEventListener('click', () => this.sceneManager?.fitToView(true));
    body.querySelectorAll<HTMLButtonElement>('[data-set-quality]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const tier = btn.dataset.setQuality as QualityTier;
        this.sceneManager?.setQualityTier(tier, true);
        this.showToast(`Quality tier: ${tier.toUpperCase()}`);
        this.syncChrome();
      });
    });
    body.querySelectorAll<HTMLButtonElement>('[data-set-lod]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const lod = btn.dataset.setLod as AssetVariant;
        void this.switchAssetVariant(lod);
      });
    });
    body.querySelectorAll<HTMLButtonElement>('[data-set-proj]').forEach((btn) => {
      btn.addEventListener('click', () => {
        this.sceneManager?.setProjection(btn.dataset.setProj as 'perspective' | 'orthographic');
        this.syncChrome();
      });
    });

    body.querySelectorAll<HTMLButtonElement>('[data-sec-axis]').forEach((btn) => {
      btn.addEventListener('click', () => {
        if (!this.sceneManager) return;
        const axis = btn.dataset.secAxis as SectionAxis;
        const planes = this.sceneManager.updateSectionPlane({
          axis,
          position: axis === 'none' ? 0 : sec.position,
          inverted: sec.inverted,
        });
        this.visualManager.setClippingPlanes(planes);
        this.syncChrome();
      });
    });

    body.querySelector<HTMLInputElement>('[data-sec-pos]')?.addEventListener('input', (e) => {
      if (!this.sceneManager) return;
      const pos = Number((e.target as HTMLInputElement).value);
      const planes = this.sceneManager.updateSectionPlane({ ...sec, position: pos });
      this.visualManager.setClippingPlanes(planes);
    });

    body.querySelector('[data-sec-inv]')?.addEventListener('click', () => {
      if (!this.sceneManager) return;
      const planes = this.sceneManager.updateSectionPlane({ ...sec, inverted: !sec.inverted });
      this.visualManager.setClippingPlanes(planes);
      this.syncChrome();
    });

    body.querySelectorAll<HTMLButtonElement>('[data-clip-name]').forEach((btn) => {
      btn.addEventListener('click', () => {
        if (!this.sceneManager) return;
        const name = btn.dataset.clipName!;
        const rev = btn.dataset.clipRev === '1';
        const info = this.sceneManager.selectClip(name, rev);
        if (info) {
          this.activeClipName = name;
          this.activeClipDuration = info.duration;
          this.activeClipReversed = rev;
          this.activeClipTime = rev ? info.duration : 0;
          this.activeClipPlaying = true;
          this.visualManager.setAnimationMoving(true);
          this.sceneManager.setAnimationPlaying(true);
          this.syncChrome();
        }
      });
    });

    body.querySelector('[data-anim-toggle]')?.addEventListener('click', () => {
      this.activeClipPlaying = !this.activeClipPlaying;
      this.sceneManager?.setAnimationPlaying(this.activeClipPlaying);
      this.syncChrome();
    });

    body.querySelector<HTMLInputElement>('[data-anim-slider]')?.addEventListener('input', (e) => {
      const val = Number((e.target as HTMLInputElement).value);
      this.activeClipTime = val;
      this.sceneManager?.seekAnimation(val);
    });
  }

  private renderStatsTab(body: HTMLElement): void {
    const d = this.diagnostics ?? this.sceneManager?.getDiagnostics();
    if (!d) {
      body.innerHTML = '<div style="color:var(--text-muted);">Waiting for first rendered frame…</div>';
      return;
    }

    const fpsDisplay =
      d.fps > 0
        ? d.isIdle
          ? `Idle · last ${d.fps} fps (${d.frameTimeMs.toFixed(1)} ms)`
          : `${d.fps} fps (${d.frameTimeMs.toFixed(1)} ms)`
        : d.renderTimeMs > 0
          ? `Idle (${d.renderTimeMs.toFixed(1)} ms/frame)`
          : 'Idle (on-demand)';

    const drawCallSummary =
      d.batchedBuckets > 0
        ? `${d.drawCalls.toLocaleString()} (${d.batchedBuckets} BatchedMesh buckets)`
        : d.drawCalls.toLocaleString();

    const transferSummary = d.fromCache
      ? `${formatMb(d.fileTransferBytes)} (Cached · 0 B net)`
      : `${formatMb(d.fileTransferBytes)} (Network)`;

    body.innerHTML = `
      <div class="inspector-section">
        <div class="inspector-label">
          <span>Quality &amp; LOD</span>
          <span>${escapeHtml(d.qualityTier.toUpperCase())}${d.autoDowngraded ? ' · Auto' : ''}</span>
        </div>
        <div class="segmented" style="width:100%; margin-bottom:8px;">
          <button data-stats-quality="eco" style="flex:1;" class="${d.qualityTier === 'eco' ? 'active' : ''}">Eco</button>
          <button data-stats-quality="balanced" style="flex:1;" class="${d.qualityTier === 'balanced' ? 'active' : ''}">Balanced</button>
          <button data-stats-quality="hd" style="flex:1;" class="${d.qualityTier === 'hd' ? 'active' : ''}">HD</button>
        </div>
        ${
          this.entry.assetMobile
            ? `
          <div style="display:flex; gap:6px; align-items:center; justify-content:space-between; font-size:0.75rem;">
            <span style="color:var(--text-secondary);">Active Geometry: <strong>${d.assetVariant === 'lite' ? 'Mobile Lite LOD' : 'Full HD'}</strong></span>
            <button class="btn btn-sm" data-stats-lod="1">
              Switch to ${d.assetVariant === 'lite' ? `HD (${formatMb(this.entry.asset.transferBytes)})` : `Lite (${formatMb(this.entry.assetMobile.transferBytes)})`}
            </button>
          </div>`
            : ''
        }
      </div>

      <div class="inspector-section">
        <div class="inspector-label"><span>Live Performance Diagnostics</span><span>${d.isIdle ? 'Idle' : 'Active'}</span></div>
        <table class="diag-table">
          <tr><td>Transfer (.glb.gz)</td><td>${escapeHtml(transferSummary)}</td></tr>
          <tr><td>Decoded GLB size</td><td>${formatMb(d.fileDecodedBytes)}</td></tr>
          <tr><td>Load &amp; decode time</td><td>${(d.loadTimeMs / 1000).toFixed(2)} s</td></tr>
          <tr><td>Active FPS / frame</td><td>${escapeHtml(fpsDisplay)}</td></tr>
          <tr><td>Render submit time</td><td>${d.renderTimeMs.toFixed(1)} ms</td></tr>
          <tr><td>Active draw calls</td><td>${escapeHtml(drawCallSummary)}</td></tr>
          <tr><td>Engineering parts</td><td>${(this.hierarchy?.parts.size ?? 0).toLocaleString()} (${d.meshCount.toLocaleString()} meshes)</td></tr>
          <tr><td>Triangle count</td><td>${d.triangleCount.toLocaleString()}</td></tr>
          <tr><td>Culled (orbit / cowl)</td><td>${d.interactionCulledCount} / ${d.interiorCulledCount}</td></tr>
          <tr><td>Textures / Geometries</td><td>${d.textureCount} / ${d.geometryCount}</td></tr>
          <tr><td>Estimated GPU buffers</td><td>~${d.estimatedGpuMb.toFixed(1)} MB</td></tr>
          <tr><td>Pixel ratio / MSAA</td><td>${d.pixelRatio.toFixed(2)}× · ${d.msaaEnabled ? 'MSAA On' : 'MSAA Off'}</td></tr>
        </table>
        <div style="margin-top:8px; display:flex; justify-content:flex-end;">
          <button class="btn btn-sm" data-clear-cache="1">Clear Asset Cache</button>
        </div>
      </div>
      <div style="font-size:0.75rem; color:var(--text-muted); line-height:1.45;">
        Dynamic resolution scales DPR to 0.75–0.85× while orbiting and restores crisp resting DPR on release.
        Static parts pack into <code>THREE.BatchedMesh</code> buckets while keeping 100% independent part selection, highlighting, and hiding.
      </div>
    `;

    body.querySelectorAll<HTMLButtonElement>('[data-stats-quality]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const tier = btn.dataset.statsQuality as QualityTier;
        this.sceneManager?.setQualityTier(tier, true);
        this.showToast(`Quality tier: ${tier.toUpperCase()}`);
        this.syncChrome();
      });
    });

    body.querySelector('[data-stats-lod]')?.addEventListener('click', () => {
      const next: AssetVariant = this.assetVariant === 'lite' ? 'hd' : 'lite';
      void this.switchAssetVariant(next);
    });

    body.querySelector('[data-clear-cache]')?.addEventListener('click', async () => {
      await clearAssetCache();
      this.showToast('Cleared persistent asset cache');
    });
  }

  private takeScreenshot(): void {
    if (!this.sceneManager) return;
    const dataUrl = this.sceneManager.captureScreenshot();
    const stamp = new Date().toISOString().slice(0, 19).replace(/[:T]/g, '-');
    triggerDataUrlDownload(`${this.entry.id}-${stamp}.png`, dataUrl);
    this.showToast('Screenshot saved as PNG');
  }

  private openShareModal(): void {
    const state = this.captureCurrentSceneState();
    const url = buildShareableUrl(state, window.location.href);

    const backdrop = document.createElement('div');
    backdrop.className = 'modal-backdrop';
    backdrop.innerHTML = `
      <div class="modal-card" role="dialog" aria-modal="true" aria-label="Share engineering perspective">
        <div class="modal-head">
          <h3>Shareable Engineering Perspective</h3>
          <button class="icon-btn" data-close="1">${icons.close(18)}</button>
        </div>
        <p style="margin:0 0 10px; font-size:0.83rem; color:var(--text-secondary);">
          Reproduces this exact camera angle, hidden parts (${state.hidden?.length ?? 0}), selection, visualisation mode, clipping plane, and animation frame using schema <code>medis.scene-state/v1</code>.
        </p>
        <div class="form-field">
          <label>Shareable URL</label>
          <input type="text" readonly value="${escapeHtml(url)}" data-share-url="1" />
        </div>
        <div style="display:flex; gap:8px; justify-content:flex-end; flex-wrap:wrap;">
          <button class="btn btn-sm" data-dl-json="1">Download Scene JSON</button>
          <button class="btn btn-primary btn-sm" data-copy-url="1">Copy Shareable Link</button>
        </div>
      </div>
    `;

    backdrop.addEventListener('click', (e) => {
      if (e.target === backdrop || (e.target as HTMLElement).closest('[data-close]')) {
        backdrop.remove();
      }
    });
    backdrop.querySelector('[data-copy-url]')?.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(url);
        this.showToast('Shareable link copied to clipboard');
      } catch {
        const inp = backdrop.querySelector<HTMLInputElement>('[data-share-url]');
        inp?.select();
        this.showToast('Select & copy the link above');
      }
    });
    backdrop.querySelector('[data-dl-json]')?.addEventListener('click', () => {
      triggerFileDownload(
        `${this.entry.id}-scene-state.json`,
        JSON.stringify(state, null, 2),
        'application/json'
      );
    });
    document.body.appendChild(backdrop);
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
      this.showToast('Downloaded Markdown feedback report');
    });
    backdrop.querySelector('[data-fb-json]')?.addEventListener('click', () => {
      const report = buildReport();
      triggerFileDownload(
        `medis-feedback-${this.entry.id}.json`,
        JSON.stringify(report, null, 2),
        'application/json'
      );
      this.showToast('Downloaded JSON feedback report');
    });
    backdrop.querySelector('[data-fb-gh]')?.addEventListener('click', () => {
      const report = buildReport();
      const issueUrl = buildGitHubIssueDraftUrl(report);
      window.open(issueUrl, '_blank', 'noopener');
    });

    document.body.appendChild(backdrop);
  }

  private showToast(message: string): void {
    const prev = document.querySelector('.toast');
    if (prev) prev.remove();
    const el = document.createElement('div');
    el.className = 'toast';
    el.textContent = message;
    document.body.appendChild(el);
    if (this.toastTimer !== null) window.clearTimeout(this.toastTimer);
    this.toastTimer = window.setTimeout(() => {
      el.remove();
      this.toastTimer = null;
    }, 2800);
  }
}
