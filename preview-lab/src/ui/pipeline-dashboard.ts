import type { DevelopmentPipeline, MilestoneState, PipelineModelRecord } from '../types/pipeline.ts';
import type { DevelopmentStatus } from '../types/registry.ts';
import { icons } from './icons.ts';

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function statusBadgeClass(status: DevelopmentStatus): string {
  switch (status) {
    case 'Experimental':
      return 'badge-experimental';
    case 'Under Review':
      return 'badge-under-review';
    case 'Validated':
      return 'badge-validated';
    case 'Released':
      return 'badge-released';
  }
}

function stateLabel(state: MilestoneState): string {
  switch (state) {
    case 'done':
      return 'Done';
    case 'in_progress':
      return 'Active';
    case 'blocked':
      return 'Blocked';
    case 'waived':
      return 'Waived';
    case 'remaining':
      return 'Pending';
  }
}

export function renderPipelineDashboard(
  container: HTMLElement,
  pipeline: DevelopmentPipeline,
  handlers: {
    onOpenModel: (modelId: string) => void;
    onOpenLibrary: () => void;
  }
): void {
  let statusFilter: DevelopmentStatus | 'All' = 'All';

  const repoUrl = `https://github.com/${pipeline.repository}`;
  const totalModels = pipeline.models.length;
  const stagedCount = pipeline.models.filter((m) => Boolean(m.previewModelId)).length;
  const completeClipsCount = pipeline.models.filter((m) => m.completeness.complete).length;
  const openBlockers = pipeline.models.reduce(
    (sum, m) => sum + m.remainingItems.filter((i) => i.category === 'blocker').length,
    0
  );
  const avgProgress = Math.round(
    pipeline.models.reduce((sum, m) => sum + m.progressPercent, 0) / Math.max(1, totalModels)
  );

  function render(): void {
    const visibleModels = pipeline.models.filter(
      (m) => statusFilter === 'All' || m.status === statusFilter
    );

    container.innerHTML = `
      <main class="page-main">
        <div style="display:flex; justify-content:space-between; align-items:flex-end; flex-wrap:wrap; gap:12px; margin-bottom:18px;">
          <div>
            <div style="font-size:0.75rem; font-weight:700; text-transform:uppercase; letter-spacing:0.08em; color:var(--accent);">
              MEDIS Design &amp; Release Tracker
            </div>
            <h1 style="margin:4px 0 6px; font-size:1.6rem; letter-spacing:-0.02em;">
              3D Model Development Pipeline &amp; Timeline
            </h1>
            <p style="margin:0; color:var(--text-secondary); font-size:0.9rem; max-width:740px;">
              Live overview of every aircraft engine, installation, and component in development — showing completed engineering
              milestones, active blockers, MEDIS completeness gates, and remaining work before promotion to 4212PistonEngine.
            </p>
          </div>
          <div style="display:flex; gap:8px; align-items:center;">
            <a class="btn btn-sm" href="${escapeHtml(repoUrl)}/issues" target="_blank" rel="noopener">
              GitHub Issues ${icons.externalLink(14)}
            </a>
            <button class="btn btn-primary btn-sm" data-back-lib="1">
              ${icons.grid(15)} Browse 3D Previews
            </button>
          </div>
        </div>

        <section class="pipeline-flow" aria-label="MEDIS release workflow stages">
          ${pipeline.workflowStages
            .map(
              (stage, i) => `
            <span class="pipeline-flow-step"><strong>${i + 1}.</strong> ${escapeHtml(stage)}</span>
            ${i < pipeline.workflowStages.length - 1 ? '<span class="pipeline-flow-arrow">→</span>' : ''}`
            )
            .join('')}
        </section>

        <section class="pipeline-kpi-grid">
          <div class="kpi-card">
            <div class="kpi-value">${totalModels}</div>
            <div class="kpi-label">Models Tracked in Pipeline</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-value">${stagedCount} / ${totalModels}</div>
            <div class="kpi-label">Interactive 3D Previews Live</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-value">${completeClipsCount} / ${totalModels}</div>
            <div class="kpi-label">Motion-Complete (3/3 Roles)</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-value">${avgProgress}%</div>
            <div class="kpi-label">Average Release Readiness</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-value" style="color:${openBlockers > 0 ? 'var(--danger)' : 'var(--status-val-fg)'};">${openBlockers}</div>
            <div class="kpi-label">Active Release Blockers</div>
          </div>
        </section>

        <section class="filter-bar">
          <div class="filter-group">
            ${(['All', 'Validated', 'Under Review', 'Experimental', 'Released'] as const)
              .map(
                (st) => `
              <button class="chip-btn ${statusFilter === st ? 'active' : ''}" data-pipe-status="${st}">
                ${st}
              </button>`
              )
              .join('')}
          </div>
          <span style="font-size:0.78rem; color:var(--text-muted); font-family:var(--font-mono);">
            Last synced: ${escapeHtml(pipeline.updatedAt.slice(0, 10))}
          </span>
        </section>

        <section class="pipeline-list">
          ${visibleModels.map((record) => renderPipelineCard(record, repoUrl)).join('')}
        </section>
      </main>
    `;

    container.querySelector('[data-back-lib]')?.addEventListener('click', () => {
      handlers.onOpenLibrary();
    });

    container.querySelectorAll<HTMLButtonElement>('[data-pipe-status]').forEach((btn) => {
      btn.addEventListener('click', () => {
        statusFilter = (btn.dataset.pipeStatus as DevelopmentStatus | 'All') ?? 'All';
        render();
      });
    });

    container.querySelectorAll<HTMLButtonElement>('[data-open-model]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const id = btn.dataset.openModel;
        if (id) handlers.onOpenModel(id);
      });
    });
  }

  render();
}

