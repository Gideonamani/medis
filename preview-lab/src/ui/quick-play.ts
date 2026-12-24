/**
 * Quick Fire: read a clue, tap the part, before the time runs out. One tap answers, so there is no
 * mark and no double tap: the parts inside are reached by exploding the engine. The rules and the
 * clues live in `arcade/quick-fire.ts`; this draws them.
 */
import * as THREE from 'three';
import { dayKey, recordRound } from '../arcade/arcade-game.ts';
import { loadStats, missingOptions, QUICK_SECONDS, quickSeconds, saveStats, setQuickSeconds } from '../arcade/arcade-store.ts';
import {
  factOf,
  lower,
  moreAbout,
  pickClues,
  QUICK_CLUES,
  QUICK_NAMES,
  QUICK_PARTS,
  QUICK_ROUND,
  quickPartOf,
  QuickRound,
  type QuickClue,
} from '../arcade/quick-fire.ts';
import { disposeObject3D, type LoadedModelBundle } from '../assets/model-loader.ts';
import { attachCanvasGestures } from '../interaction/gesture-controller.ts';
import type { SceneManager } from '../scene/scene-manager.ts';
import { buzz } from './haptics.ts';
import { escapeHtml } from './html.ts';
import { reduceMotion } from './preferences.ts';
import { openSheet } from './sheet.ts';
import { THEME_EVENT, themeColor } from './theme.ts';

const RIGHT_MS = 1300;
const WRONG_MS = 2800;
const EXPLODE_MS = 550;
/** The last seconds are shown in red. */
const LOW_SECONDS = 5;
const LOOK_FROM = new THREE.Vector3(1, 0.62, 1.05);

interface Piece {
  part: string;
  group: THREE.Group;
  apart: THREE.Vector3;
}

export class QuickPlay {
  private readonly scene: SceneManager;
  private readonly top: HTMLElement;
  private readonly pad: HTMLElement;
  private readonly panel: HTMLElement;
  private readonly card: HTMLElement;
  private readonly sources: HTMLButtonElement;
  private readonly pieces: Piece[] = [];
  private readonly partOfMesh = new Map<THREE.Object3D, string>();
  private readonly loaded = new Map<THREE.Mesh, THREE.Material | THREE.Material[]>();
  private readonly green = new THREE.MeshLambertMaterial();
  private readonly red = new THREE.MeshLambertMaterial();
  /** The corners of every piece, with the engine whole and exploded, for framing it. */
  private readonly corners: [THREE.Vector3[], THREE.Vector3[]] = [[], []];
  private readonly events = new AbortController();
  private readonly resize: ResizeObserver;
  private readonly disposeGestures: () => void;
  private round = new QuickRound([]);
  private phase: 'start' | 'asking' | 'shown' | 'end' = 'start';
  private lit: { right: string | null; wrong: string | null } = { right: null, wrong: null };
  private exploded = false;
  private moving = false;
  private left = 0;
  private lastTick = 0;
  private clock = 0;
  private nextTimer = 0;
  private frame = 0;

  constructor(root: HTMLElement, scene: SceneManager, bundle: LoadedModelBundle) {
    this.scene = scene;
    this.top = root.querySelector('.quiz-top')!;
    this.pad = root.querySelector('.quiz-canvas')!;
    this.panel = root.querySelector('.quiz-panel')!;
    root.classList.add('is-quick');
    this.panel.removeAttribute('aria-live');
    this.card = document.createElement('div');
    this.card.className = 'missing-card';
    this.card.setAttribute('role', 'status');
    root.querySelector('.quiz-stage')!.append(this.card);
    this.sources = document.createElement('button');
    this.sources.className = 'text-button';
    this.sources.textContent = 'Sources';
    this.sources.onclick = () => this.showSources();
    root.querySelector('.quiz-head .page-header-title')!.after(this.sources);

    this.build(bundle);
    this.colour();
    window.addEventListener(THEME_EVENT, () => {
      this.colour();
      this.light(this.lit.right, this.lit.wrong);
    }, { signal: this.events.signal });
    this.disposeGestures = attachCanvasGestures(this.scene.canvas, {
      onSingleTap: ({ clientX, clientY, pointerType }) => this.tap(clientX, clientY, pointerType === 'mouse' ? 5 : 12),
    }, { multiTapWindowMs: 0 }).dispose;
    // The question and the buttons change height, and phones turn: keep the whole engine in view.
    let size = '';
    this.resize = new ResizeObserver(() => {
      const now = `${this.pad.clientWidth}x${this.pad.clientHeight}`;
      if (now === size) return;
      size = now;
      if (!this.moving) this.look();
    });
    this.resize.observe(this.pad);
    this.intro();
    this.look(LOOK_FROM);
  }

