import * as THREE from 'three';
import type { ModelRegistry, PreviewModelEntry } from '../types/registry.ts';
import type { IpcFigureItem, IpcFigureV1, IpcQueryState, IpcViewStyle } from '../types/ipc.ts';
import type { EngineeringHierarchy } from '../types/viewer.ts';
import { ModelAssetLoader } from '../assets/model-loader.ts';
import { SceneManager } from '../scene/scene-manager.ts';
import { attachCanvasGestures } from '../interaction/gesture-controller.ts';
import { buildEngineeringHierarchy } from '../selection/hierarchy-resolver.ts';
import { SelectionVisualManager } from '../selection/selection-manager.ts';
import { buildIpcShareUrl } from '../ipc/ipc-catalog.ts';
import { describeShownInView, getSteppableOccurrenceCount } from '../ipc/ipc-occurrence.ts';
import { icons } from './icons.ts';

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

type StatusFilter = 'all' | 'modeled' | 'catalog-only';
type MobilePane = 'diagram' | 'table';

interface CalloutAnchor {
  item: IpcFigureItem;
  nodeIds: string[];
  anchorNodeId: string;
}

/**
 * Interactive 3D Illustrated Parts Catalog (3D IPC) viewer shell.
 *
 * Reuses a single shared engine GLB across all IPC figures for that engine:
 * switching figures swaps visibleParts, ghosted contextParts, per-part explodeOffsets,
 * orthographic printCamera, 3D callout balloons, and the synchronized Parts Table
 * without re-downloading or re-parsing the GLB.
 */
export class IpcViewerShell {
  private readonly host: HTMLElement;
  private readonly registry: ModelRegistry;
  private readonly entry: PreviewModelEntry;
  private readonly figures: IpcFigureV1[];
  private figure: IpcFigureV1;
  private readonly initialQuery: IpcQueryState;
  private readonly onNavigateLibrary: () => void;
  private readonly onNavigatePipeline: () => void;
  private readonly onOpenFullViewer: (modelId: string) => void;
  private readonly onSelectFigure: (figureId: string) => void;

  private readonly loader = new ModelAssetLoader();
  private readonly visualManager = new SelectionVisualManager();

  private sceneManager: SceneManager | null = null;
  private disposeGestures: (() => void) | null = null;
  private hierarchy: EngineeringHierarchy | null = null;
  private modelRoot: THREE.Object3D | null = null;

  /** Rest local positions captured immediately after GLB load for smooth explode interpolation. */
  private readonly basePositions = new Map<string, THREE.Vector3>();
  private readonly nodesByName = new Map<string, THREE.Object3D>();
  /** Managed dark-ink edge line segments used in Technical Line view mode. */
  private readonly edgeOverlays = new Map<THREE.Mesh, THREE.LineSegments>();
  private edgeMaterialDefault: THREE.LineBasicMaterial | null = null;
  private edgeMaterialSelected: THREE.LineBasicMaterial | null = null;

  // Interactive IPC figure state
  private explodeFactor = 0.85;
  private viewStyle: IpcViewStyle = 'shaded';
  private showCallouts = true;
  private showLeaders = true;
  private showContext = false;

  private selectedItemId: string | null = null;
  /** -1 = all installed occurrences selected; 0..N-1 = single stepped occurrence index. */
  private occurrenceIndex = -1;
  private isolatedItemId: string | null = null;
  private readonly hiddenItemIds = new Set<string>();

  // Parts Table UI state
  private searchQuery = '';
  private statusFilter: StatusFilter = 'all';
  private mobilePane: MobilePane = 'diagram';

  // Lookup maps rebuilt whenever figure changes
  private nodeIdToItem = new Map<string, IpcFigureItem>();
  private itemsById = new Map<string, IpcFigureItem>();
  private calloutAnchors: CalloutAnchor[] = [];
  private calloutButtons = new Map<string, HTMLButtonElement>();

  private toastTimer: number | null = null;
  private disposed = false;

  constructor(params: {
    host: HTMLElement;
    registry: ModelRegistry;
    entry: PreviewModelEntry;
    figures: IpcFigureV1[];
    initialFigure: IpcFigureV1;
    initialQuery: IpcQueryState;
    onNavigateLibrary: () => void;
    onNavigatePipeline: () => void;
    onOpenFullViewer: (modelId: string) => void;
    onSelectFigure: (figureId: string) => void;
  }) {
    this.host = params.host;
    this.registry = params.registry;
    this.entry = params.entry;
    this.figures = params.figures;
    this.figure = params.initialFigure;
    this.initialQuery = params.initialQuery;
    this.onNavigateLibrary = params.onNavigateLibrary;
    this.onNavigatePipeline = params.onNavigatePipeline;
    this.onOpenFullViewer = params.onOpenFullViewer;
    this.onSelectFigure = params.onSelectFigure;

    this.explodeFactor =
      params.initialQuery.explode ?? params.initialFigure.defaultExplode ?? 0.85;
    this.viewStyle = params.initialQuery.style ?? 'shaded';
    this.showCallouts = params.initialQuery.callouts ?? true;
    this.showLeaders = params.initialQuery.leaders ?? true;
    this.showContext = params.initialQuery.context ?? false;
  }

  get currentEngineId(): string {
    return this.entry.id;
  }

  get currentFigureId(): string {
    return this.figure.figureId;
  }

  async mount(): Promise<void> {
    document.body.classList.add('viewer-locked');
    this.renderShellSkeleton();

    const canvasHost = this.host.querySelector<HTMLElement>('[data-ipc-canvas-host]')!;
    this.sceneManager = new SceneManager({
      container: canvasHost,
      onRender: () => this.updateCalloutPositions(),
    });

    this.disposeGestures = attachCanvasGestures(this.sceneManager.canvas, {
      onSingleTap: (pt) => this.handleCanvasPick(pt.clientX, pt.clientY),
      onDoubleTap: (pt) => this.handleCanvasDoubleClick(pt.clientX, pt.clientY),
      onTripleTap: () => this.resetToPrintView(true),
      onContextAction: () => {},
    }).dispose;

    this.bindControls();
    this.rebuildFigureLookups();
    this.renderFigureHeader();
    this.renderPartsTable();
    this.syncToolbarState();

    await this.loadEngineAsset();
  }

  /**
   * Three.js GLTFLoader sanitizes node names (e.g. spaces -> underscores via PropertyBinding.sanitizeNodeName).
   * This helper resolves an authoritative glTF manifest node ID to its runtime Three.js node/part ID.
   */
  private resolveRuntimeId(manifestNodeId: string): string {
    if (this.nodesByName.has(manifestNodeId) || this.hierarchy?.parts.has(manifestNodeId)) {
      return manifestNodeId;
    }
    const sanitized = THREE.PropertyBinding.sanitizeNodeName(manifestNodeId);
    if (this.nodesByName.has(sanitized) || this.hierarchy?.parts.has(sanitized)) {
      return sanitized;
    }
    return sanitized;
  }

