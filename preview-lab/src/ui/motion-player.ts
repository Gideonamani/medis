// The two motion players: one row, and the detail with its stages.

import { hasStageWindows, stageSegments, updateSegments } from './stage-segments.ts';
import { escapeHtml } from './html.ts';
import { icons } from './icons.ts';

export type PlayerMode = 'row' | 'detail';

export interface Stage {
  focusParts?: readonly string[];
  cameraDir?: [number, number, number];
  /** Where the stage starts, as a percentage of the motion. */
  progress: number;
  label: string;
  note: string;
}

export interface PlayerState {
  stepIndex: number | null;
  isolated?: boolean;
  /** 1, or less in slow motion. */
  speed: number;
  mode: PlayerMode;
  /** An upright phone's detail is a sheet, with the way back to the list. */
  sheet: boolean;
  /** Which motion this is, so the player is redrawn when it changes. */
  key: string;
  name: string;
  /** Place in the order the arrows follow, from 1. */
  position: number;
  total: number;
  playing: boolean;
  /** 0–1. */
  progress: number;
  stages: readonly Stage[];
  /** The stages are the cylinders' turns (`takesTurns`). */
  turns?: boolean;
  description: string;
  colors: ReadonlyArray<readonly [string, string]>;
}

/**
 * The stage showing at `progress` (0–1), or -1 where a motion has none. Before the first stage starts, that
 * is the first; but where the stages are the cylinders' turns, the last one is still running.
 */
export function stageAt(stages: readonly Stage[], progress: number, turns = false): number {
  if (!stages.length) return -1;
  let at = turns ? stages.length - 1 : 0;
  // A seek to a stage's start must land in it despite rounding on the way to clip time and back.
  stages.forEach((stage, index) => {
    if (progress * 100 >= stage.progress - 0.05) at = index;
  });
  return at;
}

export function playerSubtitle(position: number, total: number, stage: number, stages: number): string {
  // A motion the reader has left out of their order has no place in it.
  const place = position < 1 ? 'Not in your order' : `${position} of ${total}`;
  return stages ? `${place} · stage ${stage + 1} of ${stages}` : place;
}

export function legendMarkup(colors: PlayerState['colors']): string {
  return colors
    .map(([name, hex]) => {
      const label = name.replace(/_/g, ' ').replace(/^\w/, (c) => c.toUpperCase());
      return `<span class="v-flow-swatch"><span class="v-flow-dot" style="background:${escapeHtml(hex)}"></span>${escapeHtml(label)}</span>`;
    })
    .join('');
}

const arrow = (direction: 'left' | 'right' | 'up' | 'down', size = 20) =>
  `<span class="v-arrow is-${direction}">${icons.chevron(size)}</span>`;

const button = (act: string, label: string, content: string) =>
  `<button class="icon-link" data-act="${act}" aria-label="${label}">${content}</button>`;

const playButton = '<button class="icon-link" data-act="play"></button>';
const closeButton = () => button('motion-stop', 'Close the motion', icons.close(18));
const shrinkButton = () => button('player-row', 'Make the player smaller', arrow('down'));

function playbackModes(stages: readonly Stage[]): string {
  if (!hasStageWindows(stages)) return '';
  return `<div class="v-playback-modes" role="group" aria-label="Playback mode">
    <button data-act="motion-step-toggle" data-id="continuous">Continuous</button>
    <button data-act="motion-step-toggle" data-id="step">Step</button>
  </div>`;
}

function scrubber(stages: readonly Stage[]): string {
  const segments = stageSegments(stages);
  if (segments) return segments;
  const ticks = stages
    .map((stage) => `<i style="left:calc(8px + (100% - 16px) * ${Number(stage.progress) / 100})"></i>`)
    .join('');
  return `
    <div class="v-player-track">
      <input type="range" data-scrub="1" min="0" max="1000" value="0" aria-label="Position in the motion" />
      <span class="v-ticks" aria-hidden="true">${ticks}</span>
    </div>`;
}