  dispose(): void {
    this.events.abort();
    this.resize.disconnect();
    this.disposeGestures();
    clearInterval(this.clock);
    clearTimeout(this.nextTimer);
    cancelAnimationFrame(this.frame);
    // The loaded materials go with the model; the two colours are ours.
    this.light(null, null);
    this.green.dispose();
    this.red.dispose();
  }

  // --- The model ---

  /** Keeps the parts in the game, grouped by where each goes when the engine explodes. */
  private build({ gltf, transferBytes, decodedBytes, loadTimeMs }: LoadedModelBundle): void {
    const model = gltf.scene;
    model.updateMatrixWorld(true);
    const found: { mesh: THREE.Mesh; key: string; part: string; apart: THREE.Vector3 }[] = [];
    const others: THREE.Mesh[] = [];
    const box = new THREE.Box3();
    const centre = new THREE.Vector3();
    model.traverse((object) => {
      const mesh = object as THREE.Mesh;
      if (!mesh.isMesh) return;
      let node: THREE.Object3D | null = mesh;
      let part = quickPartOf(node.name);
      while (!part && node.parent && node.parent !== model) {
        node = node.parent;
        part = quickPartOf(node.name);
      }
      if (!part) {
        others.push(mesh);
        return;
      }
      const [forward, up, out] = part.apart;
      const side = Math.sign(box.setFromObject(mesh).getCenter(centre).z);
      const apart = new THREE.Vector3(forward, up, out * side);
      found.push({ mesh, part: part.id, apart, key: `${part.id} ${apart.toArray()}` });
    });
    for (const { id } of QUICK_PARTS) {
      if (!found.some(({ part }) => part === id)) throw new Error('Quick Fire requires the current O-320-D2J model.');
    }
    const groups = new Map<string, THREE.Group>();
    for (const { mesh, key, part, apart } of found) {
      let group = groups.get(key);
      if (!group) {
        groups.set(key, (group = new THREE.Group()));
        model.add(group);
        this.pieces.push({ part, group, apart });
      }
      group.attach(mesh);
      this.partOfMesh.set(mesh, part);
      this.loaded.set(mesh, mesh.material);
    }
    for (const mesh of others) {
      mesh.removeFromParent();
      disposeObject3D(mesh);
    }
    for (const { group, apart } of this.pieces) {
      const { min, max } = box.setFromObject(group);
      for (let i = 0; i < 8; i += 1) {
        const corner = new THREE.Vector3(i & 1 ? max.x : min.x, i & 2 ? max.y : min.y, i & 4 ? max.z : min.z);
        this.corners[0].push(corner);
        this.corners[1].push(corner.clone().add(apart));
      }
    }
    this.scene.setModel(model, [], { transferBytes, decodedBytes, loadTimeMs });
    this.scene.setFloorGridVisible(false);
  }

  private pose(open: number): void {
    for (const { group, apart } of this.pieces) group.position.copy(apart).multiplyScalar(open);
  }

