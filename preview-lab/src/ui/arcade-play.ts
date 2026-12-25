/**
 * One Arcade round: the engine with its cowling off, a question, and a tap on the model to mark
 * the answer. A tap only marks a part: **Submit answer** hands it in, so a slip of the finger is
 * never an answer. A double tap hides a part, as in Explore, and on empty space brings the last
 * one back. The rules live in `arcade/arcade-game.ts`; this draws them.
 */
import { MissingPlay } from './missing-play.ts';
import { QuickPlay } from './quick-play.ts';
import { TeardownPlay } from './teardown-play.ts';
import { findActivity, TEARDOWN_ACTIVITIES, type TeardownActivity } from '../arcade/teardown-order.ts';
import { snapParts } from '../arcade/missing-parts.ts';
import * as THREE from 'three';
import {
  ArcadeRound,
  currentDayStreak,
  dayKey,
  formatClock,
  pickTargets,
  QUESTION_SECONDS,
  questionSecondsForMode,
  recordRound,
  ROUND_LENGTH,
  type ArcadeMode,
} from '../arcade/arcade-game.ts';
import {
  ARCADE_HIDDEN,
  ARCADE_MODEL_ID,
  ARCADE_PARTS,
  INTERNALS_MODEL_ID,
  INTERNAL_ARCADE_PARTS,
  type ArcadePart,
} from '../arcade/arcade-parts.ts';
import { loadStats, saveStats, timedRounds } from '../arcade/arcade-store.ts';
import { disposeObject3D, ModelAssetLoader, downloadBytes } from '../assets/model-loader.ts';
import { VisibilityHistory } from '../history/visibility-history.ts';
import { attachCanvasGestures, DOUBLE_TAP_MS } from '../interaction/gesture-controller.ts';
import { SceneManager } from '../scene/scene-manager.ts';
import { buildEngineeringHierarchy } from '../selection/hierarchy-resolver.ts';
import { SelectionVisualManager } from '../selection/selection-manager.ts';
import type { ModelRegistry, PreviewModelEntry } from '../types/registry.ts';
import type { EngineeringHierarchy } from '../types/viewer.ts';
import { ARCADE_GAMES } from './arcade-view.ts';
import { escapeHtml, formatMb } from './html.ts';
import { icons } from './icons.ts';
import { pageHeaderActions, wirePageHeaderActions } from './app-shell.ts';
import { confirmDownload, showLoadError } from './load-state.ts';
import { shortName } from './model-text.ts';
import { isDarkTheme, themeColor, THEME_EVENT } from './theme.ts';
import { showToast } from './toast.ts';

export interface ArcadePlayOptions {
  host: HTMLElement;
  registry: ModelRegistry;
  mode: ArcadeMode;
  /** In Teardown order: which activity. */
  activity?: string;
  /** In Teardown order: opened from the model's page, so Back returns there. */
  fromModel?: boolean;
  /** The app header, shown on wide screens. */
  header: HTMLElement;
  onExit: () => void;
}

/** How long the view takes to swing round to an answer. */
const REVEAL_GLIDE_MS = 1100;

interface Target {
  part: ArcadePart;
  /** Ids of the model's parts that count as this answer. */
  partIds: string[];
}

