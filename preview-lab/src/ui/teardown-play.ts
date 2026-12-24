/**
 * Teardown order: drag the pieces of an activity from the model to the dock, or back again. The
 * rules live in `arcade/teardown-order.ts`; this draws them, whatever the model.
 */
import * as THREE from 'three';
import { dayKey, pickTargets, recordRound } from '../arcade/arcade-game.ts';
import { loadStats, missingOptions, saveStats } from '../arcade/arcade-store.ts';
import {
  HINT_POINTS,
  maxPoints,
  nodeSorter,
  RIGHT_POINTS,
  teardownBestKey,
  TeardownRound,
  WRONG_POINTS,
  type TeardownActivity,
  type TeardownDirection,
  type TeardownPiece,
} from '../arcade/teardown-order.ts';
import { disposeObject3D, type LoadedModelBundle } from '../assets/model-loader.ts';
import type { PreviewModelEntry } from '../types/registry.ts';
import type { SceneManager } from '../scene/scene-manager.ts';
import { buzz } from './haptics.ts';
import { escapeHtml } from './html.ts';
import { icons } from './icons.ts';
import { reduceMotion } from './preferences.ts';

/** How long the card about a move stays. Cards that wait for the player stay until used or closed. */
const CARD_MS = 2000;
const DRAG_START_PX = 8;
const TAP_SLACK_PX = 7;
/** A part pulled from the dock floats this far above a finger, which would otherwise cover it. */
const FINGER_LIFT_PX = 60;
/** A part over the dock shrinks to about this radius, the size of a tile. */
const DOCKED_RADIUS_PX = 36;
const RED_MS = 1300;
/** As parts of the assembled size: how near its place a part must be let go, and how far out it lines up first. */
const NEAR = 0.2;
const LEAD = 0.17;
/** The bounding sphere may stick out this much: nothing fills its corners. */
const SNUG = 0.86;

const PICKED = 0x0fb3b1;
const REFUSED = 0xe0201b;

interface Piece {
  info: TeardownPiece;
  group: THREE.Group;
  meshes: { mesh: THREE.Mesh; loaded: THREE.Material | THREE.Material[] }[];
  centre: THREE.Vector3;
  radius: number;
  picture: string;
  /** Where it is drawn: this far from its mount, at this size. */
  by: THREE.Vector3;
  size: number;
}

const ease = (t: number) => t * t * (3 - 2 * t);
const inside = (box: DOMRect, x: number, y: number) => x >= box.left && x <= box.right && y >= box.top && y <= box.bottom;

export class TeardownPlay {
  private readonly root: HTMLElement;
  private readonly scene: SceneManager;
  private readonly top: HTMLElement;
  private readonly stage: HTMLElement;
  /** The part of the page that turns the model and takes taps; the canvas itself lets touches through. */
  private readonly pad: HTMLElement;
  private readonly panel: HTMLElement;
  private readonly dock: HTMLElement;
  private readonly tag: HTMLElement;
  private readonly card: HTMLElement;
  private readonly sheet: HTMLElement;
  private readonly pieces = new Map<string, Piece>();
  private readonly pieceOfMesh = new Map<THREE.Object3D, string>();
  private readonly tints = new Map<THREE.Material, Map<number, THREE.Material>>();
  private readonly timers = new Set<number>();
  private readonly events = new AbortController();
  private readonly resize = new ResizeObserver(() => this.onResize());
  private onResize = () => {};
  private readonly activity: TeardownActivity;
  /** The size of the assembled thing, which the distances of a move go by. */
  private span = 1;
  private whole = new THREE.Sphere();
  private model: THREE.Object3D | null = null;
  /** The size of what the view is made to fit. */
  private reach = 1;
  private round: TeardownRound;
  private playing = false;
  /** A piece is on its way somewhere, so nothing else can be moved. */
  private busy = false;
  private selected: string | null = null;
  /** The dock's order: as they came off, or shuffled. */
  private order: string[] = [];
  private held: string | null = null;
  private dragging = false;
  private cardTimer = 0;
  private frame = 0;
  private readonly defaultView: PreviewModelEntry['defaultView'];
  private eye = { at: new THREE.Vector3(), from: new THREE.Vector3() };
  private disposed = false;