  /**
   * Switches to another IPC figure on the SAME already-loaded engine GLB (instant, zero re-fetch).
   */
  switchFigure(nextFigure: IpcFigureV1, query: IpcQueryState = {}): void {
    if (this.disposed) return;
    this.resetAllNodePositions();
    this.figure = nextFigure;
    this.explodeFactor = query.explode ?? nextFigure.defaultExplode ?? 0.85;
    if (query.style !== undefined) this.viewStyle = query.style;
    if (query.callouts !== undefined) this.showCallouts = query.callouts;
    if (query.leaders !== undefined) this.showLeaders = query.leaders;
    if (query.context !== undefined) this.showContext = query.context;

    this.selectedItemId = null;
    this.occurrenceIndex = -1;
    this.isolatedItemId = null;
    this.hiddenItemIds.clear();
    this.searchQuery = '';
    this.statusFilter = 'all';

    const searchInput = this.host.querySelector<HTMLInputElement>('[data-ipc-search]');
    if (searchInput) searchInput.value = '';
    const tableScroll = this.host.querySelector<HTMLElement>('[data-ipc-table-scroll]');
    if (tableScroll) tableScroll.scrollTop = 0;

    this.rebuildFigureLookups();
    this.renderFigureHeader();
    this.applyExplode(this.explodeFactor);
    this.applyVisibilityAndVisuals();
    this.rebuildCalloutElements();
    this.renderSelectedActionBar();
    this.renderPartsTable();
    this.syncToolbarState();

    if (query.camera) {
      this.sceneManager?.setPrintCamera(
        {
          pos: query.camera.pos,
          target: query.camera.target,
          up: this.figure.printCamera.up,
          zoom: this.figure.printCamera.zoom,
          projection: query.camera.projection ?? 'orthographic',
        },
        false
      );
    } else {
      this.resetToPrintView(false);
    }

    if (query.item) {
      this.selectItemByQueryToken(query.item, true);
    }
    this.updateCalloutPositions();
  }

  dispose(): void {
    this.disposed = true;
    document.body.classList.remove('viewer-locked');
    if (this.toastTimer !== null) {
      window.clearTimeout(this.toastTimer);
    }
    this.disposeEdgeOverlays();
    this.loader.abortPending();
    this.disposeGestures?.();
    this.visualManager.dispose();
    this.sceneManager?.dispose();
    this.sceneManager = null;
    this.modelRoot = null;
    this.hierarchy = null;
    this.basePositions.clear();
    this.nodesByName.clear();
    this.calloutButtons.clear();
  }

  private async loadEngineAsset(): Promise<void> {
    const overlay = this.host.querySelector<HTMLElement>('[data-ipc-loading]')!;
    const progressFill = overlay.querySelector<HTMLElement>('[data-ipc-progress-fill]')!;
    const progressText = overlay.querySelector<HTMLElement>('[data-ipc-progress-text]')!;

    try {
      const bundle = await this.loader.loadModel(this.entry, this.registry, (p) => {
        if (this.disposed) return;
        progressFill.style.width = `${Math.max(4, Math.round(p.percent))}%`;
        progressText.textContent = p.message;
      });
      if (this.disposed || !this.sceneManager) return;

      const root = bundle.gltf.scene;
      this.modelRoot = root;
      this.captureBasePositions(root);

      this.hierarchy = buildEngineeringHierarchy(root, bundle.contract);
      this.visualManager.attachHierarchy(this.hierarchy);
      this.rebuildFigureLookups();

      this.sceneManager.setModel(
        root,
        bundle.gltf.animations,
        {
          transferBytes: bundle.transferBytes,
          decodedBytes: bundle.decodedBytes,
          loadTimeMs: bundle.loadTimeMs,
        },
        this.entry.defaultView
      );
      this.sceneManager.setFloorGridVisible(false);

      this.applyExplode(this.explodeFactor);
      this.applyViewStyleVisuals();
      this.applyVisibilityAndVisuals();
      this.rebuildCalloutElements();

      if (this.initialQuery.camera) {
        this.sceneManager.setPrintCamera(
          {
            pos: this.initialQuery.camera.pos,
            target: this.initialQuery.camera.target,
            up: this.figure.printCamera.up,
            zoom: this.figure.printCamera.zoom,
            projection: this.initialQuery.camera.projection ?? 'orthographic',
          },
          false
        );
      } else {
        this.resetToPrintView(false);
      }

      if (this.initialQuery.item) {
        this.selectItemByQueryToken(this.initialQuery.item, true);
      }

      overlay.classList.add('hidden');
      this.sceneManager.requestRender();
    } catch (err) {
      if (this.disposed) return;
      const msg = err instanceof Error ? err.message : String(err);
      overlay.innerHTML = `
        <div class="loading-card" style="max-width:440px;">
          <div style="font-weight:700;color:var(--danger);margin-bottom:8px;">Unable to Load 3D IPC Asset</div>
          <div style="font-size:0.84rem;color:var(--text-secondary);margin-bottom:14px;">${escapeHtml(msg)}</div>
          <div style="display:flex;gap:8px;justify-content:center;flex-wrap:wrap;">
            <button class="btn btn-primary btn-sm" data-retry-ipc="1">Retry</button>
            <button class="btn btn-sm" data-back-lib="1">Back to Library</button>
          </div>
        </div>
      `;
      overlay.querySelector('[data-retry-ipc]')?.addEventListener('click', () => {
        void this.loadEngineAsset();
      });
      overlay.querySelector('[data-back-lib]')?.addEventListener('click', () => {
        this.onNavigateLibrary();
      });
    }
  }

  private captureBasePositions(root: THREE.Object3D): void {
    this.basePositions.clear();
    this.nodesByName.clear();
    root.traverse((obj) => {
      if (obj.name && !this.nodesByName.has(obj.name)) {
        this.nodesByName.set(obj.name, obj);
        this.basePositions.set(obj.name, obj.position.clone());
      }
    });
  }

  private resetAllNodePositions(): void {
    for (const [name, base] of this.basePositions.entries()) {
      const obj = this.nodesByName.get(name);
      if (obj) {
        obj.position.copy(base);
      }
    }
    this.modelRoot?.updateMatrixWorld(true);
  }

  private applyExplode(factor: number): void {
    this.explodeFactor = Math.max(0, Math.min(1, factor));
    const offsets = this.figure.explodeOffsets;

    for (const manifestId of this.figure.visibleParts) {
      const runtimeId = this.resolveRuntimeId(manifestId);
      const obj = this.nodesByName.get(runtimeId);
      const base = this.basePositions.get(runtimeId);
      if (!obj || !base) continue;
      const off = offsets[manifestId];
      if (off) {
        obj.position.set(
          base.x + off[0] * this.explodeFactor,
          base.y + off[1] * this.explodeFactor,
          base.z + off[2] * this.explodeFactor
        );
      } else {
        obj.position.copy(base);
      }
    }

    this.modelRoot?.updateMatrixWorld(true);
    this.syncExplodeUi();
    this.sceneManager?.requestRender();
    this.updateCalloutPositions();
  }

  private rebuildFigureLookups(): void {
    this.nodeIdToItem.clear();
    this.itemsById.clear();
    this.calloutAnchors = [];

    for (const item of this.figure.items) {
      this.itemsById.set(item.id, item);
      if (item.modeled && item.glbNodeIds.length > 0) {
        const runtimeIds = item.glbNodeIds.map((id) => this.resolveRuntimeId(id));
        for (const rid of runtimeIds) {
          this.nodeIdToItem.set(rid, item);
        }
        const rawAnchor = item.calloutAnchorNodeId ?? item.glbNodeIds[0];
        this.calloutAnchors.push({
          item,
          nodeIds: runtimeIds,
          anchorNodeId: this.resolveRuntimeId(rawAnchor),
        });
      }
    }
  }

