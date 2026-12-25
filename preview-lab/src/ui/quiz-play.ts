/**
 * One quiz attempt: a few questions drawn from a bank, four choices each, and after every answer
 * the part it is about shown on the engine model, with everything else turned into a faint
 * outline. The questions work before the model has loaded, and without it. The rules live in
 * `quiz/quiz-game.ts`; the questions in `quiz/banks/`.
 */
import { attachCanvasGestures, DOUBLE_TAP_MS } from '../interaction/gesture-controller.ts';
import { Inspection } from '../quiz/inspection.ts';
import * as THREE from 'three';
import { currentDayStreak, dayKey, formatClock, recordRound } from '../arcade/arcade-game.ts';
import { loadStats, saveStats } from '../arcade/arcade-store.ts';
import { ModelAssetLoader, downloadBytes, modelBytes } from '../assets/model-loader.ts';
import { drawQuestions, quizBestKey, QuizRound, type DrawnQuestion, type QuizBank } from '../quiz/quiz-game.ts';
import { SceneManager } from '../scene/scene-manager.ts';
import { buildEngineeringHierarchy } from '../selection/hierarchy-resolver.ts';
import { SelectionVisualManager } from '../selection/selection-manager.ts';
import type { ModelRegistry, PreviewModelEntry } from '../types/registry.ts';
import type { EngineeringHierarchy } from '../types/viewer.ts';
import { pageHeaderActions, wirePageHeaderActions } from './app-shell.ts';
import { escapeHtml, formatMb } from './html.ts';
import { icons } from './icons.ts';
import { confirmDownload, showLoadError } from './load-state.ts';
import { isDarkTheme, themeColor, THEME_EVENT } from './theme.ts';

export interface QuizPlayOptions {
  host: HTMLElement;
  registry: ModelRegistry;
  bank: QuizBank;
  /** The app header, shown on wide screens. */
  header: HTMLElement;
}

const LETTERS = ['A', 'B', 'C', 'D'];
const GLIDE_MS = 900;