  constructor(root: HTMLElement, scene: SceneManager, bundle: LoadedModelBundle, activity: TeardownActivity,
    defaultView?: PreviewModelEntry['defaultView']) {
    this.activity = activity;
    this.defaultView = defaultView;
    this.round = new TeardownRound(activity, 'off');
    this.root = root;
    this.scene = scene;
    this.top = root.querySelector('.quiz-top')!;
    this.stage = root.querySelector('.quiz-stage')!;
    this.pad = root.querySelector('.quiz-canvas')!;
    this.panel = root.querySelector('.quiz-panel')!;
    root.classList.add('is-teardown');

    const add = (className: string) => {
      const element = document.createElement('div');
      element.className = className;
      this.stage.append(element);
      return element;
    };
    this.tag = add('missing-tag');
    this.tag.setAttribute('aria-hidden', 'true');
    this.card = add('missing-card');
    this.card.setAttribute('role', 'status');
    this.sheet = add('teardown-sheet');
    this.panel.removeAttribute('aria-live');
    this.panel.innerHTML = `
      <div class="teardown-dock" role="group" aria-label="Dock"></div>
      <div class="teardown-actions">
        <button class="text-button" data-act="hint">Hint −${HINT_POINTS}</button>
        <button class="text-button" data-act="view">Reset view</button>
        <button class="text-button" data-act="restart">Start over</button>
      </div>`;
    this.dock = this.panel.querySelector('.teardown-dock')!;

    this.build(bundle);
    this.wire();
    this.intro();
  }

  dispose(): void {
    this.disposed = true;
    this.events.abort();
    this.resize.disconnect();
    cancelAnimationFrame(this.frame);
    clearTimeout(this.cardTimer);
    for (const timer of this.timers) clearTimeout(timer);
    this.scene.setHeld(null);
    // The loaded materials go with the model; the tinted copies are ours.
    for (const { meshes } of this.pieces.values()) for (const { mesh, loaded } of meshes) mesh.material = loaded;
    for (const copies of this.tints.values()) for (const copy of copies.values()) copy.dispose();
  }

  // --- The model ---

  /** Keeps what the activity names, in its starting position, and groups each piece's meshes. */
  private build({ gltf, transferBytes, decodedBytes, loadTimeMs }: LoadedModelBundle): void {
    const model = gltf.scene;
    this.model = model;
    const { pieces, restClip, exposure } = this.activity;
    const sort = nodeSorter(this.activity);
    const cycle = restClip && gltf.animations.find((clip) => clip.name === restClip);
    if (cycle) {
      const mixer = new THREE.AnimationMixer(model);
      mixer.clipAction(cycle).play();
      mixer.update(0);
    }
    model.updateMatrixWorld(true);

    const groups = new Map(pieces.map((info) => [info.id, new THREE.Group()]));
    const parts: { mesh: THREE.Mesh; piece: string }[] = [];
    const others: THREE.Mesh[] = [];
    model.traverse((object) => {
      const mesh = object as THREE.Mesh;
      if (!mesh.isMesh) return;
      let node: THREE.Object3D | null = mesh;
      let piece: string | null = null;
      while (node && node !== model && !piece) {
        piece = sort(node.name);
        node = node.parent;
      }
      if (!piece) others.push(mesh);
      else if (piece !== 'base') parts.push({ mesh, piece });
    });
    for (const [id, group] of groups) {
      group.name = `teardown-${id}`;
      model.add(group);
    }
    for (const { mesh, piece } of parts) groups.get(piece)!.attach(mesh);
    for (const mesh of others) {
      mesh.removeFromParent();
      disposeObject3D(mesh);
    }

    for (const info of pieces) {
      const group = groups.get(info.id)!;
      const meshes: Piece['meshes'] = [];
      group.traverse((object) => {
        const mesh = object as THREE.Mesh;
        if (!mesh.isMesh) return;
        meshes.push({ mesh, loaded: mesh.material });
        this.pieceOfMesh.set(mesh, info.id);
      });
      if (!meshes.length) throw new Error(`Teardown order: the published model has no ${info.name.toLowerCase()}.`);
      const sphere = new THREE.Box3().setFromObject(group).getBoundingSphere(new THREE.Sphere());
      this.pieces.set(info.id, {
        info, group, meshes, centre: sphere.center, radius: sphere.radius, picture: '', by: new THREE.Vector3(), size: 1,
      });
    }

    this.scene.setModel(model, [], { transferBytes, decodedBytes, loadTimeMs });
    this.scene.setFloorGridVisible(false);
    this.scene.controls.enablePan = false;
    // Bare castings fill the view and can wash out at the exposure meant for a whole engine.
    if (exposure) this.scene.renderer.toneMappingExposure = exposure;
    const whole = new THREE.Box3().setFromObject(model).getBoundingSphere(new THREE.Sphere());
    this.span = whole.radius;
    this.whole = whole;
    this.aim(whole);
    for (const piece of this.pieces.values()) {
      // One screw or nut shows better than a ring of dots.
      const single = /×/.test(piece.info.tile ?? '');
      const first = piece.info.nodes?.[0];
      const meshes = piece.meshes.map(({ mesh }) => mesh)
        .sort((a, b) => Number(b.name === first) - Number(a.name === first));
      piece.picture = this.scene.partPicture(single ? meshes.slice(0, 1) : meshes, new THREE.Vector3(1, 0.7, 1.1), 180);
    }
    this.home();
  }

