import * as THREE from 'three';
import type { VisualizationMode } from '../types/scene-state.ts';
import type { EngineeringHierarchy } from '../types/viewer.ts';

interface MaterialRecord {
  original: THREE.Material | THREE.Material[];
}

/**
 * Non-destructive visual state controller for selection highlighting, translucency,
 * X-ray, wireframe, isolation, visibility, and section clipping planes.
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

  private selectedPartIds = new Set<string>();
  private hiddenPartIds = new Set<string>();
  private translucentPartIds = new Set<string>();
  private isolatedPartIds: Set<string> | null = null;
  private vizMode: VisualizationMode = 'solid';
  private technicalMode = false;
  private clippingPlanes: THREE.Plane[] = [];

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
    if (this.hiddenPartIds.has(partId)) return false;
    if (this.isolatedPartIds !== null && !this.isolatedPartIds.has(partId)) return false;
    return true;
  }

  refresh(): void {
    if (!this.hierarchy) return;

    const hasClipping = this.clippingPlanes.length > 0;

    for (const part of this.hierarchy.parts.values()) {
      const visible = this.isPartVisible(part.id);
      const selected = this.selectedPartIds.has(part.id);
      const translucent = this.translucentPartIds.has(part.id);
      const dimmed = this.vizMode === 'xray' && !selected;

      for (const mesh of part.meshes) {
        mesh.visible = visible;
        if (!visible) continue;

        const record = this.originals.get(mesh);
        if (!record) continue;

        const needsOverride =
          selected || translucent || this.vizMode !== 'solid' || this.technicalMode || hasClipping;

        if (!needsOverride) {
          mesh.material = record.original;
          mesh.renderOrder = 0;
          continue;
        }

        mesh.renderOrder = dimmed || translucent ? 1 : selected ? 2 : 0;
        const state = { selected, translucent, dimmed, clipped: hasClipping };
        mesh.material = Array.isArray(record.original)
          ? record.original.map((base) => this.variant(base, state))
          : this.variant(record.original, state);
      }
    }
  }

  private variant(
    base: THREE.Material,
    state: { selected: boolean; translucent: boolean; dimmed: boolean; clipped: boolean }
  ): THREE.Material {
    const { selected, translucent, dimmed, clipped } = state;
    const wireframe = this.vizMode === 'wireframe';
    const key = [selected, translucent, dimmed, clipped, wireframe, this.technicalMode].reduce(
      (bits, on, i) => bits | (on ? 1 << i : 0),
      0
    );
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
    { selected, translucent, dimmed, clipped }: { selected: boolean; translucent: boolean; dimmed: boolean; clipped: boolean }
  ): THREE.Material {
    const clone: THREE.Material = this.technicalMode
      ? new THREE.MeshStandardMaterial({
          color: selected ? 0xbae6fd : 0xf8fafc,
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

    if (this.vizMode === 'wireframe' && 'wireframe' in std) std.wireframe = true;

    if (dimmed) {
      clone.transparent = true;
      clone.opacity = 0.16;
      clone.depthWrite = false;
    } else if (translucent) {
      clone.transparent = true;
      clone.opacity = selected ? 0.42 : this.technicalMode ? 0.14 : 0.22;
      clone.depthWrite = false;
    }
    // three.js draws a see-through, two-sided surface in two passes and rebuilds its shader settings
    // for each, on every frame: with a thousand parts that froze the page. One pass looks the same.
    if (clone.transparent) clone.forceSinglePass = true;

    if (selected && !this.technicalMode) {
      if ('emissive' in std && std.emissive) {
        std.emissive.setHex(0x0ea5e9);
        std.emissiveIntensity = 0.55;
      }
      if ('color' in std && std.color) std.color.lerp(new THREE.Color(0x38bdf8), 0.28);
    } else if (selected) {
      std.emissive.setHex(0x0284c7);
      std.emissiveIntensity = 0.18;
    }
    return clone;
  }

  dispose(): void {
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
    this.hierarchy = null;
  }
}