  private applyVisibilityAndVisuals(): void {
    if (!this.hierarchy) return;

    const visibleFigureSet = new Set(
      this.figure.visibleParts.map((id) => this.resolveRuntimeId(id))
    );
    const contextSet = this.showContext
      ? new Set(this.figure.contextParts.map((id) => this.resolveRuntimeId(id)))
      : new Set<string>();

    const hiddenParts = new Set<string>();
    const translucentParts = new Set<string>();

    // Determine hidden node IDs from user-hidden IPC items
    const userHiddenNodes = new Set<string>();
    for (const hiddenItemId of this.hiddenItemIds) {
      const item = this.itemsById.get(hiddenItemId);
      if (!item) continue;
      for (const n of item.glbNodeIds) userHiddenNodes.add(this.resolveRuntimeId(n));
    }

    // Determine isolated node IDs if an item is isolated
    let isolatedNodes: Set<string> | null = null;
    if (this.isolatedItemId) {
      const isoItem = this.itemsById.get(this.isolatedItemId);
      if (isoItem && isoItem.glbNodeIds.length > 0) {
        isolatedNodes = new Set(isoItem.glbNodeIds.map((n) => this.resolveRuntimeId(n)));
      }
    }

    for (const part of this.hierarchy.parts.values()) {
      const id = part.id;
      const inFigure = visibleFigureSet.has(id);
      const inContext = contextSet.has(id);

      if (!inFigure && !inContext) {
        hiddenParts.add(id);
        continue;
      }
      if (inContext) {
        if (isolatedNodes) {
          hiddenParts.add(id);
        } else {
          translucentParts.add(id);
        }
        continue;
      }
      // Part is in figure
      if (userHiddenNodes.has(id)) {
        hiddenParts.add(id);
      } else if (isolatedNodes && !isolatedNodes.has(id)) {
        hiddenParts.add(id);
      }
    }

    const activeSelectedNodes = this.getActiveSelectedNodeIds();
    this.visualManager.setVisibilityState({
      hidden: hiddenParts,
      translucent: translucentParts,
      isolated: null,
    });
    this.visualManager.setSelection(activeSelectedNodes);

    this.syncTechnicalEdgeOverlays(activeSelectedNodes);
    this.sceneManager?.requestRender();
    this.updateCalloutPositions();
  }

  private getActiveSelectedNodeIds(): string[] {
    if (!this.selectedItemId) return [];
    const item = this.itemsById.get(this.selectedItemId);
    if (!item || !item.modeled || item.glbNodeIds.length === 0) return [];
    if (this.occurrenceIndex >= 0 && this.occurrenceIndex < item.glbNodeIds.length) {
      return [this.resolveRuntimeId(item.glbNodeIds[this.occurrenceIndex])];
    }
    return item.glbNodeIds.map((id) => this.resolveRuntimeId(id));
  }

  private applyViewStyleVisuals(): void {
    const isTech = this.viewStyle === 'technical';
    this.visualManager.setTechnicalMode(isTech);
    this.sceneManager?.setBackgroundColor(isTech ? 0xffffff : 0xedf1f6);
    this.syncTechnicalEdgeOverlays(this.getActiveSelectedNodeIds());
    this.sceneManager?.requestRender();
  }

  private syncTechnicalEdgeOverlays(selectedNodeIds: string[]): void {
    const isTech = this.viewStyle === 'technical';
    const selectedSet = new Set(selectedNodeIds);

    if (!isTech) {
      for (const line of this.edgeOverlays.values()) {
        line.visible = false;
      }
      return;
    }

    if (!this.hierarchy) return;
    if (!this.edgeMaterialDefault) {
      this.edgeMaterialDefault = new THREE.LineBasicMaterial({
        color: 0x0f172a,
        transparent: true,
        opacity: 0.78,
      });
    }
    if (!this.edgeMaterialSelected) {
      this.edgeMaterialSelected = new THREE.LineBasicMaterial({
        color: 0x0284c7,
        transparent: false,
      });
    }

    const figureSet = new Set(
      this.figure.visibleParts.map((id) => this.resolveRuntimeId(id))
    );

    for (const part of this.hierarchy.parts.values()) {
      const inFigure = figureSet.has(part.id);
      const isVisible = inFigure && this.visualManager.isPartVisible(part.id);
      const isSelected = selectedSet.has(part.id);

      for (const mesh of part.meshes) {
        let line = this.edgeOverlays.get(mesh);
        if (!isVisible) {
          if (line) line.visible = false;
          continue;
        }
        if (!line) {
          const edgesGeo = new THREE.EdgesGeometry(mesh.geometry, 26);
          line = new THREE.LineSegments(edgesGeo, this.edgeMaterialDefault);
          line.raycast = () => {};
          mesh.add(line);
          this.edgeOverlays.set(mesh, line);
        }
        line.visible = true;
        line.material = isSelected ? this.edgeMaterialSelected : this.edgeMaterialDefault;
      }
    }
  }

  private disposeEdgeOverlays(): void {
    for (const [mesh, line] of this.edgeOverlays.entries()) {
      mesh.remove(line);
      line.geometry.dispose();
    }
    this.edgeOverlays.clear();
    this.edgeMaterialDefault?.dispose();
    this.edgeMaterialSelected?.dispose();
    this.edgeMaterialDefault = null;
    this.edgeMaterialSelected = null;
  }

  private resetToPrintView(animate: boolean): void {
    if (!this.sceneManager) return;
    this.sceneManager.setPrintCamera(
      {
        pos: this.figure.printCamera.pos,
        target: this.figure.printCamera.target,
        up: this.figure.printCamera.up,
        zoom: this.figure.printCamera.zoom,
        projection: this.figure.printCamera.projection ?? 'orthographic',
      },
      animate
    );
    this.syncToolbarState();
  }

  private handleCanvasPick(clientX: number, clientY: number): void {
    if (!this.sceneManager || !this.hierarchy) return;
    const mesh = this.sceneManager.pickMeshAt(clientX, clientY);
    if (!mesh) {
      this.clearSelection();
      return;
    }
    const partId = this.hierarchy.meshToPartId.get(mesh);
    if (!partId) return;
    const item = this.nodeIdToItem.get(partId);
    if (!item) {
      // Clicked a ghosted context part
      this.showToast(`Context part: ${partId.replace(/_/g, ' ')}`);
      return;
    }
    const occIdx = item.glbNodeIds
      .map((id) => this.resolveRuntimeId(id))
      .indexOf(partId);
    this.selectItem(
      item.id,
      occIdx >= 0 && getSteppableOccurrenceCount(item) > 1 ? occIdx : -1,
      true
    );
  }

  private handleCanvasDoubleClick(clientX: number, clientY: number): void {
    if (!this.sceneManager || !this.hierarchy) return;
    const mesh = this.sceneManager.pickMeshAt(clientX, clientY);
    if (!mesh) return;
    const partId = this.hierarchy.meshToPartId.get(mesh);
    if (!partId) return;
    const item = this.nodeIdToItem.get(partId);
    if (!item) return;
    this.selectItem(item.id, -1, true);
    this.focusSelectedIn3D();
  }

  private selectItemByQueryToken(token: string, scrollTable: boolean): void {
    const num = Number(token);
    const match =
      this.figure.items.find((it) => it.id === token) ??
      (Number.isInteger(num) ? this.figure.items.find((it) => it.itemNumber === num) : undefined) ??
      this.figure.items.find((it) => it.partNumber.toLowerCase() === token.toLowerCase());
    if (match) {
      this.selectItem(match.id, -1, scrollTable);
    }
  }

  private selectItem(itemId: string, occIndex = -1, scrollTable = false): void {
    const item = this.itemsById.get(itemId);
    if (!item) return;
    this.selectedItemId = item.id;
    this.occurrenceIndex =
      occIndex >= 0 && getSteppableOccurrenceCount(item) > 1 && occIndex < item.glbNodeIds.length
        ? occIndex
        : -1;

    this.applyVisibilityAndVisuals();
    this.renderSelectedActionBar();
    this.highlightTableSelection(scrollTable);
    this.updateCalloutActiveStyles();
  }

  private clearSelection(): void {
    this.selectedItemId = null;
    this.occurrenceIndex = -1;
    this.applyVisibilityAndVisuals();
    this.renderSelectedActionBar();
    this.highlightTableSelection(false);
    this.updateCalloutActiveStyles();
  }

  private focusSelectedIn3D(): void {
    if (!this.sceneManager || !this.hierarchy) return;
    const nodeIds = this.getActiveSelectedNodeIds();
    const meshes: THREE.Mesh[] = [];
    for (const id of nodeIds) {
      const part = this.hierarchy.parts.get(id);
      if (part) {
        for (const m of part.meshes) {
          if (m.visible) meshes.push(m);
        }
      }
    }
    if (meshes.length > 0) {
      this.sceneManager.focusOnMeshes(meshes, true);
    }
  }

