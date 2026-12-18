import type { DevelopmentPipeline, PipelineActivity, MilestoneState, PipelineModelRecord } from '../types/pipeline.ts';
import { escapeHtml } from './html.ts';
import { icons } from './icons.ts';
import { pageHeaderActions, wirePageHeaderActions } from './app-shell.ts';
import { openSheet } from './sheet.ts';

const STATE_LABEL: Record<MilestoneState, string> = {
  done: 'Done',
  in_progress: 'Active',
  blocked: 'Blocked',
  waived: 'Waived',
  remaining: 'Pending',
};

const count = (n: number, noun: string) => (n === 0 ? `No ${noun}s` : `${n} ${noun}${n === 1 ? '' : 's'}`);

/** The release stages in order, each opening onto the models that are at it. */
export function renderPipelineView(
  container: HTMLElement,
  pipeline: DevelopmentPipeline,
  repository: string
): void {
  const { models, workflowStages } = pipeline;
  const stages: Array<{ name: string; models: PipelineModelRecord[] }> = workflowStages.map((name) => ({
    name,
    models: models.filter((m) => m.currentStage === name),
  }));
  // A record whose stage is not in the list still has to be reachable.
  const other = models.filter((m) => !workflowStages.includes(m.currentStage));
  if (other.length) stages.push({ name: 'Other', models: other });
  const furthest = stages.map((s) => s.models.length > 0).lastIndexOf(true);
  const stat = (value: number, label: string) => `<div><dt>${label}</dt><dd>${value}</dd></div>`;

  container.innerHTML = `
    <header class="page-header">
      <a class="icon-link" href="#/library" aria-label="Back to Explore">${icons.arrowLeft(24)}</a>
      <span class="page-header-title">Pipeline</span>
      ${pageHeaderActions()}
    </header>
    <main class="pipeline">
      <h1 class="wide-title">Pipeline</h1>
      <dl class="stat-strip">
        ${stat(models.length, models.length === 1 ? 'model' : 'models')}
        ${stat(models.filter((m) => m.status === 'Validated').length, 'validated')}
        ${stat(models.filter((m) => m.status === 'Under Review').length, 'in review')}
      </dl>
      <ol class="stage-list">
        ${stages
          .map(
            (stage, i) => `
          <li>
            <details ${i === furthest ? 'open' : ''}>
              <summary class="menu-row">
                <span class="stage-number">${i + 1}</span>
                <span class="menu-row-text">${escapeHtml(stage.name)}<small>${count(stage.models.length, 'model')}</small></span>
                ${icons.chevron(18)}
              </summary>
              <ul>
                ${stage.models
                  .map(
                    (m) => `
                  <li><button class="stage-model" data-model="${escapeHtml(m.id)}">${escapeHtml(m.name)}, ${m.progressPercent}%</button></li>`
                  )
                  .join('')}
              </ul>
            </details>
          </li>`
          )
          .join('')}
      </ol>
      <div data-activity hidden></div>
      <p class="fine-print">Model registry ${escapeHtml(pipeline.updatedAt.slice(0, 10))}<span data-generated></span>. Work moves on to 4212PistonEngine after review.</p>
      <a class="text-button" href="https://github.com/${escapeHtml(repository)}/issues" target="_blank" rel="noopener">GitHub issues</a>
    </main>
  `;

  wirePageHeaderActions(container);
  void loadActivity(container.querySelector<HTMLElement>("[data-activity]")!, container.querySelector<HTMLElement>("[data-generated]")!);

  container.querySelectorAll<HTMLButtonElement>('[data-model]').forEach((button) => {
    button.addEventListener('click', () => {
      const model = models.find((m) => m.id === button.dataset.model);
      if (model) openModel(model, repository);
    });
  });
}