/** How the motion plays, how fast, and whether the rest of the model steps back: one row of options under the controls. */
function optionsMarkup(state: PlayerState): string {
  const modes = playbackModes(state.stages);
  const speed = '<button class="v-motion-speed" data-act="motion-speed"></button>';
  return `<div class="v-player-options">${modes}${speed}${isolateButton(state)}</div>`;
}

function isolateButton(state: PlayerState): string {
  if (state.isolated === undefined) return '';
  return `<button class="v-motion-isolate" data-act="motion-isolate">${icons.isolate(18)}<span></span></button>`;
}

function rowMarkup(state: PlayerState): string {
  return `
    <span class="v-handle" aria-hidden="true"></span>
    <div class="v-player-row">
      ${playButton}
      ${button('motion-prev', 'Previous motion', arrow('left'))}
      <button class="v-player-title" data-act="motions">
        <span data-player-name></span>
        <span data-player-sub></span>
      </button>
      ${isolateButton(state)}
      ${button('motion-next', 'Next motion', arrow('right'))}
      ${button('player-detail', 'Show more of the motion', arrow('up'))}
      ${closeButton()}
    </div>
    <span class="v-player-line" aria-hidden="true"><i data-progress></i></span>`;
}

const previousStage = () => button('stage-prev', 'Previous stage', arrow('left'));
const nextStage = () => button('stage-next', 'Next stage', arrow('right'));

/**
 * Every stage's words share one cell and only the current one is seen, so the player stays as tall
 * as its longest. Stages change by themselves while a motion plays, and a player that grew with
 * them would resize the model each time.
 */
function stack(kind: 'label' | 'note', tag: 'strong' | 'p', texts: readonly string[]): string {
  const cells = texts.map((text) => `<${tag}>${escapeHtml(text)}</${tag}>`).join('');
  return `<div class="v-player-stack" data-stack="${kind}"${texts.some(Boolean) ? '' : ' hidden'}>${cells}</div>`;
}

/** The names and notes a motion goes through: one each where it has no stages. */
export function stageWords(state: Pick<PlayerState, 'name' | 'stages' | 'description'>) {
  const stages = state.stages.length ? state.stages : [{ progress: 0, label: state.name, note: '' }];
  return {
    labels: stages.map((stage) => stage.label),
    notes: stages.map((stage) => stage.note || state.description),
  };
}

/** The sheet: the list is one tap back, and the stage stepper sits above its note. */
function sheetMarkup(state: PlayerState): string {
  const words = stageWords(state);
  return `
    <span class="v-handle" aria-hidden="true"></span>
    <div class="v-player-head">
      <button class="v-player-back" data-act="motions">${arrow('left', 16)}<span>All motions</span></button>
      ${shrinkButton()}
      ${closeButton()}
    </div>
    <div class="v-player-name-row">
      <h2 data-player-name></h2>
      <div class="v-flow-legend">${legendMarkup(state.colors)}</div>
    </div>
    <div class="v-stepper">
      ${previousStage()}
      <div><span data-stage-count></span>${stack('label', 'strong', words.labels)}</div>
      ${nextStage()}
    </div>
    ${stack('note', 'p', words.notes)}
    <div class="v-player-controls">${playButton}${scrubber(state.stages)}</div>
    ${optionsMarkup(state)}`;
}

/** The card: the same, packed tighter over the model. */
function cardMarkup(state: PlayerState): string {
  const words = stageWords(state);
  return `
    <div class="v-player-head">
      <div class="v-player-heading"><span data-stage-count></span>${stack('label', 'strong', words.labels)}</div>
      ${shrinkButton()}
      ${closeButton()}
    </div>
    ${stack('note', 'p', words.notes)}
    <div class="v-player-controls">
      ${previousStage()}${playButton}${nextStage()}${scrubber(state.stages)}
    </div>
    ${optionsMarkup(state)}`;
}