  private toggleIsolateSelected(): void {
    if (!this.selectedItemId) return;
    const item = this.itemsById.get(this.selectedItemId);
    if (!item || !item.modeled) return;
    this.isolatedItemId = this.isolatedItemId === item.id ? null : item.id;
    this.applyVisibilityAndVisuals();
    this.renderSelectedActionBar();
    this.syncToolbarState();
    if (this.isolatedItemId) {
      this.focusSelectedIn3D();
    }
  }

  private toggleHideSelected(): void {
    if (!this.selectedItemId) return;
    const item = this.itemsById.get(this.selectedItemId);
    if (!item || !item.modeled) return;
    if (this.hiddenItemIds.has(item.id)) {
      this.hiddenItemIds.delete(item.id);
    } else {
      this.hiddenItemIds.add(item.id);
      if (this.isolatedItemId === item.id) {
        this.isolatedItemId = null;
      }
    }
    this.applyVisibilityAndVisuals();
    this.renderSelectedActionBar();
    this.renderPartsTable();
    this.syncToolbarState();
  }

  private stepOccurrence(delta: number): void {
    if (!this.selectedItemId) return;
    const item = this.itemsById.get(this.selectedItemId);
    if (!item || getSteppableOccurrenceCount(item) <= 1) return;
    const n = item.glbNodeIds.length;
    if (this.occurrenceIndex < 0) {
      this.occurrenceIndex = delta > 0 ? 0 : n - 1;
    } else {
      this.occurrenceIndex = (this.occurrenceIndex + delta + n) % n;
    }
    this.applyVisibilityAndVisuals();
    this.renderSelectedActionBar();
    this.focusSelectedIn3D();
  }

  private showAllFigureParts(): void {
    this.isolatedItemId = null;
    this.hiddenItemIds.clear();
    this.applyVisibilityAndVisuals();
    this.renderSelectedActionBar();
    this.renderPartsTable();
    this.syncToolbarState();
    this.showToast('All figure parts restored');
  }

  // --- 3D Callout Index Balloons ---