function renderPipelineCard(m: PipelineModelRecord, repoUrl: string): string {
  const issueLinks = m.relatedIssues
    .map(
      (num) =>
        `<a class="badge badge-neutral" href="${escapeHtml(repoUrl)}/issues/${num}" target="_blank" rel="noopener">#${num}</a>`
    )
    .join(' ');

  return `
    <article class="pipeline-card">
      <div class="pipeline-card-top">
        <div>
          <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap; margin-bottom:4px;">
            <h2 style="margin:0; font-size:1.12rem;">${escapeHtml(m.name)}</h2>
            <span class="badge ${statusBadgeClass(m.status)}">${escapeHtml(m.status)}</span>
            <span class="badge badge-neutral">${escapeHtml(m.category)}</span>
          </div>
          <div style="font-size:0.8rem; color:var(--text-muted); font-family:var(--font-mono);">
            ${escapeHtml(m.designation)} · Current stage: <strong style="color:var(--text-primary);">${escapeHtml(m.currentStage)}</strong>
          </div>
        </div>
        <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
          ${issueLinks}
          ${
            m.previewModelId
              ? `<button class="btn btn-primary btn-sm" data-open-model="${escapeHtml(m.previewModelId)}">
                  ${icons.cube(15)} Inspect 3D Preview
                </button>`
              : `<span class="badge badge-neutral">Preview GLB not yet staged</span>`
          }
        </div>
      </div>

      <div style="display:flex; justify-content:space-between; align-items:center; font-size:0.78rem; color:var(--text-secondary);">
        <span>${escapeHtml(m.evidenceSummary)}</span>
        <strong style="font-family:var(--font-mono); white-space:nowrap; margin-left:10px;">${m.progressPercent}% ready</strong>
      </div>
      <div class="progress-track" role="progressbar" aria-valuenow="${m.progressPercent}" aria-valuemin="0" aria-valuemax="100">
        <div class="progress-fill" style="width:${m.progressPercent}%"></div>
      </div>

      <div class="milestone-rail">
        ${m.milestones
          .map(
            (ms) => `
          <div class="milestone-node state-${escapeHtml(ms.state)}">
            <div class="milestone-node-head">
              <span>${escapeHtml(ms.stage)}</span>
              <span class="milestone-date">${escapeHtml(ms.date ?? stateLabel(ms.state))}</span>
            </div>
            <div class="milestone-desc">
              ${escapeHtml(ms.summary)}
              ${
                ms.issueNumber
                  ? ` <a href="${escapeHtml(repoUrl)}/issues/${ms.issueNumber}" target="_blank" rel="noopener">#${ms.issueNumber}</a>`
                  : ''
              }
            </div>
          </div>`
          )
          .join('')}
      </div>

      <div class="pipeline-columns">
        <div class="task-box">
          <h4>Completed (${m.completedItems.length})</h4>
          <ul class="task-list">
            ${m.completedItems
              .map(
                (item) => `
              <li class="task-item">
                <span class="task-item-icon done">${icons.check(15)}</span>
                <div>
                  <strong>${escapeHtml(item.title)}</strong>
                  ${item.date ? `<span style="color:var(--text-muted); font-family:var(--font-mono); font-size:0.72rem;"> (${escapeHtml(item.date)})</span>` : ''}
                  ${item.detail ? `<div style="color:var(--text-secondary); font-size:0.77rem;">${escapeHtml(item.detail)}</div>` : ''}
                </div>
              </li>`
              )
              .join('')}
          </ul>
        </div>

        <div class="task-box">
          <h4>Remaining to Release (${m.remainingItems.length})</h4>
          <ul class="task-list">
            ${m.remainingItems
              .map(
                (item) => `
              <li class="task-item">
                <span class="task-item-icon ${item.category === 'blocker' ? 'blocker' : 'remaining'}">
                  ${item.category === 'blocker' ? icons.alert(15) : icons.clock(15)}
                </span>
                <div>
                  ${item.category === 'blocker' ? '<span class="badge badge-danger" style="margin-right:4px;">Blocker</span>' : ''}
                  <strong>${escapeHtml(item.title)}</strong>
                  ${
                    item.issueNumber
                      ? ` <a href="${escapeHtml(repoUrl)}/issues/${item.issueNumber}" target="_blank" rel="noopener">#${item.issueNumber}</a>`
                      : ''
                  }
                  ${item.detail ? `<div style="color:var(--text-secondary); font-size:0.77rem;">${escapeHtml(item.detail)}</div>` : ''}
                </div>
              </li>`
              )
              .join('')}
          </ul>
        </div>
      </div>
    </article>
  `;
}
