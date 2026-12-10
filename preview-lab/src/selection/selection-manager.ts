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
  private readonly managedClones = new Set<THREE.Material>();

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
    this.disposeClones();

    const hasClipping = this.clippingPlanes.length > 0;

    for (const part of this.hierarchy.parts.values()) {
      const visible = this.isPartVisible(part.id);
      const selected = this.selectedPartIds.has(part.id);
      const partTranslucent = this.translucentPartIds.has(part.id);

      for (const mesh of part.meshes) {
        mesh.visible = visible;
        if (!visible) continue;

        const record = this.originals.get(mesh);
        if (!record) continue;

        const needsOverride =
          selected ||
          partTranslucent ||
          this.vizMode !== 'solid' ||
          this.technicalMode ||
          hasClipping;

        if (!needsOverride) {
          mesh.material = record.original;
          mesh.renderOrder = 0;
          continue;
        }

        const applyToMaterial = (base: THREE.Material): THREE.Material => {
          let clone: THREE.Material;
          if (this.technicalMode) {
            clone = new THREE.MeshStandardMaterial({
              color: selected ? 0xbae6fd : 0xf8fafc,
              roughness: 0.92,
              metalness: 0.0,
              polygonOffset: true,
              polygonOffsetFactor: 1,
              polygonOffsetUnits: 1,
            });
          } else {
            clone = base.clone();
          }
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
            clone.opacity = selected ? 0.42 : this.technicalMode ? 0.14 : 0.22;
            clone.depthWrite = false;
            mesh.renderOrder = 1;
          } else {
            mesh.renderOrder = selected ? 2 : 0;
          }

          if (selected && !this.technicalMode) {
            if ('emissive' in std && std.emissive) {
              std.emissive.setHex(0x0ea5e9);
              std.emissiveIntensity = 0.55;
            }
            if ('color' in std && std.color) {
              std.color.lerp(new THREE.Color(0x38bdf8), 0.28);
            }
          } else if (selected && this.technicalMode) {
            std.emissive.setHex(0x0284c7);
            std.emissiveIntensity = 0.18;
          }

          clone.needsUpdate = true;
          return clone;
        };

        mesh.material = Array.isArray(record.original)
          ? record.original.map(applyToMaterial)
          : applyToMaterial(record.original);
      }
    }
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
    this.hierarchy = null;
  }

  private disposeClones(): void {
    for (const mat of this.managedClones) {
      mat.dispose();
    }
    this.managedClones.clear();
  }
}