  private rebuildCalloutElements(): void {
    const layer = this.host.querySelector<HTMLElement>('[data-ipc-callouts-layer]');
    if (!layer) return;
    layer.innerHTML = '';
    this.calloutButtons.clear();

    for (const anchor of this.calloutAnchors) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'ipc-callout-balloon';
      btn.textContent = String(anchor.item.itemNumber);
      btn.dataset.itemId = anchor.item.id;
      btn.title = `#${anchor.item.itemNumber} · ${anchor.item.partNumber} — ${anchor.item.nomenclature}`;
      btn.setAttribute(
        'aria-label',
        `Callout ${anchor.item.itemNumber}: ${anchor.item.partNumber} ${anchor.item.nomenclature}`
      );
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        this.selectItem(anchor.item.id, -1, true);
      });
      layer.appendChild(btn);
      this.calloutButtons.set(anchor.item.id, btn);
    }
    this.updateCalloutActiveStyles();
    this.updateCalloutPositions();
  }

  private updateCalloutActiveStyles(): void {
    for (const [itemId, btn] of this.calloutButtons.entries()) {
      btn.classList.toggle('active', itemId === this.selectedItemId);
    }
  }

  private updateCalloutPositions(): void {
    const layer = this.host.querySelector<HTMLElement>('[data-ipc-callouts-layer]');
    const svg = this.host.querySelector<SVGSVGElement>('[data-ipc-leaders-svg]');
    if (!layer || !this.sceneManager || !this.hierarchy) return;

    layer.style.display = this.showCallouts ? 'block' : 'none';
    if (svg) {
      svg.style.display = this.showCallouts && this.showLeaders ? 'block' : 'none';
      if (!this.showCallouts || !this.showLeaders) {
        svg.innerHTML = '';
      }
    }
    if (!this.showCallouts) return;

    const canvasHost = this.host.querySelector<HTMLElement>('[data-ipc-canvas-host]');
    const width = Math.max(1, canvasHost?.clientWidth ?? 800);
    const height = Math.max(1, canvasHost?.clientHeight ?? 600);
    const isCompact = width < 560;
    const minSpacingPx = this.showLeaders ? (isCompact ? 26 : 29) : isCompact ? 30 : 22;

    // Project anchors, giving selected item highest priority so it is never decluttered away.
    const projected: Array<{
      itemId: string;
      ax: number;
      ay: number;
      lx: number;
      ly: number;
      priority: number;
      isSelected: boolean;
    }> = [];

    const box = new THREE.Box3();
    const center = new THREE.Vector3();

    for (const anchor of this.calloutAnchors) {
      const btn = this.calloutButtons.get(anchor.item.id);
      if (!btn) continue;

      const isSelected = anchor.item.id === this.selectedItemId;
      // Pick active occurrence anchor if selected & stepped, otherwise figure default anchor.
      const preferredNodeId =
        isSelected && this.occurrenceIndex >= 0 && anchor.nodeIds[this.occurrenceIndex]
          ? anchor.nodeIds[this.occurrenceIndex]
          : anchor.anchorNodeId;

      const part = this.hierarchy.parts.get(preferredNodeId);
      if (!part || !this.visualManager.isPartVisible(preferredNodeId)) {
        btn.style.display = 'none';
        continue;
      }

      box.makeEmpty();
      for (const m of part.meshes) {
        if (m.visible) box.expandByObject(m);
      }
      if (box.isEmpty()) {
        btn.style.display = 'none';
        continue;
      }

      box.getCenter(center);
      const screen = this.sceneManager.projectWorldToViewport(center);
      if (!screen.visible) {
        btn.style.display = 'none';
        continue;
      }

      projected.push({
        itemId: anchor.item.id,
        ax: screen.x,
        ay: screen.y,
        lx: screen.x,
        ly: screen.y,
        priority: isSelected ? 2 : 1,
        isSelected,
      });
    }

    if (projected.length === 0) {
      if (svg) svg.innerHTML = '';
      return;
    }

    // --- Mode A: IPC Pointer / Leader Lines (labels pushed outside assembly perimeter) ---
    if (this.showLeaders) {
      let bMinX = Infinity;
      let bMaxX = -Infinity;
      let bMinY = Infinity;
      let bMaxY = -Infinity;
      for (const p of projected) {
        if (p.ax < bMinX) bMinX = p.ax;
        if (p.ax > bMaxX) bMaxX = p.ax;
        if (p.ay < bMinY) bMinY = p.ay;
        if (p.ay > bMaxY) bMaxY = p.ay;
      }
      const cx = (bMinX + bMaxX) * 0.5;
      const cy = (bMinY + bMaxY) * 0.5;
      const padX = isCompact ? 36 : 64;
      const padY = isCompact ? 34 : 56;
      const halfW = Math.max(48, (bMaxX - bMinX) * 0.5 + padX);
      const halfH = Math.max(48, (bMaxY - bMinY) * 0.5 + padY);

      const safeLeft = isCompact ? 20 : 28;
      const safeRight = width - (isCompact ? 20 : 28);
      const safeTop = isCompact ? 92 : 62;
      const safeBottom = height - (isCompact ? 68 : 76);

      const clampLabel = (p: { lx: number; ly: number }): void => {
        p.lx = Math.max(safeLeft, Math.min(safeRight, p.lx));
        p.ly = Math.max(safeTop, Math.min(safeBottom, p.ly));
      };

      // Initial radial projection onto expanded perimeter box around the assembly silhouette.
      for (let i = 0; i < projected.length; i += 1) {
        const p = projected[i];
        let dx = p.ax - cx;
        let dy = p.ay - cy;
        if (Math.hypot(dx, dy) < 12) {
          // Deterministic fan-out for parts sitting right at the assembly centroid
          const angle = -Math.PI * 0.5 + (i % 6) * 0.55;
          dx = Math.cos(angle);
          dy = Math.sin(angle);
        }
        const tx = Math.abs(dx) > 1e-4 ? halfW / Math.abs(dx) : Infinity;
        const ty = Math.abs(dy) > 1e-4 ? halfH / Math.abs(dy) : Infinity;
        const scale = Math.min(tx, ty);
        p.lx = cx + dx * scale;
        p.ly = cy + dy * scale;
        clampLabel(p);
      }

      // Fast iterative repulsion so perimeter callout numbers never stack on top of one another.
      const relaxDist = minSpacingPx + 2;
      const relaxDistSq = relaxDist * relaxDist;
      for (let iter = 0; iter < 10; iter += 1) {
        for (let i = 0; i < projected.length; i += 1) {
          const a = projected[i];
          for (let j = i + 1; j < projected.length; j += 1) {
            const b = projected[j];
            let dx = b.lx - a.lx;
            let dy = b.ly - a.ly;
            let distSq = dx * dx + dy * dy;
            if (distSq < relaxDistSq) {
              if (distSq < 1e-3) {
                dx = 1;
                dy = 0.5;
                distSq = 1.25;
              }
              const dist = Math.sqrt(distSq);
              const push = (relaxDist - dist) * 0.52;
              const nx = dx / dist;
              const ny = dy / dist;
              a.lx -= nx * push;
              a.ly -= ny * push;
              b.lx += nx * push;
              b.ly += ny * push;
              clampLabel(a);
              clampLabel(b);
            }
          }
        }
      }

      projected.sort((a, b) => b.priority - a.priority);
      const placed: typeof projected = [];
      const minDistSq = (minSpacingPx - 4) * (minSpacingPx - 4);

      for (const p of projected) {
        const btn = this.calloutButtons.get(p.itemId);
        if (!btn) continue;
        let overlaps = false;
        if (p.priority < 2) {
          for (const q of placed) {
            const dx = p.lx - q.lx;
            const dy = p.ly - q.ly;
            if (dx * dx + dy * dy < minDistSq) {
              overlaps = true;
              break;
            }
          }
        }
        if (overlaps) {
          btn.style.display = 'none';
        } else {
          placed.push(p);
          btn.classList.add('ipc-leader-label');
          btn.style.display = 'flex';
          btn.style.transform = `translate(-50%, -50%) translate3d(${p.lx.toFixed(1)}px, ${p.ly.toFixed(1)}px, 0)`;
        }
      }

      // Render crisp SVG leader lines (white halo + dark ink line + surface anchor dot).
      // Draw non-selected first so the active selected leader line always sits on top.
      if (svg) {
        svg.setAttribute('viewBox', `0 0 ${width} ${height}`);
        const drawOrder = [...placed].sort((a, b) => Number(a.isSelected) - Number(b.isSelected));
        const partsSvg: string[] = [];
        for (const p of drawOrder) {
          const dist = Math.hypot(p.lx - p.ax, p.ly - p.ay);
          const side = p.lx >= p.ax ? 1 : -1;
          const tail = dist > 26 ? 12 : 0;
          const ex = p.lx - side * tail;
          const ey = p.ly;
          const pts =
            tail > 0
              ? `${p.ax.toFixed(1)},${p.ay.toFixed(1)} ${ex.toFixed(1)},${ey.toFixed(1)} ${p.lx.toFixed(1)},${p.ly.toFixed(1)}`
              : `${p.ax.toFixed(1)},${p.ay.toFixed(1)} ${p.lx.toFixed(1)},${p.ly.toFixed(1)}`;
          const cls = p.isSelected ? ' selected' : '';
          partsSvg.push(
            `<g class="ipc-leader-group${cls}">` +
              `<polyline class="ipc-leader-halo" points="${pts}" />` +
              `<polyline class="ipc-leader-line" points="${pts}" />` +
              `<circle class="ipc-leader-dot-halo" cx="${p.ax.toFixed(1)}" cy="${p.ay.toFixed(1)}" r="4.0" />` +
              `<circle class="ipc-leader-dot" cx="${p.ax.toFixed(1)}" cy="${p.ay.toFixed(1)}" r="2.4" />` +
              `</g>`
          );
        }
        svg.innerHTML = partsSvg.join('');
      }
      return;
    }

    // --- Mode B: Direct On-Part Centroid Pins ---
    projected.sort((a, b) => b.priority - a.priority);
    const placed: Array<{ x: number; y: number }> = [];
    const minDistSq = minSpacingPx * minSpacingPx;

    for (const p of projected) {
      const btn = this.calloutButtons.get(p.itemId);
      if (!btn) continue;
      let overlaps = false;
      if (p.priority < 2) {
        for (const q of placed) {
          const dx = p.ax - q.x;
          const dy = p.ay - q.y;
          if (dx * dx + dy * dy < minDistSq) {
            overlaps = true;
            break;
          }
        }
      }
      if (overlaps) {
        btn.style.display = 'none';
      } else {
        placed.push({ x: p.ax, y: p.ay });
        btn.classList.remove('ipc-leader-label');
        btn.style.display = 'flex';
        btn.style.transform = `translate(-50%, -50%) translate3d(${p.ax.toFixed(1)}px, ${p.ay.toFixed(1)}px, 0)`;
      }
    }
  }

  // --- DOM Rendering & Event Wiring ---

  private renderShellSkeleton(): void {
    this.host.innerHTML = `
      <div class="ipc-shell" data-mobile-pane="diagram">
        <header class="ipc-topbar">
          <div class="ipc-topbar-left">
            <button class="btn btn-sm" data-ipc-nav="library" title="Back to 3D Model Library">
              ${icons.arrowLeft(14)} <span class="hide-mobile">Library</span>
            </button>
            <span class="ipc-badge">3D IPC</span>
            <div class="ipc-engine-title">
              <strong>${escapeHtml(this.entry.name)}</strong>
              <span class="ipc-pub-meta" data-ipc-pub-meta></span>
            </div>
          </div>

          <div class="ipc-topbar-center">
            <button class="btn btn-sm" data-ipc-prev title="Previous IPC Figure">‹</button>
            <select class="ipc-figure-select" data-ipc-figure-select aria-label="Select IPC Figure"></select>
            <button class="btn btn-sm" data-ipc-next title="Next IPC Figure">›</button>
          </div>

          <div class="ipc-topbar-right">
            <button class="btn btn-sm hide-mobile" data-ipc-open-viewer title="Open full 3D Engine Viewer">
              ${icons.cube(14)} Full 3D Viewer
            </button>
            <button class="btn btn-sm" data-ipc-share title="Copy deep-link URL to this IPC figure">
              ${icons.share(14)} <span class="hide-mobile">Copy Link</span>
            </button>
          </div>
        </header>

        <div class="ipc-disclaimer-bar" data-ipc-disclaimer role="note"></div>

        <div class="ipc-mobile-tabs" role="tablist" aria-label="IPC view mode">
          <button class="ipc-mobile-tab active" data-mobile-tab="diagram" role="tab" aria-selected="true">
            ${icons.cube(14)} 3D Diagram
          </button>
          <button class="ipc-mobile-tab" data-mobile-tab="table" role="tab" aria-selected="false">
            ${icons.layers(14)} Parts Table (<span data-ipc-item-count>0</span>)
          </button>
        </div>

        <div class="ipc-split">
          <section class="ipc-stage" aria-label="Interactive 3D IPC Diagram">
            <div class="ipc-canvas-host" data-ipc-canvas-host></div>
            <svg class="ipc-leaders-svg" data-ipc-leaders-svg aria-hidden="true"></svg>
            <div class="ipc-callouts-layer" data-ipc-callouts-layer></div>

            <div class="ipc-stage-toolbar">
              <button class="btn btn-sm" data-ipc-reset-print title="Reset to exact orthographic print orientation">
                ${icons.reset(14)} Print View
              </button>
              <button class="btn btn-sm" data-ipc-toggle-proj title="Switch Orthographic / Perspective projection">
                Ortho
              </button>
              <button class="btn btn-sm" data-ipc-toggle-style title="Switch Shaded PBR / Technical Line illustration">
                Technical Line
              </button>
              <button class="btn btn-sm active" data-ipc-toggle-callouts title="Toggle 3D callout index numbers">
                Callouts
              </button>
              <button class="btn btn-sm active" data-ipc-toggle-leaders title="Toggle IPC pointer leader lines vs on-part pins">
                Leader Lines
              </button>
              <button class="btn btn-sm" data-ipc-toggle-context title="Toggle ghosted surrounding engine context">
                Context
              </button>
              <button class="btn btn-sm hidden" data-ipc-show-all title="Restore all hidden or isolated parts">
                Show All
              </button>
            </div>

            <div class="ipc-explode-bar">
              <button class="btn btn-sm" data-ipc-snap-assembled>Assembled</button>
              <label class="ipc-explode-slider-wrap">
                <span class="ipc-explode-label">Explode</span>
                <input
                  type="range"
                  min="0"
                  max="100"
                  step="1"
                  value="85"
                  data-ipc-explode-slider
                  aria-label="Assembled to Figure-Exploded slider"
                />
                <span class="ipc-explode-pct" data-ipc-explode-pct>85%</span>
              </label>
              <button class="btn btn-sm" data-ipc-snap-exploded>Exploded</button>
            </div>

            <div class="loading-overlay" data-ipc-loading>
              <div class="loading-card">
                <div style="font-weight:700;margin-bottom:4px;">Loading Shared O-320-D2J 3D Asset…</div>
                <div style="font-size:0.78rem;color:var(--text-muted);" data-ipc-progress-text>Preparing…</div>
                <div class="progress-track">
                  <div class="progress-fill" data-ipc-progress-fill style="width:6%;"></div>
                </div>
              </div>
            </div>

            <div class="toast" data-ipc-toast role="status" aria-live="polite"></div>
          </section>

          <aside class="ipc-table-pane" aria-label="Synchronized IPC Parts Table">
            <div class="ipc-figure-meta" data-ipc-figure-meta></div>

            <div class="ipc-selected-bar hidden" data-ipc-selected-bar></div>

            <div class="ipc-table-controls">
              <input
                type="search"
                class="ipc-search-input"
                placeholder="Filter callout #, P/N, or nomenclature…"
                data-ipc-search
                aria-label="Filter parts table"
              />
              <div class="ipc-filter-pills">
                <button class="pill active" data-ipc-filter="all">All</button>
                <button class="pill" data-ipc-filter="modeled">Modeled</button>
                <button class="pill" data-ipc-filter="catalog-only">Catalog only</button>
              </div>
            </div>

            <div class="ipc-table-scroll" data-ipc-table-scroll>
              <table class="ipc-table">
                <thead>
                  <tr>
                    <th style="width:42px;">#</th>
                    <th style="width:76px;">IPC Ref</th>
                    <th style="width:112px;">Part No.</th>
                    <th>Nomenclature</th>
                    <th style="width:46px;text-align:right;">Qty</th>
                  </tr>
                </thead>
                <tbody data-ipc-tbody></tbody>
              </table>
            </div>
          </aside>
        </div>
      </div>
    `;
  }

  private renderFigureHeader(): void {
    const pubMeta = this.host.querySelector<HTMLElement>('[data-ipc-pub-meta]');
    if (pubMeta) {
      pubMeta.textContent = `${this.figure.sourceLocator.publication} · ATA ${this.figure.ataSection} · ${this.figure.sourceLocator.figure}`;
    }

    const select = this.host.querySelector<HTMLSelectElement>('[data-ipc-figure-select]');
    if (select) {
      select.innerHTML = this.figures
        .map(
          (f, idx) =>
            `<option value="${escapeHtml(f.figureId)}" ${
              f.figureId === this.figure.figureId ? 'selected' : ''
            }>${idx + 1}/${this.figures.length} · ATA ${escapeHtml(f.ataSection)} — ${escapeHtml(
              f.title
            )}</option>`
        )
        .join('');
    }

    const disclaimer = this.host.querySelector<HTMLElement>('[data-ipc-disclaimer]');
    if (disclaimer) {
      disclaimer.innerHTML = `
        <strong>Educational Reference Only:</strong>
        <span>${escapeHtml(this.figure.disclaimer)}</span>
      `;
    }

    const meta = this.host.querySelector<HTMLElement>('[data-ipc-figure-meta]');
    if (meta) {
      const modeledCount = this.figure.items.filter((i) => i.modeled).length;
      const catalogCount = this.figure.items.length - modeledCount;
      const refsHtml = (this.figure.sourceLocator.references ?? [])
        .map(
          (r) =>
            `<span class="ipc-ref-chip">${escapeHtml(r.section)} ${escapeHtml(
              r.figure
            )} (pp. ${r.diagramPage}–${r.partsListPage})</span>`
        )
        .join('');
      meta.innerHTML = `
        <div class="ipc-figure-title-row">
          <div>
            <h2>${escapeHtml(this.figure.title)}</h2>
            ${
              this.figure.subtitle
                ? `<div class="ipc-figure-sub">${escapeHtml(this.figure.subtitle)}</div>`
                : ''
            }
          </div>
          <span class="ipc-ata-pill">ATA ${escapeHtml(this.figure.ataSection)}</span>
        </div>
        <div class="ipc-ref-row">
          <span class="ipc-ref-chip strong">${escapeHtml(this.figure.sourceLocator.publication)} (${escapeHtml(
            this.figure.sourceLocator.revision
          )})</span>
          ${refsHtml}
        </div>
        <div class="ipc-scope-row">
          <span>${escapeHtml(this.figure.figureScope?.label ?? 'Full-engine assembly')}</span>
          <span class="ipc-counts">${modeledCount} modeled · ${catalogCount} catalog-only</span>
        </div>
      `;
    }

    const itemCountEl = this.host.querySelector<HTMLElement>('[data-ipc-item-count]');
    if (itemCountEl) {
      itemCountEl.textContent = String(this.figure.items.length);
    }
  }

  private renderSelectedActionBar(): void {
    const bar = this.host.querySelector<HTMLElement>('[data-ipc-selected-bar]');
    if (!bar) return;
    if (!this.selectedItemId) {
      bar.classList.add('hidden');
      bar.innerHTML = '';
      return;
    }
    const item = this.itemsById.get(this.selectedItemId);
    if (!item) {
      bar.classList.add('hidden');
      return;
    }

    const isHidden = this.hiddenItemIds.has(item.id);
    const isIsolated = this.isolatedItemId === item.id;
    const occCount = getSteppableOccurrenceCount(item);
    const occLabel =
      this.occurrenceIndex >= 0
        ? `${this.occurrenceIndex + 1} / ${occCount}`
        : `All ${occCount} shown`;

    bar.classList.remove('hidden');
    bar.innerHTML = `
      <div class="ipc-sel-top">
        <div class="ipc-sel-identity">
          <span class="ipc-balloon-mini">${item.itemNumber}</span>
          <div>
            <div class="ipc-sel-pn">
              <code>${escapeHtml(item.partNumber)}</code>
              <span class="ipc-sel-ref">${escapeHtml(item.figureCallout)}</span>
              <span class="ipc-tier-badge tier-${escapeHtml(item.evidenceTier)}">${escapeHtml(
                item.evidenceTier
              )}</span>
              ${
                !item.modeled
                  ? `<span class="ipc-catalog-badge">Catalog only</span>`
                  : ''
              }
            </div>
            <div class="ipc-sel-name">${escapeHtml(item.nomenclature)} · Qty/Assy: <strong>${escapeHtml(
              String(item.qtyPerAssy)
            )}</strong>${
              item.modeled && describeShownInView(item)
                ? ` · <strong>${escapeHtml(describeShownInView(item) ?? '')}</strong>`
                : ''
            }</div>
            ${item.notes ? `<div class="ipc-sel-note">${escapeHtml(item.notes)}</div>` : ''}
          </div>
        </div>
        <button class="btn btn-sm" data-sel-clear title="Clear selection">✕</button>
      </div>
      ${
        item.modeled
          ? `
        <div class="ipc-sel-actions">
          <button class="btn btn-sm btn-primary" data-sel-focus>Focus</button>
          <button class="btn btn-sm ${isIsolated ? 'active' : ''}" data-sel-isolate>
            ${isIsolated ? 'Un-isolate' : 'Isolate'}
          </button>
          <button class="btn btn-sm ${isHidden ? 'active' : ''}" data-sel-hide>
            ${isHidden ? 'Show' : 'Hide'}
          </button>
          ${
            occCount > 1
              ? `
            <div class="ipc-occ-stepper" aria-label="Step through installed occurrences">
              <button class="btn btn-sm" data-occ-prev title="Previous occurrence">◀</button>
              <button class="btn btn-sm" data-occ-all title="Highlight all occurrences">${occLabel}</button>
              <button class="btn btn-sm" data-occ-next title="Next occurrence">▶</button>
            </div>
          `
              : ''
          }
        </div>
      `
          : `
        <div class="ipc-sel-catalog-msg">
          Small hardware or catalog-only item — listed for exact PC-O-320-D2J crosswalk completeness and not individually modeled in the 3D engine GLB.
        </div>
      `
      }
    `;

    bar.querySelector('[data-sel-clear]')?.addEventListener('click', () => this.clearSelection());
    bar.querySelector('[data-sel-focus]')?.addEventListener('click', () => {
      this.setMobilePane('diagram');
      this.focusSelectedIn3D();
    });
    bar.querySelector('[data-sel-isolate]')?.addEventListener('click', () => this.toggleIsolateSelected());
    bar.querySelector('[data-sel-hide]')?.addEventListener('click', () => this.toggleHideSelected());
    bar.querySelector('[data-occ-prev]')?.addEventListener('click', () => this.stepOccurrence(-1));
    bar.querySelector('[data-occ-next]')?.addEventListener('click', () => this.stepOccurrence(1));
    bar.querySelector('[data-occ-all]')?.addEventListener('click', () => {
      this.occurrenceIndex = -1;
      this.applyVisibilityAndVisuals();
      this.renderSelectedActionBar();
      this.focusSelectedIn3D();
    });
  }

  private renderPartsTable(): void {
    const tbody = this.host.querySelector<HTMLElement>('[data-ipc-tbody]');
    if (!tbody) return;

    const q = this.searchQuery.trim().toLowerCase();
    const filtered = this.figure.items.filter((item) => {
      if (this.statusFilter === 'modeled' && !item.modeled) return false;
      if (this.statusFilter === 'catalog-only' && item.modeled) return false;
      if (q) {
        const hay = `${item.itemNumber} ${item.figureCallout} ${item.partNumber} ${item.nomenclature} ${
          item.notes ?? ''
        }`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    if (filtered.length === 0) {
      tbody.innerHTML = `
        <tr>
          <td colspan="5" style="text-align:center;padding:24px;color:var(--text-muted);">
            No IPC rows match "${escapeHtml(this.searchQuery)}".
          </td>
        </tr>
      `;
      return;
    }

    tbody.innerHTML = filtered
      .map((item) => {
        const isSelected = item.id === this.selectedItemId;
        const isHidden = this.hiddenItemIds.has(item.id);
        const indentPad = (item.indent ?? 0) * 14;
        const occBadge =
          item.modeled && getSteppableOccurrenceCount(item) > 1
            ? `<span class="ipc-occ-chip" title="${getSteppableOccurrenceCount(item)} shown in this view (Qty/Assy ${escapeHtml(String(item.qtyPerAssy))})">×${getSteppableOccurrenceCount(item)} shown</span>`
            : '';
        const statusChip = item.modeled
          ? `<span class="ipc-tier-badge tier-${escapeHtml(item.evidenceTier)}">${escapeHtml(
              item.evidenceTier
            )}</span>`
          : `<span class="ipc-catalog-badge">Catalog only</span>`;

        return `
          <tr
            class="ipc-row ${isSelected ? 'selected' : ''} ${!item.modeled ? 'catalog-only' : ''} ${
              isHidden ? 'is-hidden' : ''
            }"
            data-ipc-row-id="${escapeHtml(item.id)}"
            tabindex="0"
          >
            <td>
              <span class="ipc-balloon-mini ${!item.modeled ? 'muted' : ''}">${item.itemNumber}</span>
            </td>
            <td class="ipc-col-ref">${escapeHtml(item.figureCallout)}</td>
            <td class="ipc-col-pn"><code>${escapeHtml(item.partNumber)}</code></td>
            <td>
              <div class="ipc-col-name" style="padding-left:${indentPad}px;">
                ${item.indent ? '<span class="ipc-indent-dot">·</span> ' : ''}${escapeHtml(
                  item.nomenclature
                )}
              </div>
              <div class="ipc-col-tags" style="padding-left:${indentPad}px;">
                ${statusChip}
                ${occBadge}
                ${isHidden ? '<span class="ipc-hidden-chip">Hidden</span>' : ''}
              </div>
            </td>
            <td class="ipc-col-qty">${escapeHtml(String(item.qtyPerAssy))}</td>
          </tr>
        `;
      })
      .join('');

    tbody.querySelectorAll<HTMLTableRowElement>('tr[data-ipc-row-id]').forEach((row) => {
      const activate = () => {
        const id = row.dataset.ipcRowId;
        if (!id) return;
        this.selectItem(id, -1, false);
      };
      row.addEventListener('click', activate);
      row.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          activate();
        }
      });
    });
  }

  private highlightTableSelection(scrollIntoView: boolean): void {
    const tbody = this.host.querySelector<HTMLElement>('[data-ipc-tbody]');
    if (!tbody) return;
    let activeRow: HTMLElement | null = null;
    tbody.querySelectorAll<HTMLElement>('tr[data-ipc-row-id]').forEach((row) => {
      const match = row.dataset.ipcRowId === this.selectedItemId;
      row.classList.toggle('selected', match);
      if (match) activeRow = row;
    });
    if (scrollIntoView && activeRow) {
      (activeRow as HTMLElement).scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  }

  private syncExplodeUi(): void {
    const slider = this.host.querySelector<HTMLInputElement>('[data-ipc-explode-slider]');
    const pct = this.host.querySelector<HTMLElement>('[data-ipc-explode-pct]');
    const rounded = Math.round(this.explodeFactor * 100);
    if (slider) slider.value = String(rounded);
    if (pct) pct.textContent = `${rounded}%`;
  }

  private syncToolbarState(): void {
    const projBtn = this.host.querySelector<HTMLButtonElement>('[data-ipc-toggle-proj]');
    if (projBtn) {
      const isOrtho = (this.sceneManager?.projectionMode ?? 'orthographic') === 'orthographic';
      projBtn.textContent = isOrtho ? 'Ortho' : 'Persp';
      projBtn.classList.toggle('active', isOrtho);
    }

    const styleBtn = this.host.querySelector<HTMLButtonElement>('[data-ipc-toggle-style]');
    if (styleBtn) {
      const isTech = this.viewStyle === 'technical';
      styleBtn.textContent = isTech ? 'Shaded 3D' : 'Technical Line';
      styleBtn.classList.toggle('active', isTech);
    }

    const calloutBtn = this.host.querySelector<HTMLButtonElement>('[data-ipc-toggle-callouts]');
    if (calloutBtn) {
      calloutBtn.classList.toggle('active', this.showCallouts);
    }

    const leadersBtn = this.host.querySelector<HTMLButtonElement>('[data-ipc-toggle-leaders]');
    if (leadersBtn) {
      leadersBtn.classList.toggle('active', this.showCallouts && this.showLeaders);
    }

    const ctxBtn = this.host.querySelector<HTMLButtonElement>('[data-ipc-toggle-context]');
    if (ctxBtn) {
      ctxBtn.classList.toggle('active', this.showContext);
    }

    const showAllBtn = this.host.querySelector<HTMLButtonElement>('[data-ipc-show-all]');
    if (showAllBtn) {
      const anyModified = this.isolatedItemId !== null || this.hiddenItemIds.size > 0;
      showAllBtn.classList.toggle('hidden', !anyModified);
    }

    this.syncExplodeUi();
  }

  private setMobilePane(pane: MobilePane): void {
    this.mobilePane = pane;
    const shell = this.host.querySelector<HTMLElement>('.ipc-shell');
    if (shell) shell.dataset.mobilePane = pane;
    this.host.querySelectorAll<HTMLButtonElement>('[data-mobile-tab]').forEach((btn) => {
      const active = btn.dataset.mobileTab === pane;
      btn.classList.toggle('active', active);
      btn.setAttribute('aria-selected', String(active));
    });
    if (pane === 'diagram') {
      requestAnimationFrame(() => {
        this.sceneManager?.requestRender();
        this.updateCalloutPositions();
      });
    }
  }

  private bindControls(): void {
    this.host.querySelector('[data-ipc-nav="library"]')?.addEventListener('click', () => {
      this.onNavigateLibrary();
    });
    this.host.querySelector('[data-ipc-open-viewer]')?.addEventListener('click', () => {
      this.onOpenFullViewer(this.entry.id);
    });

    // Figure pager & dropdown
    this.host.querySelector<HTMLSelectElement>('[data-ipc-figure-select]')?.addEventListener('change', (e) => {
      const figId = (e.target as HTMLSelectElement).value;
      if (figId && figId !== this.figure.figureId) {
        this.onSelectFigure(figId);
      }
    });
    this.host.querySelector('[data-ipc-prev]')?.addEventListener('click', () => {
      const idx = this.figures.findIndex((f) => f.figureId === this.figure.figureId);
      const nextIdx = (idx - 1 + this.figures.length) % this.figures.length;
      this.onSelectFigure(this.figures[nextIdx].figureId);
    });
    this.host.querySelector('[data-ipc-next]')?.addEventListener('click', () => {
      const idx = this.figures.findIndex((f) => f.figureId === this.figure.figureId);
      const nextIdx = (idx + 1) % this.figures.length;
      this.onSelectFigure(this.figures[nextIdx].figureId);
    });

    // Share deep link
    this.host.querySelector('[data-ipc-share]')?.addEventListener('click', () => {
      const selectedItem = this.selectedItemId ? this.itemsById.get(this.selectedItemId) : null;
      const url = buildIpcShareUrl({
        baseHref: window.location.href,
        figure: this.figure,
        selectedItemNumber: selectedItem?.itemNumber ?? null,
        explode: this.explodeFactor,
        style: this.viewStyle,
        callouts: this.showCallouts,
        leaders: this.showLeaders,
        context: this.showContext,
        camera: this.sceneManager?.getCameraState(),
      });
      if (navigator.clipboard?.writeText) {
        navigator.clipboard
          .writeText(url)
          .then(() => this.showToast('IPC deep link copied to clipboard'))
          .catch(() => this.showToast('Deep link ready in address bar'));
      } else {
        this.showToast('Deep link ready');
      }
      window.history.replaceState(null, '', new URL(url).hash);
    });

    // Stage toolbar
    this.host.querySelector('[data-ipc-reset-print]')?.addEventListener('click', () => {
      this.resetToPrintView(true);
      this.showToast('Reset to orthographic print orientation');
    });
    this.host.querySelector('[data-ipc-toggle-proj]')?.addEventListener('click', () => {
      if (!this.sceneManager) return;
      const next = this.sceneManager.projectionMode === 'orthographic' ? 'perspective' : 'orthographic';
      this.sceneManager.setProjection(next);
      this.syncToolbarState();
      this.showToast(`Projection: ${next}`);
    });
    this.host.querySelector('[data-ipc-toggle-style]')?.addEventListener('click', () => {
      this.viewStyle = this.viewStyle === 'shaded' ? 'technical' : 'shaded';
      this.applyViewStyleVisuals();
      this.syncToolbarState();
      this.showToast(
        this.viewStyle === 'technical' ? 'Technical Line illustration view' : 'Shaded PBR 3D view'
      );
    });
    this.host.querySelector('[data-ipc-toggle-callouts]')?.addEventListener('click', () => {
      this.showCallouts = !this.showCallouts;
      this.syncToolbarState();
      this.updateCalloutPositions();
    });
    this.host.querySelector('[data-ipc-toggle-leaders]')?.addEventListener('click', () => {
      if (!this.showCallouts) {
        this.showCallouts = true;
        this.showLeaders = true;
      } else {
        this.showLeaders = !this.showLeaders;
      }
      this.syncToolbarState();
      this.updateCalloutPositions();
      this.showToast(this.showLeaders ? 'IPC leader-line pointers enabled' : 'Direct on-part pins enabled');
    });
    this.host.querySelector('[data-ipc-toggle-context]')?.addEventListener('click', () => {
      this.showContext = !this.showContext;
      this.applyVisibilityAndVisuals();
      this.syncToolbarState();
      this.showToast(this.showContext ? 'Ghosted engine context shown' : 'Engine context hidden');
    });
    this.host.querySelector('[data-ipc-show-all]')?.addEventListener('click', () => {
      this.showAllFigureParts();
    });

    // Explode slider + snap buttons
    this.host.querySelector<HTMLInputElement>('[data-ipc-explode-slider]')?.addEventListener('input', (e) => {
      const val = Number((e.target as HTMLInputElement).value) / 100;
      this.applyExplode(val);
    });
    this.host.querySelector('[data-ipc-snap-assembled]')?.addEventListener('click', () => {
      this.applyExplode(0);
    });
    this.host.querySelector('[data-ipc-snap-exploded]')?.addEventListener('click', () => {
      this.applyExplode(1);
    });

    // Search & status filters
    this.host.querySelector<HTMLInputElement>('[data-ipc-search]')?.addEventListener('input', (e) => {
      this.searchQuery = (e.target as HTMLInputElement).value;
      this.renderPartsTable();
    });
    this.host.querySelectorAll<HTMLButtonElement>('[data-ipc-filter]').forEach((btn) => {
      btn.addEventListener('click', () => {
        this.statusFilter = (btn.dataset.ipcFilter as StatusFilter) ?? 'all';
        this.host.querySelectorAll<HTMLButtonElement>('[data-ipc-filter]').forEach((b) => {
          b.classList.toggle('active', b === btn);
        });
        this.renderPartsTable();
      });
    });

    // Mobile tab switcher
    this.host.querySelectorAll<HTMLButtonElement>('[data-mobile-tab]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const pane = (btn.dataset.mobileTab as MobilePane) ?? 'diagram';
        this.setMobilePane(pane);
      });
    });

    // Keep pipeline callback referenced if needed for future header shortcut
    void this.onNavigatePipeline;
    void this.mobilePane;
  }

  private showToast(message: string): void {
    const el = this.host.querySelector<HTMLElement>('[data-ipc-toast]');
    if (!el) return;
    el.textContent = message;
    el.classList.add('visible');
    if (this.toastTimer !== null) window.clearTimeout(this.toastTimer);
    this.toastTimer = window.setTimeout(() => {
      el.classList.remove('visible');
    }, 2200);
  }
}