  private get tall(): boolean {
    return this.pad.clientWidth < this.pad.clientHeight;
  }

  private home(): void {
    const { at, from } = this.eye;
    let back = this.tall ? 1.28 : 1;
    if (!this.activity.view) {
      // `from` is only a direction here: far enough back for the whole thing to fit the narrower way.
      const camera = this.scene.controls.object as THREE.PerspectiveCamera;
      const half = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * Math.min(1, this.pad.clientWidth / this.pad.clientHeight);
      back = (this.reach * SNUG) / Math.sin(Math.atan(half));
    }
    this.scene.setCameraPose(from.clone().multiplyScalar(back).add(at), at, false);
  }

  /** Where the view starts: the activity's own, or the whole thing from a good side. */
  private aim({ center, radius }: THREE.Sphere): void {
    this.reach = radius;
    const { view, side } = this.activity;
    if (view) {
      this.eye = { at: new THREE.Vector3(...view.at), from: new THREE.Vector3(...view.from) };
      return;
    }
    const { azimuthDeg = 38, elevationDeg = 22 } = side ?? this.defaultView ?? {};
    const [az, el] = [azimuthDeg, elevationDeg].map(THREE.MathUtils.degToRad);
    const from = new THREE.Vector3(Math.cos(el) * Math.cos(az), Math.sin(el), Math.cos(el) * Math.sin(az));
    this.eye = { at: center.clone(), from };
  }

  /** Reset view: what is left may be much smaller than what was there at the start. */
  private reset(): void {
    if (!this.activity.view && this.round.direction === 'off' && this.model) {
      const box = new THREE.Box3();
      this.model.traverseVisible((object) => {
        if ((object as THREE.Mesh).isMesh) box.expandByObject(object);
      });
      const { center, radius } = box.getBoundingSphere(new THREE.Sphere());
      this.eye.at.copy(center);
      this.reach = radius;
    }
    this.home();
  }

  /** How far a piece is from its mount after part `t` of its way off. */
  private along(id: string, t: number): THREE.Vector3 {
    const steps = this.pieces.get(id)!.info.path.map((step) => new THREE.Vector3(...step));
    let left = t * steps.reduce((sum, step) => sum + step.length(), 0);
    const by = new THREE.Vector3();
    for (const step of steps) {
      const length = step.length();
      by.addScaledVector(step, Math.min(1, left / length));
      left -= length;
      if (left <= 0) break;
    }
    return by;
  }

  /** Puts a piece `by` away from its mount, sized about its own centre. */
  private pose(id: string, by: THREE.Vector3, size = 1): void {
    const piece = this.pieces.get(id)!;
    piece.by.copy(by);
    piece.size = size;
    piece.group.scale.setScalar(size);
    piece.group.position.copy(piece.centre).multiplyScalar(1 - size).add(by);
    this.scene.requestRender();
  }

  private hold(id: string | null): void {
    this.held = id;
    this.scene.setHeld(id ? this.pieces.get(id)!.meshes.map(({ mesh }) => mesh) : null);
    this.scene.requestRender();
  }

