import * as THREE from 'three';
import { MissingRound, missingParts, type MissingMode } from '../arcade/missing-parts.ts';
import { dayKey, pickTargets, recordRound } from '../arcade/arcade-game.ts';
import { loadStats, saveStats } from '../arcade/arcade-store.ts';
import type { EngineeringHierarchy } from '../types/viewer.ts';
import type { SceneManager } from '../scene/scene-manager.ts';
import type { SelectionVisualManager } from '../selection/selection-manager.ts';

type Targets = Map<string, { partIds: string[] }>;
const nameOf = (id: string) => missingParts.find(p => p.id === id)!.name;

/** Intersect the pointer ray with the camera-facing plane through the installed centre. */
export function mateOffset(camera: THREE.Camera, anchor: THREE.Vector3, ndc: THREE.Vector2) {
  if (Math.abs(ndc.x) > 1 || Math.abs(ndc.y) > 1) return null;
  const ray = new THREE.Raycaster();
  ray.setFromCamera(ndc, camera);
  const plane = new THREE.Plane().setFromNormalAndCoplanarPoint(camera.getWorldDirection(new THREE.Vector3()), anchor);
  return ray.ray.intersectPlane(plane, new THREE.Vector3())?.sub(anchor) ?? null;
}

export class MissingPlay {
  private round!: MissingRound;
  private readonly panel: HTMLElement;
  private readonly top: HTMLElement;
  private readonly scene: SceneManager;
  private readonly visuals: SelectionVisualManager;
  private readonly hierarchy: EngineeringHierarchy;
  private readonly targets: Targets;
  private readonly tolerance: number;
  private frame = 0;
  private cancelDrag?: () => void;

  constructor(mode: MissingMode, root: HTMLElement, scene: SceneManager, visuals: SelectionVisualManager,
              hierarchy: EngineeringHierarchy, targets: Targets, radius: number) {
    this.panel = root.querySelector('.quiz-panel')!;
    this.top = root.querySelector('.quiz-top')!;
    this.scene = scene;
    this.visuals = visuals;
    this.hierarchy = hierarchy;
    this.targets = targets;
    this.tolerance = radius * .085;
    this.start(mode);
  }

  dispose() {
    this.cancelDrag?.();
    cancelAnimationFrame(this.frame);
  }

  private start(mode: MissingMode) {
    const ids = missingParts.map(p => p.id).filter(id => this.targets.has(id));
    const count = mode === 'missing-snap' ? 5 : 10;
    if (ids.length < count) throw new Error('Missing Parts requires the current C172P model.');
    this.round = new MissingRound(mode, pickTargets(ids, count));
    this.render(mode === 'missing-snap' ? 'Drag a part to its mount. Orbit between attempts.' : 'Inspect the gaps and name a missing part.');
  }

  private parts(ids: string[]) {
    return ids.flatMap(id => this.targets.get(id)!.partIds);
  }

  private show(selected: string[]) {
    const hidden = this.round.done ? [] : [...this.round.remaining].filter(id => !selected.includes(id));
    this.visuals.setVisibilityState({ hidden: new Set(this.parts(hidden)), translucent: new Set(), isolated: null });
    this.visuals.setSelection(this.parts(selected));
    this.scene.requestRender();
  }

