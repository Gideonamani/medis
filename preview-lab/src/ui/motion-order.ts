// The reader's own order for a model's motions: which come first, and which to skip.

import { escapeHtml } from './html.ts';
import { icons } from './icons.ts';
import type { Motion } from './motions.ts';

export interface MotionOrderChoice {
  /** Whether the reader's own order is in use, or the standard one. */
  mine: boolean;
  /** Roles in the reader's order. Kept when the standard order is chosen again. */
  order: string[];
  skipped: string[];
}

export const STANDARD_ORDER: MotionOrderChoice = { mine: false, order: [], skipped: [] };

/**
 * The motions the arrows follow, and those left out. The reader's order covers the motions it names;
 * any it does not (a model with a new motion) follow it, in the standard order.
 */
export function orderMotions(
  standard: readonly Motion[],
  choice: MotionOrderChoice
): { played: Motion[]; skipped: Motion[] } {
  if (!choice.mine) return { played: [...standard], skipped: [] };
  const byRole = new Map(standard.map((motion) => [motion.role, motion]));
  const named = choice.order.filter((role, i) => byRole.has(role) && choice.order.indexOf(role) === i);
  const all = [...named, ...standard.map((m) => m.role).filter((role) => !named.includes(role))];
  const skipped = new Set(choice.skipped);
  return {
    played: all.filter((role) => !skipped.has(role)).map((role) => byRole.get(role)!),
    skipped: all.filter((role) => skipped.has(role)).map((role) => byRole.get(role)!),
  };
}

/** The roles in full, played first and skipped after, as they are drawn and saved. */
export function fullOrder(played: readonly Motion[], skipped: readonly Motion[]): string[] {
  return [...played, ...skipped].map((motion) => motion.role);
}

/** The first time a reader chooses their own order it starts as the standard one. */
export function startOwnOrder(standard: readonly Motion[], choice: MotionOrderChoice): MotionOrderChoice {
  return {
    mine: true,
    order: choice.order.length ? choice.order : standard.map((motion) => motion.role),
    skipped: choice.skipped,
  };
}

export function moveRole(order: readonly string[], role: string, to: number): string[] {
  const from = order.indexOf(role);
  if (from < 0) return [...order];
  const next = order.filter((r) => r !== role);
  next.splice(Math.max(0, Math.min(next.length, to)), 0, role);
  return next;
}

export function toggleSkipped(choice: MotionOrderChoice, role: string): MotionOrderChoice {
  const skipped = choice.skipped.includes(role)
    ? choice.skipped.filter((r) => r !== role)
    : [...choice.skipped, role];
  return { ...choice, skipped };
}

/** Reads what was saved, ignoring anything that is not the right shape. */
export function parseOrderChoice(saved: string | null): MotionOrderChoice {
  try {
    const value = JSON.parse(saved ?? 'null') as Partial<MotionOrderChoice> | null;
    const roles = (list: unknown): string[] =>
      Array.isArray(list) ? list.filter((role): role is string => typeof role === 'string') : [];
    if (!value || typeof value !== 'object') return { ...STANDARD_ORDER };
    return { mine: value.mine === true, order: roles(value.order), skipped: roles(value.skipped) };
  } catch {
    return { ...STANDARD_ORDER };
  }
}

/** The editor: rows to drag and untick, and those skipped below. */
export function orderEditorMarkup(played: readonly Motion[], skipped: readonly Motion[]): string {
  const row = (motion: Motion, index: number | null, on: boolean) => `
    <li class="v-order-row${on ? '' : ' is-skipped'}" data-role="${escapeHtml(motion.role)}">
      <button class="v-order-grip" data-grip="1" aria-label="Move ${escapeHtml(motion.label)}. Arrow keys also move it.">${icons.grip(18)}</button>
      <span class="v-order-index" aria-hidden="true">${index === null ? '–' : index}</span>
      <button class="v-order-name" data-act="motion" data-id="${escapeHtml(motion.role)}">${escapeHtml(motion.label)}</button>
      <button class="v-order-check" role="checkbox" aria-checked="${on}" data-act="order-skip" data-id="${escapeHtml(motion.role)}"
        aria-label="Play ${escapeHtml(motion.label)}">${on ? icons.check(16) : ''}</button>
    </li>`;
  return `
    <p class="v-order-hint">Drag to reorder · untick to skip</p>
    <ol class="v-order-list" data-order-list="played">${played.map((m, i) => row(m, i + 1, true)).join('')}</ol>
    ${skipped.length ? `<h3 class="v-order-skipped">Skipped</h3>
    <ol class="v-order-list" data-order-list="skipped">${skipped.map((m) => row(m, null, false)).join('')}</ol>` : ''}
    <button class="text-button v-order-reset" data-act="order-reset">Reset to standard order</button>`;
}