  /** Colours a piece, or gives it back its own look. */
  private paint(id: string, colour: number | null): void {
    const { held } = this;
    // The scene draws a held part from copies of its materials, so they are made again.
    if (held === id) this.scene.setHeld(null);
    const tinted = (loaded: THREE.Material): THREE.Material => {
      if (colour === null) return loaded;
      let copies = this.tints.get(loaded);
      if (!copies) this.tints.set(loaded, (copies = new Map()));
      let copy = copies.get(colour);
      if (!copy) {
        copy = loaded.clone();
        const { color, emissive } = copy as THREE.MeshStandardMaterial;
        color?.lerp(new THREE.Color(colour), 0.75);
        emissive?.set(colour);
        (copy as THREE.MeshStandardMaterial).emissiveIntensity = colour === REFUSED ? 0.4 : 0.18;
        copies.set(colour, copy);
      }
      return copy;
    };
    for (const { mesh, loaded } of this.pieces.get(id)!.meshes) {
      mesh.material = Array.isArray(loaded) ? loaded.map(tinted) : tinted(loaded);
    }
    if (held === id) this.hold(id);
    this.scene.requestRender();
  }

  // --- The page ---

  private later(ms: number, run: () => void): void {
    const timer = window.setTimeout(() => {
      this.timers.delete(timer);
      run();
    }, ms);
    this.timers.add(timer);
  }

  private tween(ms: number, step: (t: number) => void): Promise<void> {
    const start = performance.now();
    return new Promise((done) => {
      const turn = (now: number) => {
        if (this.disposed) return;
        const t = reduceMotion() ? 1 : Math.min(1, Math.max(0, (now - start) / ms));
        step(t);
        if (t < 1) this.frame = requestAnimationFrame(turn);
        else done();
      };
      this.frame = requestAnimationFrame(turn);
    });
  }

  private say(title: string, text = '', tone: 'right' | 'wrong' | 'note' | '' = '', action = ''): void {
    clearTimeout(this.cardTimer);
    this.card.innerHTML = '';
    this.card.className = 'missing-card';
    if (!title && !text) return;
    void this.card.offsetWidth; // restarts the shake
    if (tone === 'right' || tone === 'wrong') this.card.classList.add(`is-${tone}`);
    this.card.innerHTML = `
      <p>${title ? `<strong>${escapeHtml(title)}</strong>` : ''}${escapeHtml(text)}</p>
      ${action ? `<button class="button-outline" data-act="move">${action}</button>` : ''}
      <button class="icon-link" data-act="close" aria-label="Close">${icons.close(18)}</button>`;
    if (tone) this.cardTimer = window.setTimeout(() => this.say(''), CARD_MS);
  }

  private feel(right: boolean): void {
    const { vibration } = missingOptions();
    if (vibration === 'both' || (right && vibration === 'right')) buzz(right);
  }

  private status(): void {
    const { direction, moves, score } = this.round;
    const total = this.activity.pieces.length;
    this.top.innerHTML = `
      <div class="quiz-meta">
        <strong><b class="teardown-way">${direction === 'off' ? 'Taking apart' : 'Putting together'} · </b>${moves} of ${total}</strong>
        <span class="teardown-score${score < 0 ? ' is-negative' : ''}" aria-live="polite"><b>${signed(score)}</b> of ${maxPoints(this.activity)} points</span>
      </div>
      <div class="quiz-bar" role="progressbar" aria-label="Moves" aria-valuemin="0" aria-valuemax="${total}" aria-valuenow="${moves}">
        <div style="width:${(moves / total) * 100}%"></div>
      </div>`;
  }

  private tiles(): void {
    const off = this.round.direction === 'off';
    const ids = this.order.filter((id) => !this.round.fitted.has(id));
    this.dock.classList.toggle('is-empty', ids.length === 0);
    this.dock.innerHTML = ids.length
      ? ids.map((id) => {
          const { info, picture } = this.pieces.get(id)!;
          const face = `<img alt="" draggable="false" src="${picture}"><span>${info.tile ?? info.name}</span>`;
          return off
            ? `<div class="teardown-part" data-piece="${id}">${face}</div>`
            : `<button class="teardown-part" data-piece="${id}">${face}</button>`;
        }).join('')
      : off ? 'Dock: drag parts here' : 'Dock empty';
    if (off) {
      this.dock.scrollLeft = this.dock.scrollWidth;
      this.dock.scrollTop = this.dock.scrollHeight;
    }
  }