function setText(root: HTMLElement, selector: string, text: string): void {
  const element = root.querySelector<HTMLElement>(selector);
  if (element && element.textContent !== text) element.textContent = text;
}

/**
 * Draws the player, then keeps its words and position current. It is called on every animation
 * frame, so it rebuilds only for another motion or shape and otherwise writes what changed.
 */
export function renderPlayerView(element: HTMLElement, state: PlayerState): void {
  const built = `${state.mode}|${state.sheet}|${state.key}|${state.stages.length}|${state.isolated !== undefined}`;
  if (element.dataset.built !== built) {
    element.dataset.built = built;
    element.dataset.mode = state.mode;
    element.dataset.sheet = String(state.sheet);
    delete element.dataset.playback;
    delete element.dataset.playing;
    delete element.dataset.isolated;
    element.classList.toggle('has-stages', state.stages.length > 0);
    element.innerHTML = state.mode === 'row'
      ? rowMarkup(state)
      : state.sheet ? sheetMarkup(state) : cardMarkup(state);
  }

  if (state.isolated !== undefined && element.dataset.isolated !== String(state.isolated)) {
    const button = element.querySelector<HTMLButtonElement>('[data-act="motion-isolate"]')!;
    const label = state.isolated ? 'Unisolate' : 'Isolate';
    element.dataset.isolated = String(state.isolated);
    button.setAttribute('aria-pressed', String(state.isolated));
    button.setAttribute('aria-label', label);
    button.title = label;
    button.querySelector('span')!.textContent = label;
  }

  const speed = element.querySelector<HTMLButtonElement>('[data-act="motion-speed"]');
  if (speed && speed.textContent !== `${state.speed}×`) {
    speed.textContent = `${state.speed}×`;
    speed.classList.toggle('is-slow', state.speed !== 1);
    speed.setAttribute('aria-label', `Speed ${state.speed}×. Change speed`);
  }

  const playing = String(state.playing);
  if (element.dataset.playing !== playing) {
    element.dataset.playing = playing;
    element.querySelectorAll<HTMLElement>('[data-act="play"]').forEach((play) => {
      play.innerHTML = state.playing ? icons.pause(20) : icons.play(20);
      play.setAttribute('aria-label', state.playing ? 'Pause' : 'Play');
    });
  }

  const count = state.stages.length;
  const stage = state.stepIndex ?? stageAt(state.stages, state.progress, state.turns);
  const mode = state.stepIndex == null ? 'continuous' : 'step';
  if (element.dataset.playback !== mode) {
    element.dataset.playback = mode;
    element.querySelectorAll<HTMLElement>('[data-act="motion-step-toggle"]').forEach(button => {
      button.setAttribute('aria-pressed', String(button.dataset.id === mode));
    });
  }
  const inStage = count ? `stage ${stage + 1} of ${count}` : '';
  setText(element, '[data-player-name]', state.name);
  // First, because a phone cuts the end off, and this player has no room for the speed button.
  const slow = state.speed === 1 ? '' : `${state.speed}× · `;
  setText(element, '[data-player-sub]', slow + playerSubtitle(state.position, state.total, stage, count));
  setText(element, '[data-stage-count]', state.sheet
    ? inStage.replace(/^s/, 'S')
    : count ? `${state.name} · ${inStage}` : playerSubtitle(state.position, state.total, -1, 0));
  for (const words of element.querySelectorAll('[data-stack]')) {
    [...words.children].forEach((child, index) => child.classList.toggle('is-current', index === Math.max(0, stage)));
  }

  const line = element.querySelector<HTMLElement>('[data-progress]');
  if (line) line.style.width = `${(state.progress * 100).toFixed(1)}%`;
  const track = element.querySelector<HTMLElement>('.v-segments');
  if (track) updateSegments(track, state.stages, stage, state.progress);
  const slider = element.querySelector<HTMLInputElement>('[data-scrub]');
  if (slider && !slider.matches(':active')) slider.value = String(Math.round(state.progress * 1000));
}
