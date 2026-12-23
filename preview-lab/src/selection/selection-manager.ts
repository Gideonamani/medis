import * as THREE from 'three';
import { capWriters, isClosed, removeCapWriter } from '../scene/section-caps.ts';
import type { VisualizationMode } from '../types/scene-state.ts';
import type { EngineeringHierarchy } from '../types/viewer.ts';
import { isHardwarePart } from './hierarchy-resolver.ts';

interface MaterialRecord {
  original: THREE.Material | THREE.Material[];
}

export interface LinesPalette {
  /** Opaque matte fill matching the active theme surface (paper white or dark slate). */
  fill: number;
  /** Fill tint for selected parts. */
  selectedFill: number;
  /** Emissive tint for selected parts. */
  selectedEmissive: number;
  /** Default feature-edge ink color. */
  edge: number;
  /** Accent edge color for selected parts. */
  selectedEdge: number;
  /** Default edge opacity (defaults to 0.88). */
  edgeOpacity?: number;
}

export const LIGHT_LINES_PALETTE: LinesPalette = {
  fill: 0xf8fafc,
  selectedFill: 0xbae6fd,
  selectedEmissive: 0x0284c7,
  edge: 0x0f172a,
  selectedEdge: 0x0284c7,
  edgeOpacity: 0.88,
};

export const DARK_LINES_PALETTE: LinesPalette = {
  fill: 0x0f172a,
  selectedFill: 0x1e3a5f,
  selectedEmissive: 0x0284c7,
  edge: 0xe2e8f0,
  selectedEdge: 0x38bdf8,
  edgeOpacity: 0.85,
};

const EDGE_THRESHOLD_ANGLE = 26;
const LINE_ART_KEY_BIT = 1 << 4;

/**
 * Non-destructive visual state controller for selection highlighting, translucency,
 * X-ray, hidden-line-removed Lines/technical mode, isolation, visibility, and section clipping planes.
 *
 * Original materials from the GLB are preserved untouched in `originals` and
 * restored whenever highlighting or overrides are cleared.
 */
export class SelectionVisualManager {
  private hierarchy: EngineeringHierarchy | null = null;
  private readonly originals = new Map<THREE.Mesh, MaterialRecord>();
  /**
   * Changed looks, made once per loaded material and state and then reused. Making them afresh on
   * every change (one per mesh) stalled the page for up to a second on large models.
   */
  private readonly variants = new Map<THREE.Material, Map<number, THREE.Material>>();
  private readonly edgeOverlays = new Map<THREE.Mesh, THREE.LineSegments>();
  private edgeMaterialDefault: THREE.LineBasicMaterial | null = null;
  private edgeMaterialSelected: THREE.LineBasicMaterial | null = null;
  private edgeOverlayFilter: ((partId: string) => boolean) | null = null;

  private selectedPartIds = new Set<string>();
  private hiddenPartIds = new Set<string>();
  private translucentPartIds = new Set<string>();
  /** Told when see-through surfaces come onto the screen or leave it. */
  onSeeThrough: ((on: boolean) => void) | null = null;
  private seeThrough = false;
  private isolatedPartIds: Set<string> | null = null;
  private motionParts: Set<string> | null = null;
  private focusedSystemIds: Set<string> | null = null;
  private peeledPartIds = new Set<string>();
  private hideHardware = false;
  private vizMode: VisualizationMode = 'solid';
  private technicalMode = false;
  private linesPalette: LinesPalette = LIGHT_LINES_PALETTE;
  private clippingPlanes: THREE.Plane[] = [];
  /** In a lesson: the outer parts X-ray fades, and the mechanisms its cut leaves whole. */
  private coverIds: ReadonlySet<string> | null = null;
  private wholeIds: ReadonlySet<string> | null = null;
  private capMeshes = new Map<THREE.Mesh, THREE.Mesh[]>();
  private closedParts = new Map<string, boolean>();

  attachHierarchy(hierarchy: EngineeringHierarchy): void {
    this.dispose();
    this.hierarchy = hierarchy;
    for (const part of hierarchy.parts.values()) {
      for (const mesh of part.meshes) {
        this.originals.set(mesh, { original: mesh.material });
      }
    }
  }

  setSelection(partIds: Iterable<string>): void {
    this.selectedPartIds = new Set(partIds);
    this.refresh();
  }

