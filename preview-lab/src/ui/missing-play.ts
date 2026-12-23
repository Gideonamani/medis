import * as THREE from 'three';
import { MissingRound, missingParts, snapParts, type MissingMode } from '../arcade/missing-parts.ts';
import { dayKey, pickTargets, recordRound } from '../arcade/arcade-game.ts';
import { loadStats, missingOptions, saveStats } from '../arcade/arcade-store.ts';
import type { EngineeringHierarchy } from '../types/viewer.ts';
import type { SceneManager } from '../scene/scene-manager.ts';
import type { SelectionVisualManager } from '../selection/selection-manager.ts';
import { buzz, canVibrate } from './haptics.ts';
import { icons } from './icons.ts';
import { openMissingOptions } from './missing-options.ts';
import { reduceMotion } from './preferences.ts';
import { RearFade } from './rear-fade.ts';

type Targets = Map<string, { partIds: string[] }>;
const partOf = (id: string) => [...snapParts, ...missingParts].find(p => p.id === id)!;
const nameOf = (id: string) => partOf(id).name;

/** How far a finger must move before a touch on the tray becomes a drag. */
const DRAG_START_PX = 8;
/** The part floats this far above a finger, which would otherwise cover it. */
const FINGER_LIFT_PX = 70;
/** Less of the mount than this showing means the student cannot see where the part goes. */
const MOUNT_SHOWS = 0.12;
const NAME_MS = 1500;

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
  private readonly card: HTMLElement;
  private readonly tag: HTMLElement;
  private readonly scene: SceneManager;
  private readonly visuals: SelectionVisualManager;
  private readonly hierarchy: EngineeringHierarchy;
  private readonly targets: Targets;
  private readonly tolerance: number;
  private readonly fade: RearFade;
  private readonly pictures = new Map<string, string>();
  private frame = 0;
  private endTimer = 0;
  private tagTimer = 0;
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
    const stage = root.querySelector('.quiz-stage')!;
    this.tag = document.createElement('div');
    this.tag.className = 'missing-tag';
    this.tag.setAttribute('aria-hidden', 'true');
    this.card = document.createElement('div');
    this.card.className = 'missing-card';
    this.card.setAttribute('role', 'status');
    this.card.onclick = event => {
      if ((event.target as HTMLElement).closest('button')) this.say('');
    };
    stage.append(this.tag, this.card);
    this.fade = new RearFade(scene, hierarchy, radius);
    this.start(mode);
  }

  dispose() {
    this.cancelDrag?.();
    cancelAnimationFrame(this.frame);
    clearTimeout(this.endTimer);
    clearTimeout(this.tagTimer);
    this.fade.dispose();
  }

  private start(mode: MissingMode) {
    const snap = mode === 'missing-snap';
    const ids = (snap ? snapParts : missingParts).map(p => p.id).filter(id => this.targets.has(id));
    const count = snap ? 5 : 10;
    if (ids.length < count) throw new Error('Missing Parts requires the current C172P model.');
    this.round = new MissingRound(mode, pickTargets(ids, count));
    if (snap) {
      this.showTray();
      this.say('Touch a part to see its name. Drag it to where it belongs.');
    } else {
      this.render('Inspect the gaps and name a missing part.');
    }
  }

  private parts(ids: string[]) {
    return ids.flatMap(id => this.targets.get(id)!.partIds);
  }

  private meshes(id: string) {
    return this.parts([id]).flatMap(key => this.hierarchy.parts.get(key)!.meshes);
  }

  private centre(id: string) {
    const box = new THREE.Box3();
    for (const mesh of this.meshes(id)) box.expandByObject(mesh);
    return box.getCenter(new THREE.Vector3());
  }

  /** `present` parts are on the engine although not yet found; `selected` ones are also highlighted. */
  private show(selected: string[], present: string[] = selected) {
    const hidden = this.round.done ? [] : [...this.round.remaining].filter(id => !present.includes(id));
    this.visuals.setVisibilityState({ hidden: new Set(this.parts(hidden)), translucent: new Set(), isolated: null });
    this.visuals.setSelection(this.parts(selected));
    this.fade.apply();
    this.scene.requestRender();
  }

  private say(message: string, tone: 'right' | 'wrong' | '' = '', title = '') {
    this.card.className = `missing-card${tone ? ` is-${tone}` : ''}`;
    this.card.innerHTML = message ? `<p>${title ? `<strong>${title}</strong>` : ''}${message}</p>
      <button class="icon-link" aria-label="Close">${icons.close(18)}</button>` : '';
  }

  private score() {
    const r = this.round;
    this.top.textContent = r.mode === 'missing-snap'
      ? `${r.score} of ${r.total} placed · ${r.misses} ${r.misses === 1 ? 'miss' : 'misses'}`
      : `${r.score} / ${r.total} found · ${r.tries} ${r.tries === 1 ? 'try' : 'tries'} left`;
  }

  private revealButton(look: string) {
    return `<button class="${look}" data-reveal>Reveal remaining</button>`;
  }

  private wireReveal() {
    this.panel.querySelector<HTMLButtonElement>('[data-reveal]')!.onclick = () => {
      if (this.cancelDrag || this.frame || this.round.done) return;
      this.round.done = true;
      this.finish();
    };
  }

  private picture(id: string) {
    let url = this.pictures.get(id);
    if (!url) {
      // The magnetos sit at the back, so their familiar side is seen from behind.
      const direction = new THREE.Vector3(id.startsWith('magneto') ? -.75 : 1, .6, 1.1);
      this.pictures.set(id, url = this.scene.partPicture(this.meshes(id), direction, 220));
    }
    return url;
  }

  private showTray() {
    const ids = [...this.round.remaining];
    this.show([]);
    this.score();
    const large = missingOptions().nameSize === 'large';
    this.panel.innerHTML = `<div class="missing-parts${large ? ' is-large' : ''}" role="group" aria-label="Parts tray">${ids.map(id =>
      `<button class="missing-part" data-drag="${id}" aria-label="${nameOf(id)}"><img alt="" draggable="false" src="${this.picture(id)}"><span>${nameOf(id)}</span></button>`).join('')}</div>
      <div class="missing-actions"><button class="text-button" data-options>Options</button>${this.revealButton('text-button')}</div>`;
    this.panel.querySelectorAll<HTMLButtonElement>('[data-drag]').forEach(b => {
      b.onpointerdown = e => this.drag(e, b);
      b.onclick = () => this.pick(b);
    });
    this.panel.querySelector<HTMLButtonElement>('[data-options]')!.onclick = () => openMissingOptions(options =>
      this.panel.querySelector('.missing-parts')?.classList.toggle('is-large', options.nameSize === 'large'));
    this.wireReveal();
  }

  /** Shows one tray part's name, until another is touched. */
  private pick(button: HTMLElement) {
    this.panel.querySelector('.is-selected')?.classList.remove('is-selected');
    button.classList.add('is-selected');
  }

  /** The end of a round: the score is kept, and any parts not found are shown on the engine. */
  private finish() {
    const r = this.round;
    const left = [...r.remaining];
    const stats = recordRound(loadStats(), r.mode, r.score, dayKey(new Date()));
    saveStats(stats);
    const end = () => {
      this.say('');
      this.score();
      this.show(left);
      const found = r.mode === 'missing-snap' ? 'All parts mounted' : 'All parts found';
      this.panel.innerHTML = `<strong>${left.length ? 'Review the highlighted parts' : found} · Best ${stats.best[r.mode]}/${r.total}</strong>
        <div class="missing-tray">${left.map(id => `<button class="button-outline" data-review="${id}">${nameOf(id)}</button>`).join('')}</div>
        <button class="button-primary" data-again>Play again</button><a class="button-outline" href="#/arcade">Arcade</a>`;
      this.panel.querySelectorAll<HTMLButtonElement>('[data-review]').forEach(b => b.onclick = () => this.show([b.dataset.review!]));
      this.panel.querySelector<HTMLButtonElement>('[data-again]')!.onclick = () => this.start(r.mode);
    };
    // Leave the last "mounted" card up long enough to read.
    if (r.mode === 'missing-snap' && !left.length) this.endTimer = window.setTimeout(end, 1600);
    else end();
  }

  /** Hard: name the missing parts from memory. */
  private render(message: string, found?: string) {
    if (this.round.done) {
      this.finish();
      return;
    }
    this.score();
    this.show(found ? [found] : []);
    this.panel.innerHTML = `<span role="status">${message}</span>
      <form class="missing-form"><input required aria-label="Missing part name" placeholder="Part name" autocomplete="off" maxlength="80"><button class="button-primary">Submit</button></form>
      ${this.revealButton('button-outline')}`;
    this.wireReveal();
    const form = this.panel.querySelector('form')!;
    form.onsubmit = e => {
      e.preventDefault();
      const value = form.querySelector('input')!.value.trim();
      if (!value) return;
      const id = this.round.guess(value);
      this.render(id ? `Found · ${nameOf(id)}` : 'That part is not missing. Try another.', id);
      this.panel.querySelector('input')?.focus({ preventScroll: true });
    };
  }

  private feel(right: boolean) {
    const { vibration } = missingOptions();
    if (vibration === 'both' || (right && vibration === 'right')) buzz(right);
  }

  private drag(e: PointerEvent, button: HTMLButtonElement) {
    if (e.button !== 0 || this.cancelDrag || this.frame || this.round.done || !e.isPrimary) return;
    this.pick(button);
    const id = button.dataset.drag!;
    const meshes = this.meshes(id);
    const poses = meshes.map(mesh => ({
      mesh, local: mesh.position.clone(), scale: mesh.scale.clone(), world: mesh.getWorldPosition(new THREE.Vector3()),
    }));
    const anchor = this.centre(id);
    const reach = Math.max(...poses.map(({ mesh }) => new THREE.Box3().setFromObject(mesh).getBoundingSphere(new THREE.Sphere()))
      .map(sphere => sphere.center.distanceTo(anchor) + sphere.radius));
    const controls = this.scene.controls;
    const camera = controls.object as THREE.Camera;
    const enabled = controls.enabled;
    const lift = e.pointerType === 'touch' ? FINGER_LIFT_PX : 0;
    const tray = this.panel.querySelector<HTMLElement>('.missing-parts');
    // A column on a phone held sideways, a row everywhere else.
    const column = !!tray && tray.scrollHeight > tray.clientHeight && tray.scrollWidth <= tray.clientWidth;
    const scrolls = column || (!!tray && tray.scrollWidth > tray.clientWidth);
    const scrollFrom = (column ? tray?.scrollTop : tray?.scrollLeft) ?? 0;
    let scrolling = false;
    let live = false;
    let growth = 0;
    let started = 0;
    let offset: THREE.Vector3 | null = null;
    button.setPointerCapture(e.pointerId);
    controls.enabled = false;

    /** Puts the part `by` away from its mount, sized about its own centre; null seats it exactly. */
    const move = (by: THREE.Vector3 | null, size = 1) => {
      for (const { mesh, local, scale, world } of poses) {
        mesh.position.copy(by ? mesh.parent!.worldToLocal(world.clone().sub(anchor).multiplyScalar(size).add(anchor).add(by)) : local);
        mesh.scale.copy(scale).multiplyScalar(by ? size : 1);
        mesh.updateMatrix();
      }
      if (by) this.placeTag(anchor.clone().add(by), reach * size, camera);
      this.scene.requestRender();
    };
    const point = (event: PointerEvent) => {
      const rect = this.scene.canvas.getBoundingClientRect();
      return mateOffset(camera, anchor, new THREE.Vector2(
        (event.clientX - rect.left) * 2 / rect.width - 1,
        1 - (event.clientY - lift - rect.top) * 2 / rect.height));
    };
    const size = () => reduceMotion() ? 1 : 1 - .5 * (1 - Math.min(1, (performance.now() - started) / 180)) ** 3;
    const grow = () => {
      growth = 0;
      if (offset) move(offset, size());
      if (size() < 1) growth = requestAnimationFrame(grow);
    };
    const release = () => {
      cancelAnimationFrame(growth);
      controls.enabled = enabled;
      button.onpointermove = button.onpointerup = button.onpointercancel = button.onlostpointercapture = null;
      this.cancelDrag = undefined;
      this.showTag('');
      if (live) this.scene.setHeld(null);
      button.classList.remove('is-held');
    };
    this.cancelDrag = () => {
      release();
      if (!live) return;
      move(null);
      this.show([]);
      this.say('Drag the part onto the engine.');
    };
    button.onpointercancel = button.onlostpointercapture = event => {
      if (event.pointerId === e.pointerId) this.cancelDrag?.();
    };
    button.onpointermove = event => {
      if (event.pointerId !== e.pointerId) return;
      if (!live && Math.hypot(event.clientX - e.clientX, event.clientY - e.clientY) < DRAG_START_PX) return;
      if (!live && e.pointerType === 'touch' && tray && scrolls) {
        // A swipe along the tray scrolls it; pulling the part out of the tray picks it up.
        const across = event.clientX - e.clientX;
        const down = event.clientY - e.clientY;
        const along = column ? down : across;
        scrolling ||= Math.abs(along) > Math.abs(column ? across : down);
        const box = tray.getBoundingClientRect();
        const inside = event.clientX >= box.left && event.clientX <= box.right && event.clientY >= box.top && event.clientY <= box.bottom;
        if (scrolling && inside) {
          tray[column ? 'scrollTop' : 'scrollLeft'] = scrollFrom - along;
          return;
        }
      }
      const at = point(event);
      if (at) offset = at;
      if (!offset) return;
      if (!live) {
        live = true;
        started = performance.now();
        this.say('');
        button.classList.add('is-held');
        this.show([], [id]);
        // The battery fades with the firewall, but not in the student's hand.
        this.fade.restore(meshes);
        this.scene.setHeld(meshes);
        this.showTag(nameOf(id));
        grow();
      }
      move(offset, size());
    };
    button.onpointerup = event => {
      if (event.pointerId !== e.pointerId) return;
      const by = point(event);
      release();
      if (!live) return;
      move(null);
      if (!by) {
        this.show([]);
        this.say('Drag the part onto the engine.');
        return;
      }
      const near = by.length() <= this.tolerance;
      if (near && this.scene.visibleShare(meshes, this.fade.clear ? this.fade.meshes : new Set()) < MOUNT_SHOWS) {
        this.show([]);
        this.say('The mount is hidden from this side. Turn the engine so you can see it.');
        return;
      }
      if (!this.round.drop(id, by.length(), this.tolerance)) {
        this.show([]);
        this.score();
        this.feel(false);
        this.say(this.whyNot(id, anchor.clone().add(by), camera), 'wrong');
        return;
      }
      this.show([], [id]);
      // Without real vibration, the stand-in only works during the touch itself.
      if (!canVibrate()) this.feel(true);
      const start = performance.now();
      const settle = (now: number) => {
        const t = reduceMotion() ? 1 : Math.max(0, (now - start) / 260);
        if (t < 1) {
          move(by.clone().multiplyScalar((1 - t) ** 3));
          this.frame = requestAnimationFrame(settle);
          return;
        }
        this.frame = 0;
        move(null);
        button.classList.remove('is-selected');
        button.classList.add('is-placed');
        this.score();
        if (canVibrate()) this.feel(true);
        this.say(partOf(id).job, 'right', `${nameOf(id)} mounted`);
        if (this.round.done) this.finish();
      };
      move(by);
      this.frame = requestAnimationFrame(settle);
    };
  }

  private whyNot(id: string, dropped: THREE.Vector3, camera: THREE.Camera) {
    const other = id === 'magneto-left' ? 'magneto-right' : id === 'magneto-right' ? 'magneto-left' : '';
    if (other && this.targets.has(other)) {
      // As it looks from here, whatever the depth.
      const apart = dropped.sub(this.centre(other)).projectOnPlane(camera.getWorldDirection(new THREE.Vector3()));
      if (apart.length() <= this.tolerance) {
        return `That is the ${nameOf(other).toLowerCase()}’s place. Left and right are as the pilot sees them.`;
      }
    }
    return 'Not there. Turn the engine and try again.';
  }

  private showTag(name: string) {
    clearTimeout(this.tagTimer);
    const { dragName } = missingOptions();
    this.tag.classList.toggle('is-on', name !== '' && dragName !== 'off');
    if (!name) return;
    this.tag.textContent = name;
    if (dragName === 'short') this.tagTimer = window.setTimeout(() => this.tag.classList.remove('is-on'), NAME_MS);
  }

  /** Keeps the name just above the part, and inside the stage. */
  private placeTag(centre: THREE.Vector3, reach: number, camera: THREE.Camera) {
    const { width, height } = this.scene.canvas.getBoundingClientRect();
    const top = centre.addScaledVector(new THREE.Vector3(0, 1, 0).applyQuaternion(camera.quaternion), reach).project(camera);
    const { offsetWidth, offsetHeight } = this.tag;
    const x = Math.max(8, Math.min(width - offsetWidth - 8, (top.x + 1) / 2 * width - offsetWidth / 2));
    const y = Math.max(6, (1 - top.y) / 2 * height - offsetHeight - 6);
    this.tag.style.transform = `translate(${x}px, ${y}px)`;
  }
}