  private tile(id: string): HTMLElement | null {
    return this.dock.querySelector(`[data-piece="${id}"]`);
  }

  private select(id: string | null): void {
    if (this.selected) this.paint(this.selected, null);
    this.dock.querySelector('.is-selected')?.classList.remove('is-selected');
    this.selected = id;
    if (!id) return;
    const { name } = this.pieces.get(id)!.info;
    if (this.round.direction === 'off') {
      this.paint(id, PICKED);
      this.say(name, 'Drag it to the dock.', '', 'Take off');
    } else {
      this.tile(id)?.classList.add('is-selected');
      this.say(name, 'Drag it to its place.', '', 'Fit it');
    }
  }

  private intro(): void {
    this.aim(this.whole);
    this.playing = false;
    this.select(null);
    this.say('');
    for (const [id, piece] of this.pieces) {
      this.pose(id, new THREE.Vector3());
      piece.group.visible = true;
    }
    this.order = [];
    this.round = new TeardownRound(this.activity, 'off');
    this.status();
    this.tiles();
    this.home();
    const { best } = loadStats();
    const was = (direction: TeardownDirection) => {
      const score = best[teardownBestKey(this.activity, direction)];
      return score === undefined ? '' : ` · best ${signed(score)}`;
    };
    const { title, pieces, intro, source } = this.activity;
    this.showSheet(`
      <h2>${escapeHtml(title)}, ${pieces.length} moves</h2>
      <p>Right move +${RIGHT_POINTS}. Out of order: the part flashes red and you lose ${WRONG_POINTS}.</p>
      ${intro ? `<p>${escapeHtml(intro)}</p>` : ''}
      <div class="teardown-choices">
        <button class="button-primary" data-start="off">Take it apart${was('off')}</button>
        <button class="button-outline" data-start="on">Put it together${was('on')}</button>
      </div>
      <small>${escapeHtml(source)}</small>`);
  }

  private showSheet(html: string): void {
    const keyboard = Boolean(this.root.querySelector(':focus-visible'));
    this.sheet.innerHTML = html ? `<div>${html}</div>` : '';
    this.sheet.hidden = !html;
    this.root.classList.toggle('is-waiting', Boolean(html));
    this.panel.inert = Boolean(html);
    // Keep keyboard users on the next step.
    if (keyboard) this.sheet.querySelector<HTMLElement>('.button-primary')?.focus({ preventScroll: true });
  }

  private start(direction: TeardownDirection): void {
    this.aim(this.whole);
    for (const timer of this.timers) clearTimeout(timer);
    this.timers.clear();
    this.round = new TeardownRound(this.activity, direction);
    this.playing = true;
    this.busy = false;
    this.selected = null;
    this.order = direction === 'on' ? pickTargets([...this.pieces.keys()], this.pieces.size) : [];
    for (const [id, piece] of this.pieces) {
      this.pose(id, new THREE.Vector3());
      this.paint(id, null);
      piece.group.visible = this.round.fitted.has(id);
    }
    this.showSheet('');
    this.tiles();
    this.dock.scrollTo(0, 0);
    this.status();
    this.home();
    this.say('', direction === 'off'
      ? 'Tap a part to pick it, then drag it to the dock. Turn the view to reach the hidden ones.'
      : 'Drag each part from the dock to its place.');
  }

  private end(): void {
    this.say('');
    const { direction, score, wrong, hints, mistakes } = this.round;
    const key = teardownBestKey(this.activity, direction);
    const stats = recordRound(loadStats(), key, score, dayKey(new Date()));
    saveStats(stats);
    const other = direction === 'off' ? 'on' : 'off';
    this.showSheet(`
      <h2>${escapeHtml(this.activity.done[direction])}</h2>
      <strong class="teardown-total">${signed(score)}</strong>
      <p>of ${maxPoints(this.activity)} points · best ${signed(stats.best[key]!)} · ${wrong} wrong ${wrong === 1 ? 'move' : 'moves'} · ${hints} ${hints === 1 ? 'hint' : 'hints'}</p>
      ${mistakes.length
        ? `<ul>${mistakes.map(({ piece, reason, times }) =>
            `<li><b>${this.pieces.get(piece)!.info.name}${times > 1 ? ` · ${times} times` : ''}</b>${escapeHtml(reason)}</li>`).join('')}</ul>`
        : '<p>Every part in a workable order.</p>'}
      <div class="teardown-choices">
        <button class="button-primary" data-start="${other}">${other === 'on' ? 'Now put it together' : 'Now take it apart'}</button>
        <button class="button-outline" data-start="${direction}">Play this one again</button>
      </div>`);
  }