function openModel(model: PipelineModelRecord, repository: string): void {
  const { body } = openSheet(model.name);
  const repo = `https://github.com/${repository}`;
  const issue = (n: number) =>
    `<a href="${escapeHtml(repo)}/issues/${n}" target="_blank" rel="noopener">#${n}</a>`;
  const record = (label: string, value: string) =>
    `<div class="record-row"><dt>${label}</dt><dd>${escapeHtml(value)}</dd></div>`;
  const list = (title: string, items: string[]) =>
    items.length ? `<h3 class="sheet-subtitle">${title}</h3><ul class="work-list">${items.join('')}</ul>` : '';

  body.innerHTML = `
    <dl class="record">
      ${record('Status', model.status)}
      ${record('Stage', model.currentStage)}
      ${record('Ready', `${model.progressPercent}%`)}
      ${record('Designation', model.designation)}
    </dl>
    <p>${escapeHtml(model.evidenceSummary)}</p>
    ${
      model.previewModelId
        ? `<a class="button-primary" href="#/model/${encodeURIComponent(model.previewModelId)}">Open the preview</a>`
        : '<p class="fine-print">No 3D preview yet.</p>'
    }
    ${list(
      'Still to do',
      model.remainingItems.map(
        (item) => `
        <li>${item.category === 'blocker' ? '<strong class="work-blocker">Blocker</strong> ' : ''}${escapeHtml(item.title)}
          ${item.issueNumber ? issue(item.issueNumber) : ''}
          ${item.detail ? `<small>${escapeHtml(item.detail)}</small>` : ''}</li>`
      )
    )}
    ${list(
      'Done',
      model.completedItems.map(
        (item) => `
        <li>${escapeHtml(item.title)}
          <small>${[item.date, item.detail].filter(Boolean).map((t) => escapeHtml(t!)).join(' · ')}</small></li>`
      )
    )}
    ${list(
      'Milestones',
      model.milestones.map(
        (ms) => `
        <li>${escapeHtml(ms.stage)} · ${escapeHtml(ms.date ?? STATE_LABEL[ms.state])}
          <small>${escapeHtml(ms.summary)} ${ms.issueNumber ? issue(ms.issueNumber) : ''}</small></li>`
      )
    )}
    ${
      model.relatedIssues.length
        ? `<p class="fine-print">Related issues: ${model.relatedIssues.map(issue).join(' ')}</p>`
        : ''
    }
  `;
}

export function activityMarkup(feed: PipelineActivity): string {
  const section = (title: string, items: PipelineActivity['recentChanges'] | PipelineActivity['roadmap']) => {
    if (!items.length) return '';
    const rows = items.map(item => {
      const merged = 'mergedAt' in item;
      const date = merged ? item.mergedAt : item.updatedAt;
      const url = 'https://github.com/Gideonamani/medis/' + (merged ? 'pull/' : 'issues/') + item.number;
      if (!Number.isSafeInteger(item.number) || item.url !== url) return '';
      const labels = merged ? '' : item.labels.map(label => `<span>${escapeHtml(label)}</span>`).join('');
      return `<li><a href="${url}" target="_blank" rel="noopener noreferrer">
        <strong>#${item.number}</strong> ${escapeHtml(item.title)}
        <small>${merged ? 'Merged' : 'Updated'} ${escapeHtml(date.slice(0, 10))} ${labels}</small>
      </a></li>`;
    }).join('');
    return rows ? `<li><details><summary class="menu-row">
      <span class="menu-row-text">${title}</span>${icons.chevron(18)}
    </summary><ul>${rows}</ul></details></li>` : '';
  };
  const content = section('Recent Changes', feed.recentChanges) + section('Roadmap', feed.roadmap);
  return content ? `<ul class="stage-list pipeline-activity">${content}</ul>` : '';
}

async function loadActivity(host: HTMLElement, stamp: HTMLElement): Promise<void> {
  try {
    const response = await fetch('data/activity.json');
    if (!response.ok) return;
    const feed: PipelineActivity = await response.json();
    const html = activityMarkup(feed);
    if (!html || !host.isConnected) return;
    stamp.textContent = ' · Activity ' + feed.generatedAt.slice(0, 10);
    host.innerHTML = html;
    host.hidden = false;
  } catch {
    // Local builds may omit the feed. Keep the model stages available.
  }
}