  /** Where to look from, along `direction`, for the whole or exploded engine to fill the stage. */
  private fit(exploded: boolean, direction: THREE.Vector3): { centre: THREE.Vector3; distance: number } {
    const camera = this.scene.controls.object as THREE.PerspectiveCamera;
    const aspect = this.pad.clientWidth / Math.max(1, this.pad.clientHeight);
    const half = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
    const corners = this.corners[exploded ? 1 : 0];
    const back = direction.clone().normalize();
    const across = new THREE.Vector3(0, 1, 0).cross(back).normalize();
    const up = back.clone().cross(across);
    const centre = new THREE.Box3().setFromPoints(corners).getCenter(new THREE.Vector3());
    const from = new THREE.Vector3();
    let distance = 9;
    // Move the centre until there is equal room on both sides, then step back far enough.
    for (let turn = 0; turn < 4; turn += 1) {
      const box = new THREE.Box2();
      let needed = 0;
      for (const corner of corners) {
        from.subVectors(corner, centre);
        const near = from.dot(back);
        const x = from.dot(across);
        const y = from.dot(up);
        const scale = distance / (distance - near);
        box.expandByPoint(new THREE.Vector2(x * scale, y * scale));
        needed = Math.max(needed, near + Math.max(Math.abs(x) / (half * aspect), Math.abs(y) / half));
      }
      distance = needed;
      if (turn < 3) centre.addScaledVector(across, (box.min.x + box.max.x) / 2).addScaledVector(up, (box.min.y + box.max.y) / 2);
    }
    return { centre, distance: distance * 1.03 };
  }

  private direction(): THREE.Vector3 {
    const { controls } = this.scene;
    return controls.object.position.clone().sub(controls.target);
  }

  private limits(distance: number): void {
    this.scene.controls.minDistance = distance * 0.12;
    this.scene.controls.maxDistance = distance * 2.5;
  }

  private look(direction = this.direction()): void {
    if (!this.pad.clientWidth || !this.pad.clientHeight) return;
    const { centre, distance } = this.fit(this.exploded, direction);
    this.limits(distance);
    this.scene.setCameraPose(centre.clone().addScaledVector(direction.clone().normalize(), distance), centre, false);
  }

  /** Opens or closes the engine, keeping the side, zoom and place the player was looking at. */
  private explode(): void {
    if (this.moving) return;
    this.moving = true;
    this.exploded = !this.exploded;
    this.explodeLabel();
    const { controls } = this.scene;
    const direction = this.direction();
    const from = this.fit(!this.exploded, direction);
    const to = this.fit(this.exploded, direction);
    const zoom = direction.length() / from.distance;
    const pan = controls.target.clone().sub(from.centre);
    direction.normalize();
    controls.enabled = false;
    controls.minDistance = 0;
    controls.maxDistance = Infinity;
    const start = performance.now();
    const step = (now: number) => {
      const t = reduceMotion() ? 1 : THREE.MathUtils.clamp((now - start) / EXPLODE_MS, 0, 1);
      const done = 1 - (1 - t) ** 3;
      this.pose(this.exploded ? done : 1 - done);
      const target = from.centre.clone().lerp(to.centre, done).addScaledVector(pan, 1 - done);
      const distance = THREE.MathUtils.lerp(from.distance, to.distance, done) * THREE.MathUtils.lerp(zoom, 1, done);
      this.scene.setCameraPose(target.clone().addScaledVector(direction, distance), target, false);
      if (t < 1) {
        this.frame = requestAnimationFrame(step);
        return;
      }
      this.limits(to.distance);
      controls.enabled = true;
      this.moving = false;
    };
    this.frame = requestAnimationFrame(step);
  }

  private colour(): void {
    this.green.color.copy(themeColor('status-val-fg', 0x6edc9c));
    this.red.color.copy(themeColor('danger', 0xff9a9a));
    for (const material of [this.green, this.red]) material.emissive.copy(material.color).multiplyScalar(0.35);
  }

  /** The right part in green, drawn over everything so it shows even inside the engine; a wrong one in red. */
  private light(right: string | null, wrong: string | null): void {
    this.lit = { right, wrong };
    this.scene.setHeld(null);
    const over: THREE.Mesh[] = [];
    for (const [mesh, material] of this.loaded) {
      const part = this.partOfMesh.get(mesh);
      mesh.material = part === right ? this.green : part === wrong ? this.red : material;
      if (part === right) over.push(mesh);
    }
    if (over.length) this.scene.setHeld(over);
    this.scene.requestRender();
  }

  // --- The page ---