  // --- Moves ---

  /** Back to where it was: its mount, or the dock. */
  private async springBack(id: string): Promise<void> {
    const piece = this.pieces.get(id)!;
    const from = piece.by.clone();
    const { size } = piece;
    await this.tween(260, (t) => {
      const left = (1 - t) ** 3;
      this.pose(id, from.clone().multiplyScalar(left), 1 + (size - 1) * left);
    });
    if (this.round.direction === 'on') piece.group.visible = false;
    this.hold(null);
  }

  /** `near` is false for a part let go away from its place; `inHand` is true for a drop, not a button. */
  private async attempt(id: string, near = true, inHand = false): Promise<void> {
    if (this.busy || !this.playing) return;
    this.busy = true;
    const { round } = this;
    const off = round.direction === 'off';
    const piece = this.pieces.get(id)!;
    const { info, group } = piece;
    if (this.selected) this.select(null);
    if (!off && !group.visible) {
      group.visible = true;
      this.pose(id, this.along(id, 0.875));
    }

    const blockers = round.blockers(id);
    const reason = round.refuse(id);
    if (reason) {
      this.status();
      this.feel(false);
      this.say(`Not yet: ${info.name.toLowerCase()} −${WRONG_POINTS}`, reason, 'wrong');
      const red = off ? [id, ...blockers] : [id];
      for (const other of red) this.paint(other, REFUSED);
      if (!off) for (const other of blockers) this.tile(other)?.classList.add('is-wrong');
      await this.tween(420, () => {});
      await this.springBack(id);
      this.later(RED_MS, () => {
        for (const other of red) if (other !== this.selected) this.paint(other, null);
        for (const tile of this.dock.querySelectorAll('.is-wrong')) tile.classList.remove('is-wrong');
      });
      this.busy = false;
      return;
    }
    if (!near) {
      this.say(info.name, 'It can go on now, but not there. No points lost.', 'note');
      await this.springBack(id);
      this.busy = false;
      return;
    }

    const points = round.move(id);
    this.feel(true);
    this.paint(id, null);
    const from = piece.by.clone();
    const { size } = piece;
    if (off) {
      await this.tween(inHand ? 160 : 420, (t) =>
        inHand
          ? this.pose(id, from, size * (1 - 0.9 * ease(t)))
          : this.pose(id, this.along(id, ease(t)).add(from)));
      group.visible = false;
      this.hold(null);
      this.pose(id, new THREE.Vector3());
      this.order.push(id);
    } else {
      // Lined up first, then in along the way it really goes.
      const lead = new THREE.Vector3(...info.path[0]);
      lead.clampLength(0, Math.max(this.span * LEAD, piece.radius * 0.6));
      if (inHand) {
        await this.tween(220, (t) => {
          const near = 1 - (1 - t) ** 3;
          this.pose(id, from.clone().lerp(lead, near), size + (1 - size) * near);
        });
      }
      this.hold(null);
      const start = piece.by.clone();
      await this.tween(320, (t) => this.pose(id, start.clone().multiplyScalar(1 - ease(t))));
    }
    this.tiles();
    this.status();
    this.busy = false;
    this.say(`${info.name} ${round.direction} +${points}`, moveNote(info, off), 'right');
    if (round.done) {
      this.playing = false;
      this.later(CARD_MS, () => this.end());
    }
  }

  private hint(): void {
    if (this.busy || !this.playing) return;
    const piece = this.round.hint();
    if (!piece) return;
    const off = this.round.direction === 'off';
    this.select(piece.id);
    this.say(piece.name, `This one can ${off ? 'come off' : 'go on'} now, for ${RIGHT_POINTS - HINT_POINTS} points.`, '', off ? 'Take off' : 'Fit it');
    this.tile(piece.id)?.scrollIntoView({ block: 'nearest', inline: 'center' });
  }

  // --- Pointer ---

