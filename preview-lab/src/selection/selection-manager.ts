import * as THREE from 'three';
import type { VisualizationMode } from '../types/scene-state.ts';
import type { EngineeringHierarchy } from '../types/viewer.ts';
import type { RenderBatcher } from '../scene/render-batcher.ts';

interface MaterialRecord {
  original: THREE.Material | THREE.Material[];
}

/**
 * Non-destructive visual state controller for selection highlighting, translucency,
 * X-ray, wireframe, isolation, visibility, and section clipping planes.
 *
 * Coordinates seamlessly with `RenderBatcher`:
 * - Non-selected, opaque batched parts render inside `THREE.BatchedMesh` (~10–20 draw calls).
 * - Selected or individually translucent parts temporarily promote to their original
 *   `THREE.Mesh` with full emissive glow / alpha ordering while hiding their batched slot.
 * - X-ray, wireframe, and section clipping apply directly to shared bucket materials
 *   without cloning hundreds of per-part materials.
 */
export class SelectionVisualManager {
  private hierarchy: EngineeringHierarchy | null = null;
  private batcher: RenderBatcher | null = null;
  private readonly originals = new Map<THREE.Mesh, MaterialRecord>();
  private readonly managedClones = new Set<THREE.Material>();

  private selectedPartIds = new Set<string>();
  private hiddenPartIds = new Set<string>();
  private translucentPartIds = new Set<string>();
  private isolatedPartIds: Set<string> | null = null;
  private vizMode: VisualizationMode = 'solid';
  private clippingPlanes: THREE.Plane[] = [];
  private hasMovingAnimation = false;

  attachHierarchy(hierarchy: EngineeringHierarchy, batcher: RenderBatcher | null = null): void {
    this.dispose();
    this.hierarchy = hierarchy;
    this.batcher = batcher;
    for (const part of hierarchy.parts.values()) {
      for (const mesh of part.meshes) {
        this.originals.set(mesh, { original: mesh.material });
      }
    }
    this.refresh();
  }

  setBatcher(batcher: RenderBatcher | null): void {
    this.batcher = batcher;
    this.refresh();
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

  setClippingPlanes(planes: THREE.Plane[]): void {
    this.clippingPlanes = planes;
    this.refresh();
  }

  setAnimationMoving(moving: boolean): void {
    if (this.hasMovingAnimation === moving) return;
    this.hasMovingAnimation = moving;
    this.refreshInteriorCulling();
  }

  isPartVisible(partId: string): boolean {
    if (this.hiddenPartIds.has(partId)) return false;
    if (this.isolatedPartIds !== null && !this.isolatedPartIds.has(partId)) return false;
    return true;
  }

  refresh(): void {
    if (!this.hierarchy) return;
    this.disposeClones();

    const hasClipping = this.clippingPlanes.length > 0;

    if (this.batcher) {
      this.batcher.setVisualizationMode(this.vizMode);
      this.batcher.setClippingPlanes(this.clippingPlanes);
    }

    for (const part of this.hierarchy.parts.values()) {
      const visible = this.isPartVisible(part.id);
      const selected = this.selectedPartIds.has(part.id);
      const partTranslucent = this.translucentPartIds.has(part.id);

      for (const mesh of part.meshes) {
        const record = this.originals.get(mesh);
        const isBatched = Boolean(this.batcher && this.batcher.hasMesh(mesh));

        if (isBatched && this.batcher) {
          // Promote to original mesh only when selected or individually translucent.
          const useOverrideMesh = visible && (selected || partTranslucent);
          this.batcher.setMeshState(mesh, visible, useOverrideMesh);
          if (!useOverrideMesh) {
            if (record) {
              mesh.material = record.original;
              mesh.renderOrder = 0;
            }
            continue;
          }
        } else {
          mesh.visible = visible;
          if (!visible) continue;
        }

        if (!record) continue;

        const needsOverride =
          selected ||
          partTranslucent ||
          this.vizMode !== 'solid' ||
          hasClipping;

        if (!needsOverride) {
          mesh.material = record.original;
          mesh.renderOrder = 0;
          continue;
        }

        const applyToMaterial = (base: THREE.Material): THREE.Material => {
          const clone = base.clone();
          this.managedClones.add(clone);

          const std = clone as THREE.MeshStandardMaterial;
          if (hasClipping) {
            clone.clippingPlanes = this.clippingPlanes;
            clone.clipShadows = true;
            clone.side = THREE.DoubleSide;
          }

          if (this.vizMode === 'wireframe' && 'wireframe' in std) {
            std.wireframe = true;
          }

          if (this.vizMode === 'xray' && !selected) {
            clone.transparent = true;
            clone.opacity = 0.16;
            clone.depthWrite = false;
            mesh.renderOrder = 1;
          } else if (partTranslucent) {
            clone.transparent = true;
            clone.opacity = selected ? 0.42 : 0.25;
            clone.depthWrite = false;
            mesh.renderOrder = 1;
          } else {
            mesh.renderOrder = selected ? 2 : 0;
          }

          if (selected) {
            if ('emissive' in std && std.emissive) {
              std.emissive.setHex(0x0ea5e9);
              std.emissiveIntensity = 0.55;
            }
            if ('color' in std && std.color) {
              std.color.lerp(new THREE.Color(0x38bdf8), 0.28);
            }
          }

          clone.needsUpdate = true;
          return clone;
        };

        mesh.material = Array.isArray(record.original)
          ? record.original.map(applyToMaterial)
          : applyToMaterial(record.original);
      }
    }

    this.refreshInteriorCulling();
  }

  private refreshInteriorCulling(): void {
    if (!this.batcher) return;
    this.batcher.updateInteriorCulling({
      hiddenPartIds: this.hiddenPartIds,
      translucentPartIds: this.translucentPartIds,
      isolatedPartIds: this.isolatedPartIds,
      vizMode: this.vizMode,
      hasClipping: this.clippingPlanes.length > 0,
      hasMovingAnimation: this.hasMovingAnimation,
    });
  }

  dispose(): void {
    if (this.hierarchy) {
      for (const [mesh, record] of this.originals.entries()) {
        mesh.material = record.original;
        mesh.visible = true;
        mesh.renderOrder = 0;
      }
    }
    this.disposeClones();
    this.originals.clear();
    this.selectedPartIds.clear();
    this.hiddenPartIds.clear();
    this.translucentPartIds.clear();
    this.isolatedPartIds = null;
    this.hasMovingAnimation = false;
    this.batcher = null;
    this.hierarchy = null;
  }

  private disposeClones(): void {
    for (const mat of this.managedClones) {
      mat.dispose();
    }
    this.managedClones.clear();
  }
}