  private say(title: string, text = '', tone: 'right' | 'wrong' | '' = ''): void {
    this.card.className = 'missing-card';
    this.card.innerHTML = '';
    if (!title) return;
    void this.card.offsetWidth; // restarts the shake
    if (tone) this.card.classList.add(`is-${tone}`);
    this.card.innerHTML = `<p><strong>${escapeHtml(title)}</strong>${escapeHtml(text)}</p>`;
  }

  private feel(right: boolean): void {
    const { vibration } = missingOptions();
    if (vibration === 'both' || (right && vibration === 'right')) buzz(right);
  }

  private intro(): void {
    const chosen = quickSeconds();
    this.top.innerHTML = '';
    this.panel.innerHTML = `
      <p class="quiz-answer">Ten clues. Each one is about one part. Tap that part on the engine. Explode the engine to reach the parts inside.</p>
      <fieldset class="segmented-field">
        <legend>Time for each clue</legend>
        <div class="segmented-options">
          ${QUICK_SECONDS.map((seconds) => `
            <label>
              <input type="radio" name="quick-seconds" value="${seconds}" ${seconds === chosen ? 'checked' : ''} />
              <span>${seconds ? `${seconds} seconds` : 'No timer'}</span>
            </label>`).join('')}
        </div>
      </fieldset>
      <button class="button-primary" data-start>Start</button>`;
    this.panel.querySelector('fieldset')!.onchange = (event) =>
      setQuickSeconds(Number((event.target as HTMLInputElement).value));
    this.panel.querySelector<HTMLButtonElement>('[data-start]')!.onclick = () => {
      this.feel(true);
      this.start();
    };
  }

  private explodeLabel(): void {
    const button = this.panel.querySelector<HTMLButtonElement>('[data-explode]');
    if (button) button.textContent = this.exploded ? 'Collapse' : 'Explode';
  }

  private start(): void {
    this.round = new QuickRound(pickClues());
    this.panel.innerHTML = '<button class="button-primary" data-explode></button>';
    this.panel.querySelector<HTMLButtonElement>('[data-explode]')!.onclick = () => this.explode();
    this.explodeLabel();
    this.lastTick = performance.now();
    clearInterval(this.clock);
    this.clock = window.setInterval(() => this.tick(), 100);
    this.ask();
  }

  private ask(): void {
    const { clue, index, clues } = this.round;
    this.phase = 'asking';
    this.light(null, null);
    this.say('');
    this.left = quickSeconds();
    this.top.innerHTML = `
      <div class="quiz-bar" aria-hidden="true"><div data-bar></div></div>
      <div class="quiz-meta">
        <strong>${clue.kind}</strong>
        <span>${index + 1} of ${clues.length}</span>
        <span data-clock></span>
      </div>
      <h1 class="quiz-question" aria-live="polite">${escapeHtml(clue.text)}</h1>`;
    this.showClock();
  }

  private showClock(): void {
    const seconds = quickSeconds();
    const low = seconds > 0 && this.left <= LOW_SECONDS;
    this.top.classList.toggle('is-low', low);
    this.top.querySelector<HTMLElement>('.quiz-bar')!.style.visibility = seconds ? '' : 'hidden';
    this.top.querySelector<HTMLElement>('[data-bar]')!.style.width = `${seconds ? Math.max(0, this.left / seconds) * 100 : 0}%`;
    this.top.querySelector('[data-clock]')!.textContent = seconds ? `${Math.max(0, Math.ceil(this.left))} s` : '';
  }

  private tick(): void {
    const now = performance.now();
    const passed = (now - this.lastTick) / 1000;
    this.lastTick = now;
    // The clock only runs while a clue is waiting and can be seen.
    if (this.phase !== 'asking' || !quickSeconds() || document.hidden || document.querySelector('.sheet-backdrop')) return;
    this.left -= passed;
    this.showClock();
    if (this.left <= 0) this.answer(null);
  }

