import * as THREE from 'three';
import type { SceneManager } from '../scene/scene-manager.ts';
import type { EngineeringHierarchy } from '../types/viewer.ts';
import { reduceMotion } from './preferences.ts';
import { themeColor } from './theme.ts';

/** What stands between a camera behind the engine and the parts on its back. */
const REAR = /^(Firewall__|Mount__|Battery__)/;
/** The battery fades without an outline: it may be the missing part, and a ghost would show where it goes. */
const OUTLINED = /^(Firewall__|Mount__)/;
const FADED = 0.07;
const OUTLINE = 0.26;

function named(mesh: THREE.Object3D, pattern: RegExp): boolean {
  for (let node: THREE.Object3D | null = mesh; node; node = node.parent) if (pattern.test(node.name)) return true;
  return false;
}

/**
 * Fades the firewall, engine mount and battery to an outline while the camera is behind them.
 * They fade instead of going, because the battery and the fuel strainer are mounted on the firewall.
 */
export class RearFade {
  readonly meshes = new Set<THREE.Mesh>();
  private readonly scene: SceneManager;
  private readonly looks = new Map<THREE.Mesh, { loaded: THREE.Material; faded: THREE.Material }>();
  private readonly wallX: number;
  private outline: THREE.LineSegments | null = null;
  private amount = 0;
  private frame = 0;
  private readonly onMove = () => this.update();

  constructor(scene: SceneManager, hierarchy: EngineeringHierarchy, radius: number) {
    this.scene = scene;
    const copies = new Map<THREE.Material, THREE.Material>();
    const box = new THREE.Box3();
    for (const part of hierarchy.parts.values()) {
      for (const mesh of part.meshes) {
        if (Array.isArray(mesh.material) || !named(mesh, REAR)) continue;
        const loaded = mesh.material;
        let faded = copies.get(loaded);
        if (!faded) {
          faded = loaded.clone();
          faded.transparent = true;
          faded.depthWrite = false;
          faded.forceSinglePass = true;
          copies.set(loaded, faded);
        }
        this.looks.set(mesh, { loaded, faded });
        this.meshes.add(mesh);
        if (named(mesh, OUTLINED)) box.expandByObject(mesh);
      }
    }
    this.wallX = box.isEmpty() ? -Infinity : box.min.x + radius * 0.03;
    scene.controls.addEventListener('change', this.onMove);
  }

  /** The rear parts can be looked past. */
  get clear(): boolean {
    return this.amount > 0.5;
  }

  private update(): void {
    const want = this.scene.controls.object.position.x < this.wallX ? 1 : 0;
    if (want === this.amount || this.frame) return;
    if (reduceMotion()) {
      this.amount = want;
      this.apply();
      return;
    }
    this.frame = requestAnimationFrame(() => {
      this.frame = 0;
      this.amount = Math.abs(want - this.amount) < 0.04 ? want : this.amount + (want - this.amount) * 0.2;
      this.apply();
      this.update();
    });
  }

  /** Gives these parts back their loaded look, before one of them is picked up. */
  restore(meshes: readonly THREE.Mesh[]): void {
    for (const mesh of meshes) {
      const look = this.looks.get(mesh);
      if (look && mesh.material === look.faded) mesh.material = look.loaded;
    }
  }

  /** Call after anything that puts the loaded materials back, such as a change of selection. */
  apply(): void {
    for (const [mesh, { loaded, faded }] of this.looks) {
      // Leave a part that is wearing something else, such as the selection colour or the student's hand.
      if (mesh.material !== loaded && mesh.material !== faded) continue;
      mesh.material = this.amount > 0 ? faded : loaded;
      faded.opacity = 1 - (1 - FADED) * this.amount;
    }
    if (this.amount > 0 && !this.outline) this.outline = this.makeOutline();
    if (this.outline) {
      this.outline.visible = this.amount > 0.05;
      const ink = this.outline.material as THREE.LineBasicMaterial;
      ink.opacity = OUTLINE * this.amount;
      ink.color.copy(themeColor('text-muted', 0x8fa8ae));
    }
    this.scene.setSeeThrough(this.amount > 0);
    this.scene.requestRender();
  }

  /** One set of lines for all of them, so the outline costs a single draw. */
  private makeOutline(): THREE.LineSegments {
    const points: number[] = [];
    const point = new THREE.Vector3();
    for (const mesh of this.meshes) {
      if (!named(mesh, OUTLINED)) continue;
      const edges = new THREE.EdgesGeometry(mesh.geometry, 40);
      const position = edges.getAttribute('position');
      for (let i = 0; i < position.count; i += 1) {
        point.fromBufferAttribute(position, i).applyMatrix4(mesh.matrixWorld);
        points.push(point.x, point.y, point.z);
      }
      edges.dispose();
    }
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(points, 3));
    const lines = new THREE.LineSegments(
      geometry,
      new THREE.LineBasicMaterial({ transparent: true, depthWrite: false })
    );
    lines.raycast = () => {};
    this.scene.scene.add(lines);
    return lines;
  }

  dispose(): void {
    cancelAnimationFrame(this.frame);
    this.scene.controls.removeEventListener('change', this.onMove);
    for (const [mesh, { loaded, faded }] of this.looks) {
      if (mesh.material === faded) mesh.material = loaded;
      faded.dispose();
    }
    this.outline?.removeFromParent();
    this.outline?.geometry.dispose();
    (this.outline?.material as THREE.Material | undefined)?.dispose();
    this.scene.setSeeThrough(false);
  }
}
