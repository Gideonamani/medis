// The viewer's motions: which a model has, how the list groups them, and the list itself.

import { isCanonicalSystemId, SYSTEM_TAXONOMY } from '../selection/system-taxonomy.ts';
import type { AnimationClipInfo } from '../types/registry.ts';
import { escapeHtml } from './html.ts';
import { icons } from './icons.ts';

export type MotionRole = string;

export interface Motion {
  role: MotionRole;
  label: string;
  clip: string;
  reversed: boolean;
}

export interface MotionGroup {
  label: string;
  motions: Motion[];
}

const WHOLE_ENGINE: Array<[MotionRole, string]> = [
  ['operating', 'Operating'],
  ['exploded', 'Exploded'],
  ['reassembly', 'Reassembly'],
];

/**
 * The system flows the viewer offers, by clip name, with the system each belongs to. `turns` marks a clip
 * whose stages are the cylinders' turns: the last turn runs on over the loop's start, into the first.
 */
const FLOWS: Record<string, { label: string; system: string; turns?: boolean }> = {
  'airflow-induction': { label: 'Induction airflow', system: 'induction', turns: true },
  'exhaust-flow': { label: 'Exhaust flow', system: 'exhaust', turns: true },
  'airflow-four-stroke': { label: 'Four-stroke gas exchange', system: 'induction', turns: true },
  'valve-train': { label: 'Valve train', system: 'valve_mechanism', turns: true },
  'fuel-flow': { label: 'Fuel flow', system: 'fuel_metering' },
  'oil-flow': { label: 'Oil flow', system: 'lubrication' },
  'ignition-and-spark': { label: 'Ignition and spark', system: 'ignition', turns: true },
  'electrical-system': { label: 'Starting and charging (legacy)', system: 'electrical' },
  'starting-system': { label: 'Starting', system: 'starting' },
  'electrical-charging': { label: 'Charging', system: 'electrical' },
  'cooling-airflow': { label: 'Cooling airflow', system: 'cooling' },
  'propeller-drive': { label: 'Propeller thrust', system: 'propeller', turns: true },
  'environmental-heat': { label: 'Cabin & carb heat', system: 'environmental_pneumatic' },
  'controls-indicating': { label: 'Controls & tach drive', system: 'controls_indicating' },
  'fire-protection': { label: 'Fire protection', system: 'fire_protection' },
};

/** Whether a clip's stages are the cylinders' turns, round and round, rather than steps told in order. */
export const takesTurns = (clip: string): boolean => Object.hasOwn(FLOWS, clip) && Boolean(FLOWS[clip].turns);

/** The motions a model really has. A reassembly may be another clip played backwards. */
export function motionsFor(animations: readonly AnimationClipInfo[]): Motion[] {
  const whole = WHOLE_ENGINE.flatMap(([role, label]) => {
    const clip = animations.find((a) => a.role === role);
    return clip
      ? [{ role, label, clip: clip.reverseOf ?? clip.name, reversed: Boolean(clip.reverseOf) }]
      : [];
  });
  const flows = animations
    .filter((a) => a.role === 'other' && Object.hasOwn(FLOWS, a.name))
    .map((a) => ({ role: a.name, label: FLOWS[a.name].label, clip: a.name, reversed: false }));
  return [...whole, ...flows];
}

const isFlow = (motion: Motion): boolean => Object.hasOwn(FLOWS, motion.role);

/** "Air, Fuel & Thermal" reads as a caption in sentence case. */
const sentenceCase = (text: string): string => text.charAt(0) + text.slice(1).toLowerCase();

/**
 * The list's groups: the whole-engine motions, then each system flow under its tier, in the order
 * the Systems list uses. `systems` is what the model's study says a clip belongs to; without it the
 * clip's name decides. Empty groups are left out.
 */
export function groupMotions(
  motions: readonly Motion[],
  systems: ReadonlyMap<string, string> = new Map(),
): MotionGroup[] {
  const order: string[] = SYSTEM_TAXONOMY.systems.map((s) => s.id);
  const systemOf = (motion: Motion): string => {
    const named = systems.get(motion.clip);
    return named && isCanonicalSystemId(named) ? named : FLOWS[motion.role].system;
  };
  const flows = motions.filter(isFlow);
  const groups = [
    { label: 'Whole engine', motions: motions.filter((m) => !isFlow(m)) },
    ...SYSTEM_TAXONOMY.tiers.map((tier) => ({
      label: sentenceCase(tier.label),
      motions: flows
        .filter((m) => SYSTEM_TAXONOMY.systems.find((s) => s.id === systemOf(m))?.tier === tier.id)
        .sort((a, b) => order.indexOf(systemOf(a)) - order.indexOf(systemOf(b))),
    })),
  ];
  return groups.filter((group) => group.motions.length);
}

/** Scrubber position (0–1) for a clip time, and back. Reversed clips run from their end. */
export function clipProgress(time: number, duration: number, reversed: boolean): number {
  if (duration <= 0) return 0;
  const progress = Math.min(1, Math.max(0, time / duration));
  return reversed ? 1 - progress : progress;
}

export function clipTime(progress: number, duration: number, reversed: boolean): number {
  return (reversed ? 1 - progress : progress) * duration;
}

/** The list's rows. `stages` counts each flow's captioned stages, by clip name. */
export function motionListMarkup(
  groups: readonly MotionGroup[],
  stages: ReadonlyMap<string, number> = new Map(),
): string {
  return groups.map((group) => `
    <div class="v-motion-group" role="group" aria-label="${escapeHtml(group.label)}">
      <h3 aria-hidden="true">${escapeHtml(group.label)}</h3>
      ${group.motions.map((motion) => {
        const count = isFlow(motion) ? (stages.get(motion.clip) ?? 0) : 0;
        return `
          <button class="v-motion-row" data-act="motion" data-id="${escapeHtml(motion.role)}" aria-pressed="false">
            ${icons.play(14)}${icons.bars(16)}
            <span class="v-motion-name">${escapeHtml(motion.label)}</span>
            ${count ? `<span class="v-motion-stages">${count} ${count === 1 ? 'stage' : 'stages'}</span>` : ''}
          </button>`;
      }).join('')}
    </div>`).join('');
}

/** Draws the list's panel once, so it keeps its scroll position and focus while motions change. */
export function renderMotionList(
  container: HTMLElement,
  groups: readonly MotionGroup[],
  stages: ReadonlyMap<string, number>,
): void {
  if (container.dataset.panel === 'motions') return;
  container.dataset.panel = 'motions';
  container.innerHTML = `
    <div class="v-panel v-panel-motions">
      <div class="v-panel-head">
        <h2>Motions</h2>
        <button class="icon-link" data-act="motions" aria-label="Close the motions list">${icons.close(20)}</button>
      </div>
      <div class="v-segmented v-order-switch" role="group" aria-label="Order of the motions">
        <button data-act="order-mode" data-id="standard">Standard</button>
        <button data-act="order-mode" data-id="mine">My order</button>
      </div>
      <div class="v-panel-scroll" data-motion-body>${motionListMarkup(groups, stages)}</div>
      <div class="v-motion-opens">
        <span>Opens to</span>
        <div class="v-segmented" role="group" aria-label="The Motions button opens to">
          <button data-act="opens-to" data-id="list">Full menu</button>
          <button data-act="opens-to" data-id="detail">Detail</button>
          <button data-act="opens-to" data-id="row">One row</button>
        </div>
      </div>
    </div>`;
}