  private render(message: string, found?: string) {
    const r = this.round;
    const left = [...r.remaining];
    const snap = r.mode === 'missing-snap';
    this.show(r.done && left.length ? left : found ? [found] : []);
    this.top.textContent = `${r.score} / ${r.total} found · ${snap ? r.misses + (r.misses === 1 ? ' miss' : ' misses') : r.tries + (r.tries === 1 ? ' try left' : ' tries left')}`;
    if (r.done) {
      const stats = recordRound(loadStats(), r.mode, r.score, dayKey(new Date()));
      saveStats(stats);
      this.panel.innerHTML = `<strong>${left.length ? 'Review the highlighted parts' : 'All parts found'} · Best ${stats.best[r.mode]}/${r.total}</strong>
        <div class="missing-tray">${left.map(id => `<button class="button-outline" data-review="${id}">${nameOf(id)}</button>`).join('')}</div>
        <button class="button-primary" data-again>Play again</button><a class="button-outline" href="#/arcade">Arcade</a>`;
      this.panel.querySelectorAll<HTMLButtonElement>('[data-review]').forEach(b => b.onclick = () => this.show([b.dataset.review!]));
      this.panel.querySelector<HTMLButtonElement>('[data-again]')!.onclick = () => this.start(r.mode);
      return;
    }
    this.panel.innerHTML = `<span role="status">${message}</span>
      ${snap ? `<div class="missing-tray" role="group" aria-label="Parts tray">${left.map(id =>
        `<button class="button-outline" data-drag="${id}">⠿ ${nameOf(id)}</button>`).join('')}</div>` :
      `<form class="missing-form"><input required aria-label="Missing part name" placeholder="Part name" autocomplete="off" maxlength="80"><button class="button-primary">Submit</button></form>`}
      <button class="button-outline" data-reveal>Reveal remaining</button>`;
    this.panel.querySelector<HTMLButtonElement>('[data-reveal]')!.onclick = () => {
      if (this.cancelDrag || this.frame) return;
      r.done = true;
      this.render('');
    };
    this.panel.querySelectorAll<HTMLButtonElement>('[data-drag]').forEach(b => {
      b.onpointerdown = e => this.drag(e, b);
    });
    const form = this.panel.querySelector('form');
    if (form) form.onsubmit = e => {
      e.preventDefault();
      const value = form.querySelector('input')!.value.trim();
      if (!value) return;
      const id = r.guess(value);
      this.render(id ? `Found · ${nameOf(id)}` : 'That part is not missing. Try another.', id);
      this.panel.querySelector('input')?.focus({ preventScroll: true });
    };
  }

  private drag(e: PointerEvent, button: HTMLButtonElement) {
    if (e.button !== 0 || this.cancelDrag || this.frame || !e.isPrimary) return;
    const id = button.dataset.drag!;
    const meshes = this.parts([id]).flatMap(key => this.hierarchy.parts.get(key)!.meshes);
    const bounds = new THREE.Box3();
    const poses = meshes.map(mesh => {
      bounds.expandByObject(mesh);
      return { mesh, local: mesh.position.clone(), world: mesh.getWorldPosition(new THREE.Vector3()) };
    });
    const anchor = bounds.getCenter(new THREE.Vector3());
    const controls = this.scene.controls;
    const enabled = controls.enabled;
    button.setPointerCapture(e.pointerId);
    controls.enabled = false;
    const move = (offset: THREE.Vector3 | null) => {
      for (const { mesh, local, world } of poses) {
        mesh.position.copy(offset ? mesh.parent!.worldToLocal(world.clone().add(offset)) : local);
        mesh.updateMatrix();
      }
      this.scene.requestRender();
    };
    const point = (event: PointerEvent) => {
      const rect = this.scene.canvas.getBoundingClientRect();
      return mateOffset(controls.object as THREE.Camera, anchor, new THREE.Vector2(
        (event.clientX - rect.left) * 2 / rect.width - 1,
        1 - (event.clientY - rect.top) * 2 / rect.height));
    };
    const release = () => {
      controls.enabled = enabled;
      button.onpointermove = button.onpointerup = button.onpointercancel = button.onlostpointercapture = null;
      this.cancelDrag = undefined;
    };
    this.cancelDrag = () => { release(); move(null); this.show([]); };
    button.onpointercancel = button.onlostpointercapture = event => {
      if (event.pointerId === e.pointerId) this.cancelDrag?.();
    };
    let visible = false;
    button.onpointermove = event => {
      if (event.pointerId !== e.pointerId) return;
      const offset = point(event);
      if (!!offset !== visible) {
        visible = !!offset;
        this.show(visible ? [id] : []);
      }
      if (offset) move(offset);
    };
    button.onpointerup = event => {
      if (event.pointerId !== e.pointerId) return;
      release();
      const offset = point(event);
      if (!this.round.drop(id, offset?.length() ?? Infinity, this.tolerance) || !offset) {
        move(null);
        this.render('Missed the mount. Rotate the engine and try again.');
        return;
      }
      this.show([id]);
      const start = performance.now();
      const settle = (now: number) => {
        const t = Math.max(0, (now - start) / 180);
        if (t < 1) {
          move(offset.clone().multiplyScalar((1 - t) ** 3));
          this.frame = requestAnimationFrame(settle);
        } else {
          this.frame = 0;
          move(null);
          this.render(`Mounted · ${nameOf(id)}`, id);
        }
      };
      this.frame = requestAnimationFrame(settle);
    };
  }
}