  setVisibilityState(state: {
    hidden: ReadonlySet<string>;
    translucent: ReadonlySet<string>;
    isolated: ReadonlySet<string> | null;
  }): void {
    this.hiddenPartIds = new Set(state.hidden);
    this.translucentPartIds = new Set(state.translucent);
    this.isolatedPartIds = state.isolated ? new Set(state.isolated) : null;
    this.refresh();
  }

  /** Independent Explorer filters; changing or clearing these never edits visibility history. */
  setExplorerState(state: {
    motionPartIds?: Iterable<string> | null;
    systemPartIds: Iterable<string> | null;
    peeledPartIds: Iterable<string>;
    hideHardware: boolean;
    coverIds?: Iterable<string> | null;
    wholeIds?: Iterable<string> | null;
  }): void {
    this.coverIds = state.coverIds ? new Set(state.coverIds) : null;
    this.wholeIds = state.wholeIds ? new Set(state.wholeIds) : null;
    this.motionParts = state.motionPartIds ? new Set(state.motionPartIds) : null;
    this.focusedSystemIds = state.systemPartIds === null ? null : new Set(state.systemPartIds);
    this.peeledPartIds = new Set(state.peeledPartIds);
    this.hideHardware = state.hideHardware;
    this.refresh();
  }

  setVisualizationMode(mode: VisualizationMode): void {
    if (this.vizMode === mode) return;
    this.vizMode = mode;
    this.refresh();
  }

  setTechnicalMode(enabled: boolean): void {
    if (this.technicalMode === enabled) return;
    this.technicalMode = enabled;
    this.refresh();
  }

  /**
   * Updates the surface fill and ink colors used by Lines / technical drawing mode
   * (for example, switching between light paper and dark slate themes).
   */
  setLinesPalette(palette: LinesPalette): void {
    const prev = this.linesPalette;
    const same =
      prev.fill === palette.fill &&
      prev.selectedFill === palette.selectedFill &&
      prev.selectedEmissive === palette.selectedEmissive &&
      prev.edge === palette.edge &&
      prev.selectedEdge === palette.selectedEdge &&
      (prev.edgeOpacity ?? 0.88) === (palette.edgeOpacity ?? 0.88);
    if (same) return;

    this.linesPalette = { ...palette };
    if (this.edgeMaterialDefault) {
      this.edgeMaterialDefault.color.setHex(palette.edge);
      this.edgeMaterialDefault.opacity = palette.edgeOpacity ?? 0.88;
    }
    if (this.edgeMaterialSelected) {
      this.edgeMaterialSelected.color.setHex(palette.selectedEdge);
    }
    // Only cached line-art fill materials bake the palette colors; leave Solid/X-ray variants intact
    // so meshes currently rendered in Solid or X-ray mode never point to a disposed material.
    for (const byState of this.variants.values()) {
      for (const [key, material] of byState.entries()) {
        if ((key & LINE_ART_KEY_BIT) !== 0) {
          material.dispose();
          byState.delete(key);
        }
      }
    }
    if (this.isLineArtActive()) this.refresh();
  }

  /**
   * Optional predicate restricting which visible parts receive edge overlays in line-art mode
   * (used by the IPC viewer to outline figure parts while keeping translucent context parts clean).
   */
  setEdgeOverlayFilter(filter: ((partId: string) => boolean) | null): void {
    this.edgeOverlayFilter = filter;
    if (this.isLineArtActive()) this.refresh();
  }

  setClippingPlanes(planes: THREE.Plane[]): void {
    // The scene moves its plane in place and the shader reads it every frame, so materials only
    // change when a cut starts or ends.
    const same =
      planes.length === this.clippingPlanes.length && planes.every((plane, i) => plane === this.clippingPlanes[i]);
    if (same) return;
    this.clippingPlanes = planes;
    this.refresh();
  }

  isPartVisible(partId: string): boolean {
    if (this.motionParts && !this.motionParts.has(partId)) return false;
    if (this.hiddenPartIds.has(partId) || this.peeledPartIds.has(partId)) return false;
    if (this.hideHardware && isHardwarePart(this.hierarchy?.parts.get(partId))) return false;
    if (this.isolatedPartIds !== null && !this.isolatedPartIds.has(partId)) return false;
    return true;
  }