export class ArcadePlay {
  private readonly options: ArcadePlayOptions;
  private readonly entry: PreviewModelEntry;
  private readonly loader = new ModelAssetLoader();
  private readonly visuals = new SelectionVisualManager();
  private readonly targets = new Map<string, Target>();
  private readonly targetByPart = new Map<string, string>();
  private sceneManager: SceneManager | null = null;
  private hierarchy: EngineeringHierarchy | null = null;
  private disposeGestures: (() => void) | null = null;
  private round: ArcadeRound | null = null;
  private timed = timedRounds();
  private remainingMs = QUESTION_SECONDS * 1000;
  private elapsed = 0;
  private lastTick = 0;
  private timer: number | null = null;
  /** The answer handed in, and the part it was, for what is shown once the round has judged it. */
  private tapped: string | null = null;
  private tappedPartId: string | null = null;
  /**
   * The part a tap has marked, waiting for Submit answer. `answer` is the game answer it belongs to,
   * or null for a part that is not one. Another tap moves the mark, and empty space clears it.
   */
  private marked: { partId: string; answer: string | null } | null = null;
  /** The mark before the latest tap, so the first tap of a double tap can be taken back. */
  private markBeforeTap: { partId: string; answer: string | null } | null = null;
  /** Parts hidden with a double tap, with the same history as Explore's. They all come back for each question. */
  private readonly hidden = new VisibilityHistory();
  /** The camera was moved to a part and should go back for the next question. */
  private focused = false;
  /** Where the whole engine is, for framing it and for moving in on a part. */
  private readonly centre = new THREE.Vector3();
  private radius = 1;
  /** The last thing done was from the keyboard, so keep the focus on the next step. */
  private keyboard = false;
  private hintShown = false;
  private timedOut = false;
  /** A part being looked at from the results list. */
  private reviewing: string | null = null;
  private recorded = false;
  private play?: MissingPlay | TeardownPlay | QuickPlay;
  private readonly activity: TeardownActivity;
  private disposed = false;
  /** What everything else turns into while an answer is being shown. */
  private readonly ghost = new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false });
  private readonly themeHandler = () => this.sceneManager?.setBackgroundTheme(isDarkTheme());

  constructor(options: ArcadePlayOptions) {
    this.options = options;
    this.activity = findActivity(options.activity) ?? TEARDOWN_ACTIVITIES[0];
    const modelId = options.mode === 'teardown' ? this.activity.model
      : ['internals', 'quick'].includes(options.mode) ? INTERNALS_MODEL_ID : ARCADE_MODEL_ID;
    this.entry = options.registry.models.find((model) => model.id === modelId) ?? options.registry.models[0];
  }

  async mount(): Promise<void> {
    const title = ARCADE_GAMES.find((game) => game.mode === this.options.mode)!.title;
    const teardown = this.options.mode === 'teardown';
    const [back, backLabel] = !teardown ? ['#/arcade', 'Back to Arcade']
      : this.options.fromModel ? [`#/model/${encodeURIComponent(this.activity.model)}`, 'Back to the model']
        : ['#/arcade/teardown', 'Back to the list'];
    this.options.host.innerHTML = `
      <div class="quiz">
        <header class="page-header quiz-head">
          <a class="icon-link" href="${back}" aria-label="${backLabel}">${icons.arrowLeft(24)}</a>
          <span class="page-header-title">${title}</span>
          ${pageHeaderActions()}
        </header>
        <div class="quiz-top"></div>
        <div class="quiz-stage">
          <div class="quiz-canvas"></div>
          <div class="loading-overlay quiz-overlay" data-overlay></div>
        </div>
        <div class="quiz-results" hidden></div>
        <div class="quiz-panel" aria-live="polite"></div>
      </div>
    `;
    this.options.host.prepend(this.options.header);
    wirePageHeaderActions(this.options.host);
    this.options.host.querySelector('.quiz')!.addEventListener('click', (event) => this.handleClick(event));
    window.addEventListener(THEME_EVENT, this.themeHandler);

    // In Teardown order the part in hand is also drawn over the dock, outside the stage.
    this.sceneManager = new SceneManager({
      container: this.el('.quiz-canvas'),
      surface: teardown ? this.el('.quiz') : undefined,
    });
    if (!teardown && this.options.mode !== 'quick' && !this.options.mode.startsWith('missing-')) this.disposeGestures = attachCanvasGestures(this.sceneManager.canvas, {
      onSingleTap: (point) => this.handleTap(point.clientX, point.clientY, point.pointerType === 'touch' ? 14 : 5),
      onDoubleTap: (point) => this.handleDoubleTap(point.clientX, point.clientY),
    }, { multiTapWindowMs: DOUBLE_TAP_MS }).dispose;

    await this.load();
  }

  dispose(): void {
    this.disposed = true;
    if (this.timer !== null) window.clearInterval(this.timer);
    window.removeEventListener(THEME_EVENT, this.themeHandler);
    this.loader.abortPending();
    this.play?.dispose();
    this.disposeGestures?.();
    this.visuals.dispose();
    this.ghost.dispose();
    this.sceneManager?.dispose();
    this.sceneManager = null;
  }

  private el<T extends HTMLElement = HTMLElement>(selector: string): T {
    return this.options.host.querySelector<T>(selector)!;
  }

  private async load(): Promise<void> {
    const overlay = this.el('[data-overlay]');
    overlay.classList.remove('is-state', 'is-ready');
    overlay.innerHTML = `
      <div class="loading-card">
        <div class="loading-title">${escapeHtml(this.entry.name)}</div>
        <div class="loading-note">${formatMb(this.entry.asset.transferBytes)} download</div>
        <div class="loading-bar-bg"><div class="loading-bar-fill" data-loading-fill style="width:6%"></div></div>
        <div class="loading-note" data-loading-msg>Starting…</div>
      </div>`;

    if (!(await confirmDownload(overlay, this.entry.id, downloadBytes(this.entry), this.options.onExit))) return;

    try {
      const bundle = await this.loader.loadModel(this.entry, this.options.registry, (progress) => {
        const fill = overlay.querySelector<HTMLElement>('[data-loading-fill]');
        const message = overlay.querySelector<HTMLElement>('[data-loading-msg]');
        if (fill) fill.style.width = `${progress.percent}%`;
        if (message) message.textContent = progress.message;
      });
      if (this.disposed || !this.sceneManager) return;

      const root = bundle.gltf.scene;
      if (this.options.mode === 'teardown' || this.options.mode === 'quick') {
        this.play = this.options.mode === 'teardown'
          ? new TeardownPlay(this.el('.quiz'), this.sceneManager, bundle, this.activity, this.entry.defaultView)
          : new QuickPlay(this.el('.quiz'), this.sceneManager, bundle);
        overlay.classList.add('is-ready');
        return;
      }
      if (this.options.mode !== 'internals') {
        // Take the cowling off before framing, so the engine fills the view.
        const covers: THREE.Object3D[] = [];
        root.traverse((object) => {
          if (ARCADE_HIDDEN.test(object.name)) covers.push(object);
        });
        for (const cover of covers) {
          cover.removeFromParent();
          disposeObject3D(cover);
        }
      }

      this.hierarchy = buildEngineeringHierarchy(root, bundle.contract);
      this.visuals.attachHierarchy(this.hierarchy);
      this.findTargets(root);
      this.sceneManager.setModel(
        root,
        [],
        { transferBytes: bundle.transferBytes, decodedBytes: bundle.decodedBytes, loadTimeMs: bundle.loadTimeMs },
        this.entry.defaultView
      );
      this.sceneManager.setFloorGridVisible(false);
      this.measure(root);
      overlay.classList.add('is-ready');
      this.options.host.querySelector('.quiz-stage')!.setAttribute('data-targets', String(this.targets.size));
      const mode = this.options.mode;
      if (mode === 'missing-snap' || mode === 'missing-recall') {
        this.focused = true;
        this.resetView();
        this.play = new MissingPlay(mode, this.el('.quiz'), this.sceneManager, this.visuals,
          this.hierarchy, this.targets, this.radius);
      } else {
        this.startRound();
      }
    } catch (error) {
      if (this.disposed) return;
      showLoadError(overlay, { error, repository: this.options.registry.repository, onRetry: () => void this.load() });
    }
  }

  /** The engine's middle and size, leaving out what would shrink it: the propeller blades and the flow shapes. */
  private measure(root: THREE.Object3D): void {
    const box = new THREE.Box3();
    root.updateMatrixWorld(true);
    root.traverse((object) => {
      // The shapes that draw oil, fuel and air flows are hidden here and reach far past the engine.
      if (object.userData.motion_helper || object.parent?.userData.motion_helper) return;
      if ((object as THREE.Mesh).isMesh && !/^Prop__1C160/.test(object.parent?.name ?? '') && !/^Prop__1C160/.test(object.name)) {
        box.expandByObject(object);
      }
    });
    const sphere = box.getBoundingSphere(new THREE.Sphere());
    this.centre.copy(sphere.center);
    this.radius = sphere.radius;
  }

  /** Looks at `target` from `direction`, far enough for a sphere of `radius` to fit the stage. */
  private look(target: THREE.Vector3, direction: THREE.Vector3, radius: number, glide: boolean): void {
    const stage = this.el('.quiz-canvas');
    const aspect = stage.clientWidth / Math.max(1, stage.clientHeight);
    // The camera's vertical angle is 38°; a tall stage is narrower than that across.
    const half = Math.atan(Math.tan(THREE.MathUtils.degToRad(19)) * Math.min(1, aspect));
    const distance = (radius / Math.sin(half)) * 0.93;
    this.sceneManager?.setCameraPose(
      target.clone().addScaledVector(direction.clone().normalize(), distance),
      target,
      glide,
      glide ? REVEAL_GLIDE_MS : undefined
    );
  }

  /** Which of the model's parts answer each question. Questions with no part in the model are left out. */
  private findTargets(root: THREE.Object3D): void {
    this.targets.clear();
    this.targetByPart.clear();
    const catalog = this.options.mode === 'internals' ? INTERNAL_ARCADE_PARTS
      : this.options.mode === 'missing-snap' ? snapParts : ARCADE_PARTS;
    for (const modelPart of this.hierarchy!.parts.values()) {
      let object: THREE.Object3D | null = modelPart.meshes[0];
      let match: ArcadePart | undefined;
      while (object && object !== root && !match) {
        const name: string = object.name;
        match = catalog.find((part) => part.match.test(name));
        object = object.parent;
      }
      if (!match) continue;
      const target = this.targets.get(match.id) ?? { part: match, partIds: [] };
      target.partIds.push(modelPart.id);
      this.targets.set(match.id, target);
      this.targetByPart.set(modelPart.id, match.id);
    }
  }

  private startRound(): void {
    this.round = new ArcadeRound(this.options.mode, pickTargets([...this.targets.keys()], ROUND_LENGTH));
    this.elapsed = 0;
    this.recorded = false;
    this.reviewing = null;
    this.focused = true;
    this.startQuestion();
    this.lastTick = performance.now();
    if (this.timer === null) this.timer = window.setInterval(() => this.tick(), 200);
  }

  /** Back to the whole engine after the camera has been moved to a part. */
  private resetView(): void {
    if (!this.focused) return;
    this.focused = false;
    this.look(this.centre, new THREE.Vector3(0.75, 0.42, 0.65), this.radius, false);
  }

  /** Turns to the side of the engine the parts are on and moves in, keeping their surroundings. */
  private moveTo(meshes: THREE.Mesh[]): void {
    const box = new THREE.Box3();
    for (const mesh of meshes) box.expandByObject(mesh);
    if (box.isEmpty()) return;
    const sphere = box.getBoundingSphere(new THREE.Sphere());
    const outward = sphere.center.clone().sub(this.centre);
    // Parts in pairs, or on the centre line, have no side of their own: keep the usual three-quarter
    // view, from underneath if they sit low.
    if (Math.hypot(outward.x, outward.z) < this.radius * 0.2) {
      outward.set(0.75, outward.y < -this.radius * 0.15 ? -0.35 : 0.42, 0.65);
    } else {
      outward.normalize().add(new THREE.Vector3(0, 0.45, 0));
    }
    this.focused = true;
    // Close enough to pick the part out, far enough to see where it sits.
    this.look(sphere.center, outward, Math.max(sphere.radius * 1.6, this.radius * 0.72), true);
  }

  private startQuestion(): void {
    this.lastTick = performance.now();
    this.remainingMs = questionSecondsForMode(this.options.mode) * 1000;
    this.tapped = null;
    this.marked = null;
    this.hintShown = false;
    this.timedOut = false;
    this.showAllParts();
    this.render();
    this.resetView();
  }

  private tick(): void {
    const now = performance.now();
    const passedMs = now - this.lastTick;
    this.lastTick = now;
    // The clock only runs while a question is waiting and the page is in front.
    if (!this.round || this.round.phase !== 'asking' || document.hidden) return;
    this.elapsed += passedMs / 1000;
    if (!this.timed) return;
    this.remainingMs -= passedMs;
    if (this.remainingMs <= 0) {
      this.remainingMs = 0;
      this.timedOut = true;
      this.marked = null;
      this.round.reveal();
      this.render();
      return;
    }
    const clock = this.options.host.querySelector('[data-clock]');
    if (clock) clock.textContent = formatClock(this.remainingMs / 1000);
  }

  /**
   * A tap marks the part, or clears the mark on empty space; Submit answer is what answers.
   * `slack` forgives a near miss: thin lines and small fittings are hard to hit with a fingertip,
   * so a tap counts if the answer is that close to it. The highlight shows what would be handed in.
   */
  private handleTap(x: number, y: number, slack: number): void {
    if (!this.round || this.round.phase !== 'asking' || this.reviewing || !this.hierarchy) return;
    const answerAt = (dx: number, dy: number) => {
      const mesh = this.sceneManager?.pickMeshAt(x + dx, y + dy);
      const partId = (mesh && this.hierarchy!.meshToPartId.get(mesh)) || null;
      return { partId, answer: (partId && this.targetByPart.get(partId)) || null };
    };
    this.markBeforeTap = this.marked;
    let hit = answerAt(0, 0);
    for (let turn = 0; turn < 8 && hit.answer !== this.round.target; turn += 1) {
      const angle = (turn * Math.PI) / 4;
      const near = answerAt(Math.cos(angle) * slack, Math.sin(angle) * slack);
      if (near.answer === this.round.target) hit = near;
    }
    // A tap on empty space is not an answer: it only takes the mark away.
    if (!hit.partId) {
      if (this.marked) {
        this.marked = null;
        this.render();
      }
      return;
    }
    this.marked = { partId: hit.partId, answer: hit.answer };
    this.keyboard = false;
    this.render();
  }

  /**
   * Double tap: hides the part under the finger, or on empty space brings back the last one hidden.
   * The first tap has already moved the mark, so it goes back to where it was unless that part is now
   * hidden. Only while a question waits, so an answer on show is never hidden.
   */
  private handleDoubleTap(x: number, y: number): void {
    if (!this.round || this.round.phase !== 'asking' || this.reviewing || !this.hierarchy) return;
    const mesh = this.sceneManager?.pickMeshAt(x, y);
    const partId = (mesh && this.hierarchy.meshToPartId.get(mesh)) || null;
    if (partId) {
      this.hidden.hide([partId], `Hide ${partId}`);
    } else if (this.hidden.restoreLastHidden()) {
      // Never named: the part could be the answer.
      showToast('Part brought back');
    }
    const before = this.markBeforeTap;
    this.marked = before && !this.hidden.hiddenIds.has(before.partId) ? before : null;
    this.markBeforeTap = null;
    this.syncHidden();
    this.render();
  }

  /** Brings back every part hidden with a double tap. */
  private showAllParts(): void {
    if (this.hidden.hiddenCount === 0) return;
    this.hidden.reset();
    this.syncHidden();
  }

  private syncHidden(): void {
    this.visuals.setVisibilityState({ hidden: this.hidden.hiddenIds, translucent: new Set(), isolated: null });
    this.sceneManager?.requestRender();
  }

  /** Restores all manually peeled parts without changing the round verdict. */
  private restoreAllParts(): void {
    if (this.round?.phase !== 'asking' || this.hidden.hiddenCount === 0) return;
    this.hidden.restoreAll();
    this.syncHidden();
  }

  /** Hands in the marked part as the answer. */
  private submit(): void {
    // The interval can lag behind the click. Expiry clears the mark before scoring.
    if (this.marked && this.round?.phase === 'asking') this.tick();
    const mark = this.marked;
    if (!mark || !this.round || this.round.phase !== 'asking') return;
    this.marked = null;
    this.tapped = mark.answer;
    this.tappedPartId = mark.partId;
    this.round.guess(this.tapped);
    this.render();
  }

  private handleClick(event: Event): void {
    const button = (event.target as HTMLElement).closest<HTMLElement>('[data-do]');
    if (!button || !this.round) return;
    // A click from Enter or Space has no click count.
    this.keyboard = (event as MouseEvent).detail === 0;
    const action = button.dataset.do;
    if (action === 'hint') {
      this.hintShown = true;
      this.render();
    } else if (action === 'submit') {
      this.submit();
    } else if (action === 'skip') {
      this.round.skip();
      this.startQuestion();
    } else if (action === 'retry') {
      this.lastTick = performance.now();
      this.round.retry();
      this.tapped = null;
      this.marked = null;
      this.render();
    } else if (action === 'show') {
      this.round.reveal();
      this.render();
    } else if (action === 'restore') {
      this.restoreAllParts();
      this.render();
    } else if (action === 'next') {
      this.round.next();
      this.startQuestion();
    } else if (action === 'review') {
      this.reviewing = button.dataset.part!;
      this.render();
    } else if (action === 'results') {
      this.reviewing = null;
      this.render();
    } else if (action === 'again') {
      this.timed = timedRounds();
      this.startRound();
    }
  }

  /**
   * Highlights parts; `reveal` ghosts every non-target mesh, including outer housings around
   * internals, and moves the camera to the answer.
   */
  private highlight(partIds: string[], reveal: boolean): void {
    if (!this.hierarchy) return;
    const chosen = new Set(partIds);
    this.visuals.setSelection(chosen);
    // Selecting again restores every part's own material, so only a reveal needs to replace any.
    if (reveal) {
      // A part hidden earlier could be the answer, or what shows where it sits.
      this.showAllParts();
      this.ghost.color.copy(themeColor('text-muted', 0x8fa8ae));
      // Faint outlines disappear sooner against the light theme.
      this.ghost.opacity = isDarkTheme() ? 0.035 : 0.07;
      const meshes: THREE.Mesh[] = [];
      for (const part of this.hierarchy.parts.values()) {
        if (chosen.has(part.id)) meshes.push(...part.meshes);
        else for (const mesh of part.meshes) mesh.material = this.ghost;
      }
      this.moveTo(meshes);
    }
    this.sceneManager?.requestRender();
  }

  private render(): void {
    const round = this.round;
    if (!round) return;
    const quiz = this.el('.quiz');
    const results = this.el('.quiz-results');
    const showResults = round.phase === 'done' && !this.reviewing;
    quiz.classList.toggle('is-results', showResults);
    results.hidden = !showResults;
    this.el('.quiz-head .page-header-title').textContent = showResults
      ? 'Round complete'
      : ARCADE_GAMES.find((game) => game.mode === this.options.mode)!.title;

    if (showResults) {
      this.renderResults(results);
      return;
    }
    if (this.reviewing) {
      this.renderReview(this.targets.get(this.reviewing)!);
      return;
    }

    const target = this.targets.get(round.target)!;
    const number = round.index + 1;
    const total = round.targets.length;
    this.el('.quiz-top').innerHTML = `
      <div class="quiz-meta">
        <strong>Question ${number} of ${total}</strong>
        <span>Streak ${round.streak}</span>
        ${this.timed ? `<span data-clock>${formatClock(this.remainingMs / 1000)}</span>` : ''}
      </div>
      <div class="quiz-bar" role="progressbar" aria-valuemin="0" aria-valuemax="${total}" aria-valuenow="${number}">
        <div style="width:${(number / total) * 100}%"></div>
      </div>
      <h1 class="quiz-question">${escapeHtml(
        this.options.mode === 'find' || this.options.mode === 'internals'
          ? `Find the ${target.part.name.toLowerCase()}`
          : target.part.question
      )}</h1>`;

    const answer = `
      <p class="quiz-answer">${escapeHtml(target.part.name)}</p>
      <p class="quiz-note">${escapeHtml(target.part.job)}</p>`;
    const nextLabel = number === total ? 'See results' : 'Next question';
    const panel = this.el('.quiz-panel');
    panel.classList.toggle('is-answered', round.phase !== 'asking');

    if (round.phase === 'asking') {
      const mark = this.marked;
      // The mark is shown, never named: naming it would give the answer away.
      const note =
        this.hintShown
          ? `Hint: ${escapeHtml(target.part.hint)}`
          : mark
            ? 'Marked. Submit it, or tap another part. Double-tap a part to hide it.'
            : this.hidden.hiddenCount > 0
              ? 'Tap a part to mark it. Double-tap empty space to bring back a hidden part.'
              : this.options.mode === 'internals' && round.index === 0
                ? 'Double-tap outer parts to hide them and reach inside.'
                : 'Tap a part to mark it, double-tap to hide it. Drag to turn the model.';
      panel.innerHTML = `
        <p class="quiz-note" role="status">${note}</p>
        <button class="button-primary" data-do="submit" ${mark ? '' : 'disabled'}>Submit answer</button>
        <div class="quiz-pair">
          <button class="button-outline" data-do="hint" ${this.hintShown ? 'disabled' : ''}>Hint</button>
          <button class="button-outline" data-do="skip">Skip</button>
        </div>
        ${this.options.mode === 'internals' && this.hidden.hiddenCount > 0
          ? '<button class="text-button" data-do="restore">Restore all</button>'
          : ''}`;
      this.highlight(mark ? (mark.answer ? this.targets.get(mark.answer)!.partIds : [mark.partId]) : [], false);
    } else if (round.phase === 'correct') {
      panel.innerHTML = `
        <h2 class="quiz-verdict is-right">${icons.check(22)}Correct</h2>
        ${answer}
        <button class="button-primary" data-do="next">${nextLabel}</button>
        <a class="text-button quiz-exit" href="#/arcade">Back to Arcade</a>`;
      this.highlight(target.partIds, false);
    } else if (round.phase === 'wrong') {
      const chosen = this.tapped ? this.targets.get(this.tapped) : undefined;
      const verb = chosen?.part.name.endsWith('s') ? 'Those are the' : 'That is the';
      panel.innerHTML = `
        <h2 class="quiz-verdict is-wrong">${icons.close(22)}Not quite</h2>
        <p class="quiz-answer">${chosen ? `${verb} ${escapeHtml(chosen.part.name.toLowerCase())}.` : 'Not that one.'}</p>
        <p class="quiz-note">${escapeHtml(target.part.hint)}</p>
        <button class="button-primary" data-do="retry">Try again</button>
        <button class="text-button" data-do="show">Show me</button>`;
      this.highlight(chosen?.partIds ?? (this.tappedPartId ? [this.tappedPartId] : []), false);
    } else {
      panel.innerHTML = `
        ${this.timedOut ? `<h2 class="quiz-verdict">${icons.clock(22)}Time's up</h2>` : ''}
        ${answer}
        <button class="button-primary" data-do="next">${nextLabel}</button>
        <a class="text-button quiz-exit" href="#/arcade">Back to Arcade</a>`;
      this.highlight(target.partIds, true);
    }
    // Keep keyboard users on the next step.
    if (this.keyboard && round.phase !== 'asking') {
      panel.querySelector<HTMLElement>('.button-primary')?.focus({ preventScroll: true });
    }
  }

  private renderReview(target: Target): void {
    this.el('.quiz-top').innerHTML = `<h1 class="quiz-question">${escapeHtml(target.part.name)}</h1>`;
    const panel = this.el('.quiz-panel');
    panel.classList.add('is-answered');
    panel.innerHTML = `
      <p class="quiz-answer">${escapeHtml(target.part.job)}</p>
      <p class="quiz-note">${escapeHtml(target.part.hint)}</p>
      <button class="button-primary" data-do="results">Back to results</button>`;
    // Start from the whole engine, so showing an answer is always the same move in.
    this.resetView();
    this.highlight(target.partIds, true);
  }

  private renderResults(container: HTMLElement): void {
    this.focused = true;
    const round = this.round!;
    const today = dayKey(new Date());
    if (!this.recorded) {
      this.recorded = true;
      saveStats(recordRound(loadStats(), round.mode, round.score, today));
    }
    const stats = loadStats();
    const stat = (value: string | number, label: string) => `<div><dt>${label}</dt><dd>${value}</dd></div>`;
    const title = ARCADE_GAMES.find((game) => game.mode === round.mode)!.title;
    const days = currentDayStreak(stats, today);
    this.highlight([], false);
    this.el('.quiz-top').innerHTML = '';
    this.el('.quiz-panel').innerHTML = `
      <button class="button-primary" data-do="again">Play again</button>
      <a class="button-outline" href="#/arcade">Back to Arcade</a>`;
    this.el('.quiz-panel').classList.remove('is-answered');
    container.innerHTML = `
      <h1>${round.score} / ${round.targets.length}</h1>
      <p>${title} · ${escapeHtml(shortName(this.entry))}${days > 1 ? ` · ${days} day streak` : ''}</p>
      <dl class="stat-strip">
        ${stat(formatClock(this.elapsed), 'time')}
        ${stat(round.bestStreak, 'best streak')}
        ${stat(round.review.length, 'to review')}
      </dl>
      ${
        round.review.length
          ? `<h2>Review these</h2>
             <ul>${round.review
               .map((id) => {
                 const { part } = this.targets.get(id)!;
                 return `<li><button class="menu-row" data-do="review" data-part="${id}">
                   <span class="menu-row-text">${escapeHtml(part.name)}<small>${escapeHtml(part.job)}</small></span>
                   <span class="quiz-show">Show</span>${icons.chevron(18)}
                 </button></li>`;
               })
               .join('')}</ul>`
          : '<p class="quiz-clean">Every one on the first try.</p>'
      }`;
  }
}
