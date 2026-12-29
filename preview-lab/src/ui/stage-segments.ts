import { escapeHtml } from './html.ts';
import type { Stage } from './motion-player.ts';

export function stageWindow(stages: readonly Stage[], index: number): [number, number] {
  return [stages[index].progress / 100, (stages[index + 1]?.progress ?? 100) / 100];
}

export function stageFill(stages: readonly Stage[], index: number, progress: number): number {
  const [start, end] = stageWindow(stages, index);
  return Math.max(0, Math.min(1, (progress - start) / (end - start)));
}

/** Keep the range input for clips without a complete sequence of positive windows. */
export function hasStageWindows(stages: readonly Stage[]): boolean {
  return stages.length >= 2 && stages[0].progress >= 0 &&
    !stages.some(({ progress }, i) => !Number.isFinite(progress) ||
        progress >= (stages[i + 1]?.progress ?? 100));
}

export function stageSegments(stages: readonly Stage[]): string {
  if (!hasStageWindows(stages)) return '';
  const buttons = stages.map((stage, i) => {
    const width = (stages[i + 1]?.progress ?? 100) - stage.progress;
    const label = escapeHtml(`Stage ${i + 1}: ${stage.label}`);
    return `<button type="button" data-act="stage-seek" data-stage-index="${i}"
      style="flex-basis:${width}%" aria-label="${label}" title="${label}"></button>`;
  });
  return `<div class="v-player-track v-segments" role="group" aria-label="Seek to stage">${buttons.join('')}</div>`;
}

export function updateSegments(track: HTMLElement, stages: readonly Stage[], active: number, progress: number) {
  // At the start of a loop the last cylinder's turn may still be running: no stage of this round is done yet.
  const carried = progress * 100 < stages[0].progress - 0.05;
  const drawn = `${active}${carried ? ' carried' : ''}`;
  if (track.dataset.active !== drawn) {
    track.dataset.active = drawn;
    Array.from(track.children).forEach((button, index) => {
      button.setAttribute('aria-current', index === active ? 'step' : 'false');
      button.classList.toggle('is-complete', !carried && index < active);
    });
  }
  const current = track.children[active] as HTMLElement | undefined;
  current?.style.setProperty('--fill', `${stageFill(stages, active, progress) * 100}%`);
}
