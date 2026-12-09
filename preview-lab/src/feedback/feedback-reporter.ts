import type { PreviewModelEntry } from '../types/registry.ts';
import type { SceneStateV1 } from '../types/scene-state.ts';
import type { FeedbackCategory } from '../types/viewer.ts';

export const FEEDBACK_CATEGORIES: readonly FeedbackCategory[] = [
  'Geometry inaccuracies',
  'Missing components',
  'Incorrect component positioning',
  'Incorrect pipe or cable routing',
  'Missing technical information',
  'Visualisation ideas',
  'Animation ideas',
  'Proposed design improvements',
];

export interface FeedbackReportPayload {
  schema: 'medis.feedback-report/v1';
  createdAt: string;
  repository: string;
  category: FeedbackCategory;
  modelId: string;
  modelName: string;
  revision: string;
  selectedComponentId: string | null;
  selectedComponentLabel: string | null;
  description: string;
  referenceEvidence?: string;
  shareableUrl: string;
  sceneState: SceneStateV1;
}

export function formatFeedbackMarkdown(report: FeedbackReportPayload): string {
  const lines = [
    `## Observation Category`,
    report.category,
    '',
    `## Model Context`,
    `- **Model:** ${report.modelName} (\`${report.modelId}\`)`,
    `- **Revision:** \`${report.revision}\``,
    `- **Selected Component:** ${
      report.selectedComponentId
        ? `${report.selectedComponentLabel ?? report.selectedComponentId} (\`${report.selectedComponentId}\`)`
        : '_None selected_'
    }`,
    `- **Hidden Parts Count:** ${report.sceneState.hidden?.length ?? 0}`,
    `- **Visualisation Mode:** ${report.sceneState.vizMode ?? 'solid'}`,
    `- **Shareable Scene Link:** [Open exact perspective in MEDIS Preview Lab](${report.shareableUrl})`,
    '',
    `## Description`,
    report.description.trim() || '_Describe the geometry issue, routing discrepancy, or improvement proposal._',
    '',
  ];

  if (report.referenceEvidence?.trim()) {
    lines.push('## Reference / Evidence (IPC figure, manual, photo)', report.referenceEvidence.trim(), '');
  }

  lines.push(
    '## Scene State Snapshot (`medis.scene-state/v1`)',
    '```json',
    JSON.stringify(report.sceneState, null, 2),
    '```',
    '',
    '_Submitted from the MEDIS Interactive 3D Model Preview Lab (visual QA inspection — not an airworthiness or maintenance approval)._'
  );
  return lines.join('\n');
}

/**
 * Generates a pre-filled GitHub Issue draft URL with zero client-side credentials or tokens.
 */
export function buildGitHubIssueDraftUrl(report: FeedbackReportPayload): string {
  const titlePrefix = `[Preview QA] ${report.modelId}`;
  const partSuffix = report.selectedComponentLabel ? ` — ${report.selectedComponentLabel}` : '';
  const title = `${titlePrefix}${partSuffix}: ${report.category}`.slice(0, 140);

  let body = formatFeedbackMarkdown(report);
  // Keep URL well within GitHub's GET query length ceiling (~6.5 KB).
  if (body.length > 5200) {
    body = `${body.slice(0, 5000)}\n\n…_(truncated for URL length; attach downloaded feedback JSON if needed)_`;
  }

  const params = new URLSearchParams();
  params.set('title', title);
  params.set('body', body);
  params.set('labels', 'preview-feedback');

  return `https://github.com/${report.repository}/issues/new?${params.toString()}`;
}

export function triggerFileDownload(filename: string, content: string, mimeType: string): void {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function triggerDataUrlDownload(filename: string, dataUrl: string): void {
  const a = document.createElement('a');
  a.href = dataUrl;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
}

export function createFeedbackReport(params: {
  repository: string;
  entry: PreviewModelEntry;
  category: FeedbackCategory;
  description: string;
  referenceEvidence?: string;
  selectedComponentId: string | null;
  selectedComponentLabel: string | null;
  shareableUrl: string;
  sceneState: SceneStateV1;
}): FeedbackReportPayload {
  return {
    schema: 'medis.feedback-report/v1',
    createdAt: new Date().toISOString(),
    repository: params.repository,
    category: params.category,
    modelId: params.entry.id,
    modelName: params.entry.name,
    revision: params.entry.revision,
    selectedComponentId: params.selectedComponentId,
    selectedComponentLabel: params.selectedComponentLabel,
    description: params.description,
    referenceEvidence: params.referenceEvidence,
    shareableUrl: params.shareableUrl,
    sceneState: params.sceneState,
  };
}