export class QuizPlay {
  private readonly options: QuizPlayOptions;
  private readonly entry: PreviewModelEntry | undefined;
  private readonly loader = new ModelAssetLoader();
  private readonly visuals = new SelectionVisualManager();
  /** Question id → the model's part ids that show its answer. */
  private readonly answerParts = new Map<string, string[]>();
  private sceneManager: SceneManager | null = null;
  private hierarchy: EngineeringHierarchy | null = null;
  private round: QuizRound | null = null;
  private startedAt = 0;
  private elapsed = 0;
  private recorded = false;
  /** A question being looked at again from the results. */
  private reviewing: DrawnQuestion | null = null;
  private keyboard = false;
  private disposed = false;
  private readonly inspection = new Inspection();
  private timer?: number;
  private detachGestures?: () => void;
  private readonly centre = new THREE.Vector3();
  private radius = 1;
  private readonly ghost = new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false });
  private readonly themeHandler = () => this.sceneManager?.setBackgroundTheme(isDarkTheme());
  private readonly keyHandler = (event: KeyboardEvent) => this.handleKey(event);

  constructor(options: QuizPlayOptions) {
    this.options = options;
    this.entry = options.registry.models.find((model) => model.id === options.bank.model);
  }

  async mount(): Promise<void> {
    this.options.host.innerHTML = `
      <div class="quiz quiz-mc">
        <header class="page-header quiz-head">
          <a class="icon-link" href="#/arcade" aria-label="Back to Arcade">${icons.arrowLeft(24)}</a>
          <span class="page-header-title">${escapeHtml(this.options.bank.title)}</span>
          ${pageHeaderActions()}
        </header>
        <div class="quiz-top"></div>
        <div class="quiz-stage">
          <div class="quiz-canvas"></div>
          <div class="quiz-inspect" hidden>
            <button data-do="inspect">Inspect 3D (15s)</button>
            <span data-countdown role="timer" hidden></span>
            <button data-do="restore" hidden>Restore</button>
            <span data-locked role="status" hidden>Time’s up — choose an answer</span>
          </div>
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
    window.addEventListener('keydown', this.keyHandler);

    // The questions do not wait for the model.
    this.startRound();
    if (!this.entry) {
      this.stageMessage('The engine model is not published yet. The quiz works without it.');
      return;
    }
    this.sceneManager = new SceneManager({ container: this.el('.quiz-canvas') });
    await this.load(this.entry);
  }

  dispose(): void {
    this.disposed = true;
    this.stopInspection();
    window.removeEventListener(THEME_EVENT, this.themeHandler);
    window.removeEventListener('keydown', this.keyHandler);
    this.loader.abortPending();
    this.visuals.dispose();
    this.ghost.dispose();
    this.sceneManager?.dispose();
    this.sceneManager = null;
  }

  private el<T extends HTMLElement = HTMLElement>(selector: string): T {
    return this.options.host.querySelector<T>(selector)!;
  }

  private stageMessage(text: string): void {
    const overlay = this.el('[data-overlay]');
    overlay.classList.add('is-state');
    overlay.classList.remove('is-ready');
    overlay.innerHTML = `<div class="load-state"><p>${escapeHtml(text)}</p></div>`;
  }

  private async load(entry: PreviewModelEntry): Promise<void> {
    const overlay = this.el('[data-overlay]');
    overlay.classList.remove('is-state', 'is-ready');
    overlay.innerHTML = `
      <div class="loading-card">
        <div class="loading-title">${escapeHtml(entry.name)}</div>
        <div class="loading-note">${formatMb(modelBytes(entry))} download · answer while it loads</div>
        <div class="loading-bar-bg"><div class="loading-bar-fill" data-loading-fill style="width:6%"></div></div>
        <div class="loading-note" data-loading-msg>Starting…</div>
      </div>`;

    const go = await confirmDownload(overlay, entry.id, downloadBytes(entry), () =>
      this.stageMessage('The engine model waits for Wi-Fi. The quiz works without it.')
    );
    if (!go || this.disposed) return;

    try {
      const bundle = await this.loader.loadModel(entry, this.options.registry, (progress) => {
        const fill = overlay.querySelector<HTMLElement>('[data-loading-fill]');
        const message = overlay.querySelector<HTMLElement>('[data-loading-msg]');
        if (fill) fill.style.width = `${progress.percent}%`;
        if (message) message.textContent = progress.message;
      });
      if (this.disposed || !this.sceneManager) return;

      const root = bundle.gltf.scene;
      this.hierarchy = buildEngineeringHierarchy(root, bundle.contract);
      this.visuals.attachHierarchy(this.hierarchy);
      this.findAnswerParts(root);
      // No clips: a still engine is all the quiz needs, and it keeps the frame rate free.
      this.sceneManager.setModel(
        root,
        [],
        { transferBytes: bundle.transferBytes, decodedBytes: bundle.decodedBytes, loadTimeMs: bundle.loadTimeMs },
        entry.defaultView
      );
      this.sceneManager.setFloorGridVisible(false);
      this.measure(root);
      overlay.classList.add('is-ready');
      this.showOnModel();
    } catch (error) {
      if (this.disposed) return;
      showLoadError(overlay, {
        error,
        repository: this.options.registry.repository,
        onRetry: () => void this.load(entry),
      });
    }
  }

  /** Which of the model's parts show each answer. */
  private findAnswerParts(root: THREE.Object3D): void {
    this.answerParts.clear();
    const patterns = this.options.bank.questions
      .filter((q) => q.parts !== null)
      .map((q) => ({ id: q.id, match: new RegExp(q.parts!) }));
    for (const modelPart of this.hierarchy!.parts.values()) {
      for (const { id, match } of patterns) {
        let object: THREE.Object3D | null = modelPart.meshes[0];
        while (object && object !== root) {
          if (match.test(object.name)) {
            const list = this.answerParts.get(id) ?? [];
            list.push(modelPart.id);
            this.answerParts.set(id, list);
            break;
          }
          object = object.parent;
        }
      }
    }
  }

  private measure(root: THREE.Object3D): void {
    const box = new THREE.Box3().setFromObject(root);
    const sphere = box.getBoundingSphere(new THREE.Sphere());
    this.centre.copy(sphere.center);
    this.radius = sphere.radius;
  }

  private look(target: THREE.Vector3, direction: THREE.Vector3, radius: number, glide: boolean): void {
    const stage = this.el('.quiz-canvas');
    const aspect = stage.clientWidth / Math.max(1, stage.clientHeight);
    const half = Math.atan(Math.tan(THREE.MathUtils.degToRad(19)) * Math.min(1, aspect));
    const distance = (radius / Math.sin(half)) * 0.93;
    this.sceneManager?.setCameraPose(
      target.clone().addScaledVector(direction.clone().normalize(), distance),
      target,
      glide,
      glide ? GLIDE_MS : undefined
    );
  }

  private stopInspection(): void {
    window.clearInterval(this.timer);
    this.timer = undefined;
    this.detachGestures?.();
    this.detachGestures = undefined;
  }

  private updateInspection(): void {
    const seconds = this.inspection.remaining(performance.now());
    const phase = this.inspection.phase;
    const running = phase === 'inspecting';
    if (!running) this.stopInspection();
    if (this.sceneManager) this.sceneManager.controls.enabled = running || phase === 'revealed';
    this.el('.quiz-inspect').hidden = phase === 'revealed';
    this.el('[data-do="inspect"]').hidden = phase !== 'idle';
    this.el('[data-do="restore"]').hidden = !running || !this.inspection.hidden.size;
    const countdown = this.el('[data-countdown]');
    countdown.hidden = !running;
    const label = seconds + 's · Double-tap to hide';
    if (countdown.textContent !== label) countdown.textContent = label;
    this.el('[data-locked]').hidden = phase !== 'locked';
  }

  private beginInspection(): void {
    const scene = this.sceneManager;
    if (!scene || !this.hierarchy || this.round?.phase !== 'asking' ||
        !this.el('[data-overlay]').classList.contains('is-ready') || !this.inspection.start(performance.now())) return;
    // A backgrounded tab can receive input before its next countdown tick.
    // Check in capture phase, before OrbitControls handles the event.
    const guard = new AbortController();
    const checkDeadline = () => {
      if (!this.inspection.remaining(performance.now())) this.updateInspection();
    };
    for (const event of ['pointerdown', 'pointermove', 'wheel']) {
      scene.canvas.addEventListener(event, checkDeadline, { capture: true, passive: true, signal: guard.signal });
    }
    const gestures = attachCanvasGestures(scene.canvas, {
      onDoubleTap: ({ clientX, clientY }) => {
        const mesh = scene.pickMeshAt(clientX, clientY);
        const id = mesh && this.hierarchy?.meshToPartId.get(mesh);
        if (id) this.peel(id);
      },
    }, { multiTapWindowMs: DOUBLE_TAP_MS });
    this.detachGestures = () => {
      guard.abort();
      gestures.dispose();
    };
    this.timer = window.setInterval(() => this.updateInspection(), 100);
    this.updateInspection();
  }

  private peel(id: string | null): void {
    if (this.inspection.peel(id, performance.now())) {
      this.visuals.setVisibilityState({ hidden: this.inspection.hidden, translucent: new Set(), isolated: null });
      this.sceneManager?.requestRender();
    }
    this.updateInspection();
  }

  /** The whole engine, solid, or the parts of the answer shown up with the rest as an outline. */
  private showOnModel(): void {
    if (!this.hierarchy || !this.sceneManager) return;
    const round = this.round;
    const drawn = this.reviewing ?? (round && round.phase === 'answered' ? round.current : null);
    this.stopInspection();
    this.inspection.reset(round?.phase !== 'asking' || Boolean(drawn));
    this.updateInspection();
    this.visuals.setVisibilityState({ hidden: new Set(), translucent: new Set(), isolated: null });
    const partIds = drawn ? this.answerParts.get(drawn.question.id) ?? [] : [];
    const chosen = new Set(partIds);
    // Selecting restores every part's own material, so only the ghosting needs doing by hand.
    this.visuals.setSelection(chosen);
    if (chosen.size === 0) {
      this.look(this.centre, new THREE.Vector3(0.75, 0.42, 0.65), this.radius, Boolean(drawn));
      this.sceneManager.requestRender();
      return;
    }
    this.ghost.color.copy(themeColor('text-muted', 0x8fa8ae));
    this.ghost.opacity = isDarkTheme() ? 0.035 : 0.07;
    const meshes: THREE.Mesh[] = [];
    for (const part of this.hierarchy.parts.values()) {
      if (chosen.has(part.id)) meshes.push(...part.meshes);
      else for (const mesh of part.meshes) mesh.material = this.ghost;
    }
    const box = new THREE.Box3();
    for (const mesh of meshes) box.expandByObject(mesh);
    const sphere = box.getBoundingSphere(new THREE.Sphere());
    // Most answers are inside the engine and have no side of their own: the usual three-quarter view.
    this.look(sphere.center, new THREE.Vector3(0.75, 0.42, 0.65), Math.max(sphere.radius * 1.4, this.radius * 0.35), true);
    this.sceneManager.requestRender();
  }

  private startRound(): void {
    this.round = new QuizRound(drawQuestions(this.options.bank));
    this.startedAt = performance.now();
    this.recorded = false;
    this.reviewing = null;
    this.render();
    this.showOnModel();
  }

  private handleKey(event: KeyboardEvent): void {
    const round = this.round;
    if (!round || event.altKey || event.ctrlKey || event.metaKey) return;
    if ((event.target as HTMLElement | null)?.closest('input, textarea, select')) return;
    const key = event.key.toUpperCase();
    if (round.phase === 'asking') {
      const choice = /^[1-4]$/.test(key) ? Number(key) - 1 : LETTERS.indexOf(key);
      if (choice >= 0) {
        this.keyboard = true;
        this.pick(choice);
      }
    }
  }

  private pick(choice: number): void {
    const round = this.round;
    if (!round || round.phase !== 'asking') return;
    round.pick(choice);
    if (round.index === round.drawn.length - 1) this.elapsed = (performance.now() - this.startedAt) / 1000;
    this.render();
    this.showOnModel();
  }

  private handleClick(event: Event): void {
    const button = (event.target as HTMLElement).closest<HTMLElement>('[data-do]');
    if (!button || !this.round) return;
    this.keyboard = (event as MouseEvent).detail === 0;
    const action = button.dataset.do;
    if (action === 'inspect') {
      this.beginInspection();
    } else if (action === 'restore') {
      this.peel(null);
    } else if (action === 'pick') {
      this.pick(Number(button.dataset.choice));
    } else if (action === 'next') {
      this.round.next();
      this.render();
      this.showOnModel();
    } else if (action === 'review') {
      this.reviewing = this.round.drawn[Number(button.dataset.index)];
      this.render();
      this.showOnModel();
    } else if (action === 'results') {
      this.reviewing = null;
      this.render();
      this.showOnModel();
    } else if (action === 'again') {
      this.startRound();
    }
  }

  private sourceLine(drawn: DrawnQuestion): string {
    const source = drawn.question.source;
    if (!source) return 'General knowledge, not checked against a manual in the MEDIS register.';
    return `Source: ${this.options.bank.references[source.ref]}, ${source.at}.`;
  }

  /** The four choices; once answered, marked right and wrong. */
  private choices(drawn: DrawnQuestion, picked: number | null): string {
    const right = drawn.order.indexOf(drawn.question.answer);
    return `<ol class="quiz-choices">${drawn.order
      .map((optionIndex, shown) => {
        const state =
          picked === null ? '' : shown === right ? ' is-right' : shown === picked ? ' is-wrong' : ' is-other';
        const mark = picked === null ? '' : shown === right ? icons.check(18) : shown === picked ? icons.close(18) : '';
        return `<li><button class="quiz-choice${state}" data-do="pick" data-choice="${shown}" ${picked === null ? '' : 'disabled'}>
          <span class="quiz-letter" aria-hidden="true">${LETTERS[shown]}</span>
          <span class="quiz-choice-text">${escapeHtml(drawn.question.options[optionIndex])}</span>${mark}
        </button></li>`;
      })
      .join('')}</ol>`;
  }

  private render(): void {
    const round = this.round;
    if (!round) return;
    const quiz = this.el('.quiz');
    const results = this.el('.quiz-results');
    const showResults = round.phase === 'done' && !this.reviewing;
    quiz.classList.toggle('is-results', showResults);
    results.hidden = !showResults;
    this.el('.quiz-head .page-header-title').textContent = showResults ? 'Quiz complete' : this.options.bank.title;
    const panel = this.el('.quiz-panel');

    if (showResults) {
      this.renderResults(results);
      return;
    }
    if (this.reviewing) {
      const drawn = this.reviewing;
      const index = round.drawn.indexOf(drawn);
      this.el('.quiz-top').innerHTML = `
        <div class="quiz-meta"><strong>${escapeHtml(drawn.question.topic)}</strong></div>
        <h1 class="quiz-question">${escapeHtml(drawn.question.question)}</h1>`;
      panel.classList.add('is-answered');
      panel.innerHTML = `
        ${this.choices(drawn, round.picks[index] ?? null)}
        <p class="quiz-answer">${escapeHtml(drawn.question.explain)}</p>
        <p class="quiz-note">${escapeHtml(this.sourceLine(drawn))}</p>
        <button class="button-primary" data-do="results">Back to results</button>`;
      return;
    }

    const drawn = round.current;
    const number = round.index + 1;
    const total = round.drawn.length;
    this.el('.quiz-top').innerHTML = `
      <div class="quiz-meta">
        <strong>Question ${number} of ${total}</strong>
        <span>${escapeHtml(drawn.question.topic)}</span>
        <span>Score ${round.score}</span>
      </div>
      <div class="quiz-bar" role="progressbar" aria-valuemin="0" aria-valuemax="${total}" aria-valuenow="${number}">
        <div style="width:${(number / total) * 100}%"></div>
      </div>
      <h1 class="quiz-question">${escapeHtml(drawn.question.question)}</h1>`;

    if (round.phase === 'asking') {
      panel.classList.remove('is-answered');
      panel.innerHTML = this.choices(drawn, null);
      if (this.keyboard) panel.querySelector<HTMLElement>('.quiz-choice')?.focus({ preventScroll: true });
      return;
    }

    const picked = round.picks[round.index];
    const right = picked === round.rightChoice();
    const shown = this.answerParts.has(drawn.question.id);
    panel.classList.add('is-answered');
    panel.innerHTML = `
      <h2 class="quiz-verdict ${right ? 'is-right' : 'is-wrong'}">${right ? icons.check(22) : icons.close(22)}${right ? 'Correct' : 'Not quite'}</h2>
      ${this.choices(drawn, picked)}
      <p class="quiz-answer">${escapeHtml(drawn.question.explain)}</p>
      <p class="quiz-note">${escapeHtml(this.sourceLine(drawn))}${shown ? ' Drag to turn the model.' : ''}</p>
      <button class="button-primary" data-do="next">${number === total ? 'See results' : 'Next question'}</button>`;
    if (this.keyboard) panel.querySelector<HTMLElement>('.button-primary')?.focus({ preventScroll: true });
  }

  private renderResults(container: HTMLElement): void {
    const round = this.round!;
    const bank = this.options.bank;
    const today = dayKey(new Date());
    const key = quizBestKey(bank);
    const before = loadStats().best[key];
    if (!this.recorded) {
      this.recorded = true;
      saveStats(recordRound(loadStats(), key, round.score, today));
    }
    const stats = loadStats();
    const days = currentDayStreak(stats, today);
    const total = round.drawn.length;
    const stat = (value: string | number, label: string) => `<div><dt>${label}</dt><dd>${value}</dd></div>`;
    const newBest = before === undefined || round.score > before;
    this.el('.quiz-top').innerHTML = '';
    const panel = this.el('.quiz-panel');
    panel.classList.remove('is-answered');
    panel.innerHTML = `
      <button class="button-primary" data-do="again">New ${total} questions</button>
      <a class="button-outline" href="#/arcade">Back to Arcade</a>`;
    const missed = round.drawn
      .map((drawn, index) => ({ drawn, index }))
      .filter(({ drawn, index }) => round.picks[index] !== round.rightChoice(drawn));
    container.innerHTML = `
      <h1>${round.score} / ${total}</h1>
      <p>${Math.round((round.score / Math.max(1, total)) * 100)}% · ${escapeHtml(bank.title)}${
        newBest && round.score > 0 ? ' · new best' : ''
      }${days > 1 ? ` · ${days} day streak` : ''}</p>
      <dl class="stat-strip">
        ${stat(formatClock(this.elapsed), 'time')}
        ${stat(round.bestStreak, 'best streak')}
        ${stat(`${stats.best[key] ?? round.score}/${total}`, 'personal best')}
      </dl>
      ${
        missed.length
          ? `<h2>Review these</h2>
             <ul>${missed
               .map(
                 ({ drawn, index }) => `<li><button class="menu-row" data-do="review" data-index="${index}">
                   <span class="menu-row-text">${escapeHtml(drawn.question.question)}<small>${escapeHtml(
                     drawn.question.options[drawn.question.answer]
                   )}</small></span>
                   <span class="quiz-show">Show</span>${icons.chevron(18)}
                 </button></li>`
               )
               .join('')}</ul>`
          : '<p class="quiz-clean">Every answer right.</p>'
      }`;
  }
}
