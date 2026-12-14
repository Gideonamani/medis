import type { PreviewModelEntry } from '../types/registry.ts';
import type { SceneStateV1 } from '../types/scene-state.ts';
import type { FeedbackCategory } from '../types/viewer.ts';
import {
  buildGitHubIssueDraftUrl,
  createFeedbackReport,
  FEEDBACK_CATEGORIES,
  formatFeedbackMarkdown,
  triggerFileDownload,
} from '../feedback/feedback-reporter.ts';
import { escapeHtml } from './html.ts';
import { icons } from './icons.ts';
import { shortName } from './model-text.ts';
import { openSheet } from './sheet.ts';
import { showToast } from './toast.ts';

export interface ReportContext {
  repository: string;
  entry: PreviewModelEntry;
  part: { id: string; label: string } | null;
  state: SceneStateV1;
  shareUrl: string;
  onSavePicture: () => void;
}

/** Writes a report on the model or part in view and hands it to GitHub as a filled-in draft. */
export function openReportSheet(context: ReportContext): void {
  const { body } = openSheet('Report an issue');
  const issues = `https://github.com/${context.repository}/issues`;
  body.innerHTML = `
    <dl class="record">
      <div class="record-row"><dt>Model</dt><dd>${escapeHtml(shortName(context.entry))}</dd></div>
      <div class="record-row"><dt>Part</dt><dd>${escapeHtml(context.part?.label ?? 'None selected')}</dd></div>
      <div class="record-row"><dt>Camera view</dt><dd>Attached</dd></div>
    </dl>
    <textarea class="report-field report-text" data-report-text="1" aria-label="What is wrong?" placeholder="What is wrong?"></textarea>
    <details class="report-more">
      <summary>Add details or save a copy</summary>
      <label>Kind of report
        <select class="report-field" data-report-kind="1">
          ${FEEDBACK_CATEGORIES.map((c) => `<option>${escapeHtml(c)}</option>`).join('')}
        </select>
      </label>
      <label>Reference: figure, manual page or photo
        <input class="report-field" data-report-ref="1" type="text" />
      </label>
      <div class="report-saves">
        <button class="text-button" data-save="picture">Save a picture</button>
        <button class="text-button" data-save="md">Save report (.md)</button>
        <button class="text-button" data-save="json">Save data (.json)</button>
      </div>
    </details>
    <button class="button-primary" data-send="1">Continue on GitHub ${icons.externalLink(16)}</button>
    <p class="fine-print">Opens a filled-in issue for you to check and submit. Nothing is sent from this page.</p>
    <a class="text-button sheet-center" href="${escapeHtml(issues)}" target="_blank" rel="noopener">See known issues</a>
  `;

  const value = (selector: string) =>
    body.querySelector<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>(selector)!.value;
  const report = () =>
    createFeedbackReport({
      repository: context.repository,
      entry: context.entry,
      category: value('[data-report-kind]') as FeedbackCategory,
      description: value('[data-report-text]'),
      referenceEvidence: value('[data-report-ref]'),
      selectedComponentId: context.part?.id ?? null,
      selectedComponentLabel: context.part?.label ?? null,
      shareableUrl: context.shareUrl,
      sceneState: context.state,
    });

  body.addEventListener('click', (event) => {
    const button = (event.target as HTMLElement).closest<HTMLElement>('[data-send], [data-save]');
    if (!button) return;
    if (button.hasAttribute('data-send')) {
      window.open(buildGitHubIssueDraftUrl(report()), '_blank', 'noopener');
    } else if (button.dataset.save === 'picture') {
      context.onSavePicture();
    } else {
      const markdown = button.dataset.save === 'md';
      triggerFileDownload(
        `medis-feedback-${context.entry.id}.${markdown ? 'md' : 'json'}`,
        markdown ? formatFeedbackMarkdown(report()) : JSON.stringify(report(), null, 2),
        markdown ? 'text/markdown' : 'application/json'
      );
      showToast('Report saved');
    }
  });
}