  private isLineArtActive(): boolean {
    return this.vizMode === 'lines' || this.technicalMode;
  }

  refresh(): void {
    if (!this.hierarchy) return;
    let seeThrough = false;

    const hasClipping = this.clippingPlanes.length > 0;
    const lineArt = this.isLineArtActive();

    if (lineArt) {
      this.ensureEdgeMaterials();
      if (this.edgeMaterialDefault) {
        this.edgeMaterialDefault.clippingPlanes = hasClipping ? this.clippingPlanes : null;
      }
      if (this.edgeMaterialSelected) {
        this.edgeMaterialSelected.clippingPlanes = hasClipping ? this.clippingPlanes : null;
      }
    }

    for (const part of this.hierarchy.parts.values()) {
      const visible = this.isPartVisible(part.id);
      const selected = this.selectedPartIds.has(part.id);
      const systemFocused = this.focusedSystemIds?.has(part.id) ?? false;
      const translucent = !systemFocused && this.translucentPartIds.has(part.id);
      const dimmed = this.focusedSystemIds !== null
        ? !systemFocused
        : this.vizMode === 'xray' && !selected && (this.coverIds?.has(part.id) ?? true);
      const clipped = hasClipping && !this.wholeIds?.has(part.id);
      this.syncCaps(part.id, part.meshes, visible && clipped);
      const showEdges =
        lineArt && visible && !dimmed && (this.edgeOverlayFilter ? this.edgeOverlayFilter(part.id) : true);

      for (const mesh of part.meshes) {
        mesh.visible = visible;
        this.syncMeshEdgeOverlay(mesh, showEdges, selected);
        if (!visible) continue;
        seeThrough ||= translucent || dimmed;

        const record = this.originals.get(mesh);
        if (!record) continue;

        const needsOverride = systemFocused || dimmed || selected || translucent || this.vizMode !== 'solid' || this.technicalMode || clipped;

        if (!needsOverride) {
          mesh.material = record.original;
          mesh.renderOrder = 0;
          continue;
        }

        mesh.renderOrder = dimmed || translucent ? 1 : selected ? 2 : 0;
        const state = { selected, translucent, dimmed, clipped, lineArt, systemFocused };
        mesh.material = Array.isArray(record.original)
          ? record.original.map((base) => this.variant(base, state))
          : this.variant(record.original, state);
      }
    }

    if (seeThrough !== this.seeThrough) {
      this.seeThrough = seeThrough;
      this.onSeeThrough?.(seeThrough);
    }
  }

  private ensureEdgeMaterials(): void {
    if (!this.edgeMaterialDefault) {
      this.edgeMaterialDefault = new THREE.LineBasicMaterial({
        color: this.linesPalette.edge,
        transparent: true,
        opacity: this.linesPalette.edgeOpacity ?? 0.88,
      });
    }
    if (!this.edgeMaterialSelected) {
      this.edgeMaterialSelected = new THREE.LineBasicMaterial({
        color: this.linesPalette.selectedEdge,
        transparent: false,
      });
    }
  }

  /** Stencil writers for a cut part, made the first time it is cut and hidden when it is not. */
  private syncCaps(partId: string, meshes: readonly THREE.Mesh[], on: boolean): void {
    let closed = this.closedParts.get(partId);
    if (on && closed === undefined) {
      closed = isClosed(meshes.map((mesh) => mesh.geometry));
      this.closedParts.set(partId, closed);
    }
    for (const mesh of meshes) {
      let writers = this.capMeshes.get(mesh);
      if (on && closed && !writers) this.capMeshes.set(mesh, (writers = capWriters(mesh, this.clippingPlanes)));
      for (const writer of writers ?? []) {
        writer.userData.wanted = on;
        writer.visible = on;
        (writer.material as THREE.Material).clippingPlanes = this.clippingPlanes;
      }
    }
  }

  private syncMeshEdgeOverlay(mesh: THREE.Mesh, show: boolean, selected: boolean): void {
    let line = this.edgeOverlays.get(mesh);
    if (!show) {
      if (line) line.visible = false;
      return;
    }
    if (!line) {
      const edgesGeo = new THREE.EdgesGeometry(mesh.geometry, EDGE_THRESHOLD_ANGLE);
      line = new THREE.LineSegments(edgesGeo, this.edgeMaterialDefault!);
      line.raycast = () => {};
      mesh.add(line);
      this.edgeOverlays.set(mesh, line);
    }
    line.visible = true;
    line.material = selected ? this.edgeMaterialSelected! : this.edgeMaterialDefault!;
  }