  /** Thin parts are hard to hit, so a tap on nothing also looks a little way round itself. */
  private tap(x: number, y: number, slack: number): void {
    if (this.phase !== 'asking' || this.moving) return;
    const at = (dx: number, dy: number) => this.partOfMesh.get(this.scene.pickMeshAt(x + dx, y + dy) as THREE.Object3D);
    let part = at(0, 0);
    for (let turn = 0; turn < 8 && !part; turn += 1) {
      const angle = (turn * Math.PI) / 4;
      part = at(Math.cos(angle) * slack, Math.sin(angle) * slack);
    }
    if (part) this.answer(part);
  }

  private answer(tapped: string | null): void {
    const { clue } = this.round;
    const right = this.round.answer(tapped);
    this.phase = 'shown';
    this.feel(right);
    this.light(right ? tapped : clue.part, right ? null : tapped);
    if (right) {
      this.say(QUICK_NAMES[tapped!], moreAbout(clue), 'right');
    } else {
      const verb = clue.part === 'rings' || clue.part === 'spring' ? 'are' : 'is';
      this.say(
        tapped ? `That is the ${lower(QUICK_NAMES[tapped])}` : 'Out of time',
        `The ${lower(QUICK_NAMES[clue.part])} ${verb} shown in green.${clue.kind === 'Name' ? ` ${factOf(clue.part)}` : ''}`,
        'wrong'
      );
    }
    this.nextTimer = window.setTimeout(() => (this.round.done ? this.finish() : this.ask()), right ? RIGHT_MS : WRONG_MS);
  }

  private finish(): void {
    const { score, clues, missed } = this.round;
    this.phase = 'end';
    clearInterval(this.clock);
    this.light(null, null);
    this.say('');
    this.top.innerHTML = '';
    this.top.classList.remove('is-low');
    const stats = recordRound(loadStats(), 'quick', score, dayKey(new Date()));
    saveStats(stats);
    const about = (clue: QuickClue) => (clue.kind === 'Name' ? factOf(clue.part) : clue.text);
    this.panel.innerHTML = `
      <h2 class="quiz-verdict">${score} of ${clues.length} right</h2>
      <p class="quiz-answer">Best ${stats.best.quick}/${QUICK_ROUND}. ${missed.length ? 'Look again at the ones you missed. Tap one to see it.' : 'You found every part.'}</p>
      ${missed.length ? `<ul class="quick-missed">${missed.map((clue) => `
        <li><button data-part="${clue.part}" aria-pressed="false"><strong>${QUICK_NAMES[clue.part]}</strong>${escapeHtml(about(clue))}</button></li>`).join('')}</ul>` : ''}
      <button class="button-primary" data-again>Play again</button>
      <a class="button-outline" href="#/arcade">Arcade</a>`;
    const rows = this.panel.querySelectorAll<HTMLButtonElement>('[data-part]');
    for (const row of rows) {
      row.onclick = () => {
        for (const other of rows) other.setAttribute('aria-pressed', String(other === row));
        this.light(row.dataset.part!, null);
      };
    }
    this.panel.querySelector<HTMLButtonElement>('[data-again]')!.onclick = () => this.start();
  }

  /** Where each clue comes from. The clock waits while it, or any sheet, is open. */
  private showSources(): void {
    const { body } = openSheet('Clues and their sources');
    const listed = QUICK_CLUES.filter((clue) => clue.source);
    const line = ({ kind, text, also, source }: QuickClue) => {
      const { doc, page, quote } = source!;
      return `<li><p><strong>${kind}:</strong> ${escapeHtml(text)}${also.length ? ` (The ${lower(QUICK_NAMES[also[0]])} also counts.)` : ''}</p>
        <small>${escapeHtml(doc)}${page ? `, page ${page}` : ''}${quote ? `: “${escapeHtml(quote)}”` : ''}</small></li>`;
    };
    body.classList.add('quick-sources');
    body.innerHTML = `
      <p>${listed.length} clues. FAA-H-8083-32B is the FAA powerplant handbook (2023). The words in quotation marks are copied from the source.</p>
      ${[...new Set(listed.map((clue) => clue.part))].map((part) => `
        <h3>${QUICK_NAMES[part]}</h3>
        <ul>${listed.filter((clue) => clue.part === part).map(line).join('')}</ul>`).join('')}`;
  }
}