  private wire(): void {
    const { signal } = this.events;
    // Turning the phone changes what fits, so the view starts again.
    let tall = this.tall;
    this.resize.observe(this.pad);
    this.onResize = () => {
      if (tall === this.tall) return;
      tall = this.tall;
      this.home();
    };
    this.root.addEventListener('click', (event) => {
      const target = event.target as HTMLElement;
      const start = target.closest<HTMLElement>('[data-start]')?.dataset.start;
      if (start === 'off' || start === 'on') {
        this.start(start);
        return;
      }
      const act = target.closest<HTMLElement>('[data-act]')?.dataset.act;
      if (act === 'hint') this.hint();
      else if (act === 'view') this.reset();
      else if (act === 'restart' && this.playing && !this.busy) this.intro();
      else if (act === 'close') {
        if (!this.busy) this.select(null);
        this.say('');
      } else if (act === 'move' && this.selected) void this.attempt(this.selected);
      const tile = target.closest<HTMLElement>('button[data-piece]');
      if (tile && !this.busy && this.playing) this.select(tile.dataset.piece!);
    }, { signal });

    this.dock.addEventListener('pointerdown', (event) => {
      const tile = (event.target as HTMLElement).closest<HTMLElement>('button[data-piece]');
      if (tile) this.grab(event, tile.dataset.piece!, tile);
    }, { signal });

    let tap: { x: number; y: number } | null = null;
    // Ahead of the orbit controls, which listen on the same element.
    this.pad.addEventListener('pointerdown', (event) => {
      tap = event.isPrimary ? { x: event.clientX, y: event.clientY } : null;
      if (!tap || !this.selected || this.round.direction !== 'off') return;
      if (this.pieceAt(event.clientX, event.clientY) === this.selected) this.grab(event, this.selected, this.pad);
    }, { signal, capture: true });
    this.pad.addEventListener('pointerup', (event) => {
      if (!tap || Math.hypot(event.clientX - tap.x, event.clientY - tap.y) > TAP_SLACK_PX) return;
      if (!this.playing || this.busy || this.round.direction !== 'off') return;
      const id = this.pieceAt(event.clientX, event.clientY);
      this.select(id);
      if (!id) this.say('');
    }, { signal });
  }

  /** Small pieces are hard to hit with a finger, so a tap also looks just around itself. */
  private pieceAt(x: number, y: number): string | null {
    for (const [dx, dy] of [[0, 0], [7, 0], [-7, 0], [0, 7], [0, -7]]) {
      const id = this.pieceOfMesh.get(this.scene.pickMeshAt(x + dx, y + dy) as THREE.Object3D);
      if (id) return id;
    }
    return null;
  }

  /** How far the pointer is from a piece's mount, across the screen at the mount's depth. */
  private offsetAt(id: string, x: number, y: number): THREE.Vector3 | null {
    const box = this.pad.getBoundingClientRect();
    const camera = this.scene.controls.object;
    const ray = new THREE.Raycaster();
    ray.setFromCamera(new THREE.Vector2(((x - box.left) / box.width) * 2 - 1, 1 - ((y - box.top) / box.height) * 2), camera);
    const { centre } = this.pieces.get(id)!;
    const plane = new THREE.Plane().setFromNormalAndCoplanarPoint(camera.getWorldDirection(new THREE.Vector3()), centre);
    return ray.ray.intersectPlane(plane, new THREE.Vector3())?.sub(centre) ?? null;
  }