  private variant(
    base: THREE.Material,
    state: { selected: boolean; translucent: boolean; dimmed: boolean; clipped: boolean; lineArt: boolean; systemFocused: boolean }
  ): THREE.Material {
    const { selected, translucent, dimmed, clipped, lineArt, systemFocused } = state;
    const key = [selected, translucent, dimmed, clipped, lineArt, systemFocused].reduce((bits, on, i) => bits | (on ? 1 << i : 0), 0);
    let byState = this.variants.get(base);
    if (!byState) this.variants.set(base, (byState = new Map()));
    let made = byState.get(key);
    if (!made) {
      made = this.makeVariant(base, state);
      byState.set(key, made);
    }
    if (clipped) made.clippingPlanes = this.clippingPlanes;
    return made;
  }

  private makeVariant(
    base: THREE.Material,
    {
      selected,
      translucent,
      dimmed,
      clipped,
      lineArt,
      systemFocused,
    }: { selected: boolean; translucent: boolean; dimmed: boolean; clipped: boolean; lineArt: boolean; systemFocused: boolean }
  ): THREE.Material {
    const clone: THREE.Material = lineArt
      ? new THREE.MeshStandardMaterial({
          color: selected ? this.linesPalette.selectedFill : this.linesPalette.fill,
          roughness: 0.92,
          metalness: 0.0,
          polygonOffset: true,
          polygonOffsetFactor: 2,
          polygonOffsetUnits: 2,
        })
      : base.clone();

    const std = clone as THREE.MeshStandardMaterial;
    if (clipped) {
      clone.clipShadows = true;
      clone.side = THREE.DoubleSide;
    }

    if (systemFocused) {
      clone.opacity = 1;
      clone.transparent = false;
      clone.depthWrite = true;
    } else if (dimmed) {
      clone.transparent = true;
      clone.opacity = 0.16;
      clone.depthWrite = false;
    } else if (translucent) {
      clone.transparent = true;
      clone.opacity = selected ? 0.42 : lineArt ? 0.14 : 0.22;
      clone.depthWrite = false;
    }
    // three.js draws a see-through, two-sided surface in two passes and rebuilds its shader settings
    // for each, on every frame: with a thousand parts that froze the page. One pass looks the same.
    if (clone.transparent) clone.forceSinglePass = true;

    if (selected && !lineArt) {
      if ('emissive' in std && std.emissive) {
        std.emissive.setHex(0x0ea5e9);
        std.emissiveIntensity = 0.55;
      }
      if ('color' in std && std.color) std.color.lerp(new THREE.Color(0x38bdf8), 0.28);
    } else if (selected) {
      std.emissive.setHex(this.linesPalette.selectedEmissive);
      std.emissiveIntensity = 0.18;
    }
    return clone;
  }

  dispose(): void {
    for (const writers of this.capMeshes.values()) writers.forEach(removeCapWriter);
    this.capMeshes.clear();
    this.closedParts.clear();
    for (const [mesh, line] of this.edgeOverlays.entries()) {
      mesh.remove(line);
      line.geometry.dispose();
    }
    this.edgeOverlays.clear();
    this.edgeMaterialDefault?.dispose();
    this.edgeMaterialSelected?.dispose();
    this.edgeMaterialDefault = null;
    this.edgeMaterialSelected = null;

    if (this.hierarchy) {
      for (const [mesh, record] of this.originals.entries()) {
        mesh.material = record.original;
        mesh.visible = true;
        mesh.renderOrder = 0;
      }
    }
    for (const byState of this.variants.values()) {
      for (const material of byState.values()) material.dispose();
    }
    this.variants.clear();
    this.originals.clear();
    this.selectedPartIds.clear();
    this.hiddenPartIds.clear();
    this.translucentPartIds.clear();
    this.isolatedPartIds = null;
    this.motionParts = null;
    this.focusedSystemIds = null;
    this.peeledPartIds.clear();
    this.hideHardware = false;
    this.edgeOverlayFilter = null;
    this.hierarchy = null;
  }
}