  /** Drags a piece, from the engine (`source` is the stage) or from its tile in the dock. */
  private grab(down: PointerEvent, id: string, source: HTMLElement): void {
    if (this.busy || !this.playing || this.dragging || down.button !== 0 || !down.isPrimary) return;
    this.dragging = true;
    const fromEngine = source === this.pad;
    const piece = this.pieces.get(id)!;
    const { controls } = this.scene;
    const camera = controls.object as THREE.PerspectiveCamera;
    const lift = !fromEngine && down.pointerType === 'touch' ? FINGER_LIFT_PX : 0;
    /** Where on the part it was taken hold of. */
    const grip = (fromEngine && this.offsetAt(id, down.clientX, down.clientY)) || new THREE.Vector3();
    const listening = new AbortController();
    let live = false;
    if (fromEngine) controls.enabled = false;
    source.setPointerCapture(down.pointerId);

    const move = (event: PointerEvent) => {
      if (event.pointerId !== down.pointerId) return;
      if (!live) {
        if (Math.hypot(event.clientX - down.clientX, event.clientY - down.clientY) < DRAG_START_PX) return;
        live = true;
        if (!fromEngine) {
          this.select(id);
          source.classList.add('is-held');
          piece.group.visible = true;
        }
        this.say('');
        this.hold(id);
        this.tag.textContent = piece.info.name;
        this.tag.classList.add('is-on');
      }
      const by = this.offsetAt(id, event.clientX, event.clientY - lift);
      if (!by) return;
      const stage = this.pad.getBoundingClientRect();
      const depth = -piece.centre.clone().applyMatrix4(camera.matrixWorldInverse).z;
      const radius = (piece.radius * stage.height) / 2 / Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) / depth;
      const screen = (offset: THREE.Vector3) => {
        const point = piece.centre.clone().add(offset).project(camera);
        return { x: stage.left + ((point.x + 1) / 2) * stage.width, y: stage.top + ((1 - point.y) / 2) * stage.height };
      };
      // It shrinks from the moment its edge crosses the dock's, down to the size of a tile.
      const panel = this.panel.getBoundingClientRect();
      const beside = panel.left > stage.left + 9;
      const edge = beside ? panel.left : panel.top;
      const deep = (beside ? Math.min(panel.width, 240) : this.dock.clientHeight) * 0.4;
      const middle = screen(by.clone().sub(grip))[beside ? 'x' : 'y'];
      const tip = beside ? event.clientX : event.clientY - lift;
      const into = ease(THREE.MathUtils.clamp(
        Math.max((middle + radius * 0.75 - edge) / (radius * 0.75 + deep), (tip - edge) / deep), 0, 1));
      by.addScaledVector(grip, into - 1);
      const size = 1 + (Math.min(1, DOCKED_RADIUS_PX / radius) - 1) * into;
      this.pose(id, by, size);
      this.dock.classList.toggle('is-over', this.round.direction === 'off' && inside(panel, event.clientX, event.clientY));

      const at = screen(by);
      const { offsetWidth, offsetHeight } = this.tag;
      const x = THREE.MathUtils.clamp(at.x - stage.left - offsetWidth / 2, 4, Math.max(4, stage.width - offsetWidth - 4));
      const y = THREE.MathUtils.clamp(at.y - stage.top - radius * size * 0.8 - offsetHeight - 10, 4, Math.max(4, stage.height - offsetHeight - 6));
      this.tag.style.transform = `translate(${x}px, ${y}px)`;
    };

    const stop = (event: PointerEvent) => {
      if (event.pointerId !== down.pointerId) return;
      listening.abort();
      this.dragging = false;
      controls.enabled = true;
      this.tag.classList.remove('is-on');
      this.dock.classList.remove('is-over');
      source.classList.remove('is-held');
      if (!live || this.disposed) return;
      const dropped = event.type === 'pointerup';
      const overDock = inside(this.panel.getBoundingClientRect(), event.clientX, event.clientY);
      const off = this.round.direction === 'off';
      if (dropped && off && overDock) void this.attempt(id, true, true);
      else if (dropped && !off && !overDock && inside(this.pad.getBoundingClientRect(), event.clientX, event.clientY)) {
        void this.attempt(id, piece.by.length() < Math.max(this.span * NEAR, piece.radius * 0.7), true);
      } else {
        // Let go somewhere that means nothing: no move, no penalty.
        this.busy = true;
        void this.springBack(id).then(() => {
          this.busy = false;
          this.select(off ? id : null);
        });
      }
    };
    const { signal } = listening;
    source.addEventListener('pointermove', move, { signal });
    for (const type of ['pointerup', 'pointercancel', 'lostpointercapture'] as const) {
      source.addEventListener(type, stop, { signal });
    }
  }
}

/** What the card says after a right move: the fact, and the manual's paragraph if there is one. */
function moveNote(info: TeardownPiece, off: boolean): string {
  const para = info.para?.[off ? 0 : 1];
  return [off ? info.off : info.on, para && `Manual ${para}`].filter(Boolean).join(' ');
}

/** A minus sign, not a hyphen. */
function signed(score: number): string {
  return score < 0 ? `−${-score}` : String(score);
}
