import type { DevelopmentStatus, ModelCategory, ModelRegistry, PreviewModelEntry } from '../types/registry.ts';
import type { DevelopmentPipeline } from '../types/pipeline.ts';
import { hasIpcForEngine } from '../ipc/ipc-catalog.ts';
import { icons } from './icons.ts';

function formatBytes(bytes: number): string {
  if (bytes >= 1048576) return `${(bytes / 1048576).toFixed(2)} MB`;
  if (bytes >= 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${bytes} B`;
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

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

export function renderLibraryView(
  container: HTMLElement,
  registry: ModelRegistry,
  pipeline: DevelopmentPipeline,
  handlers: {
    onOpenModel: (modelId: string) => void;
    onOpenIpc?: (modelId: string) => void;
    onOpenPipeline: () => void;
  }
): void {
  let selectedCategory: ModelCategory | 'All' = 'All';
  let selectedStatus: DevelopmentStatus | 'All' = 'All';
  let searchQuery = '';

  const categories: Array<ModelCategory | 'All'> = [
    'All',
    'Powerplant Installation',
    'Piston Engine',
    'Accessory Component',
  ];
  const statuses: Array<DevelopmentStatus | 'All'> = [
    'All',
    'Experimental',
    'Under Review',
    'Validated',
    'Released',
  ];

  const featured = registry.models.find((m) => m.featured) ?? registry.models[0];
  const totalTransferBytes = registry.models.reduce((acc, m) => acc + m.asset.transferBytes, 0);
  const completeCount = registry.models.filter((m) => m.completeness.complete).length;

  function render(): void {
    const filtered = registry.models.filter((m) => {
      if (selectedCategory !== 'All' && m.category !== selectedCategory) return false;
      if (selectedStatus !== 'All' && m.status !== selectedStatus) return false;
      if (searchQuery.trim()) {
        const q = searchQuery.trim().toLowerCase();
        const hay = `${m.name} ${m.designation} ${m.id} ${m.summary} ${m.revision}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    container.innerHTML = `
      <main class="page-main">
        <section class="hero-banner">
          <div>
            <div class="hero-kicker">MEDIS Staging &amp; Visual QA Environment</div>
            <h1>Interactive 3D Engineering Preview Lab</h1>
            <p>
              Explore parametric aircraft piston engines and complete firewall-forward installations directly in the browser.
              Progressively hide outer cowlings, baffles, and housings to inspect internal geometry, check routing clearances,
              and report observations before models are approved for
              <a href="${escapeHtml(registry.productionPlatform.url)}" target="_blank" rel="noopener" style="color:var(--accent-text);">
                ${escapeHtml(registry.productionPlatform.name)}
              </a>.
            </p>
            <div class="hero-actions">
              ${
                featured
                  ? `<button class="btn btn-primary" data-open-model="${escapeHtml(featured.id)}">
                      ${icons.cube(16)} Open ${escapeHtml(featured.name)}
                    </button>`
                  : ''
              }
              <button class="btn btn-ghost-light" data-open-pipeline="1">
                ${icons.timeline(16)} View Development Pipeline (${pipeline.models.length} models)
              </button>
            </div>
          </div>
          <div class="hero-stats">
            <div class="hero-stat">
              <div class="hero-stat-val">${registry.models.length}</div>
              <div class="hero-stat-lbl">Staged 3D Previews</div>
            </div>
            <div class="hero-stat">
              <div class="hero-stat-val">${pipeline.models.length}</div>
              <div class="hero-stat-lbl">Models in Dev Pipeline</div>
            </div>
            <div class="hero-stat">
              <div class="hero-stat-val">${completeCount} / ${registry.models.length}</div>
              <div class="hero-stat-lbl">Motion-Complete Builds</div>
            </div>
            <div class="hero-stat">
              <div class="hero-stat-val">${formatBytes(totalTransferBytes)}</div>
              <div class="hero-stat-lbl">Total Compressed Pack</div>
            </div>
          </div>
        </section>

        <section class="filter-bar">
          <div class="filter-group" aria-label="Category filter">
            ${categories
              .map(
                (cat) => `
              <button class="chip-btn ${selectedCategory === cat ? 'active' : ''}" data-cat="${escapeHtml(cat)}">
                ${escapeHtml(cat)}
              </button>`
              )
              .join('')}
          </div>
          <div class="filter-group" aria-label="Status filter">
            ${statuses
              .map(
                (st) => `
              <button class="chip-btn ${selectedStatus === st ? 'active' : ''}" data-status="${escapeHtml(st)}">
                ${escapeHtml(st)}
              </button>`
              )
              .join('')}
            <input
              type="search"
              class="search-input"
              placeholder="Search models, parts, revisions…"
              value="${escapeHtml(searchQuery)}"
              data-search="1"
              aria-label="Search models"
            />
          </div>
        </section>

        <section class="model-grid">
          ${
            filtered.length > 0
              ? filtered.map((m) => renderModelCard(m)).join('')
              : `<div style="grid-column: 1 / -1; text-align:center; padding: 48px 16px; color: var(--text-muted);">
                  No models match the active filters.
                </div>`
          }
        </section>
      </main>
    `;

    container.querySelectorAll<HTMLButtonElement>('[data-open-model]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const id = btn.dataset.openModel;
        if (id) handlers.onOpenModel(id);
      });
    });

    container.querySelectorAll<HTMLButtonElement>('[data-open-ipc]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const id = btn.dataset.openIpc;
        if (id) handlers.onOpenIpc?.(id);
      });
    });

    container.querySelector('[data-open-pipeline]')?.addEventListener('click', () => {
      handlers.onOpenPipeline();
    });

    container.querySelectorAll<HTMLButtonElement>('[data-cat]').forEach((btn) => {
      btn.addEventListener('click', () => {
        selectedCategory = (btn.dataset.cat as ModelCategory | 'All') ?? 'All';
        render();
      });
    });

    container.querySelectorAll<HTMLButtonElement>('[data-status]').forEach((btn) => {
      btn.addEventListener('click', () => {
        selectedStatus = (btn.dataset.status as DevelopmentStatus | 'All') ?? 'All';
        render();
      });
    });

    const searchEl = container.querySelector<HTMLInputElement>('[data-search]');
    if (searchEl) {
      searchEl.addEventListener('input', () => {
        searchQuery = searchEl.value;
        render();
        const fresh = container.querySelector<HTMLInputElement>('[data-search]');
        if (fresh) {
          fresh.focus();
          fresh.setSelectionRange(searchQuery.length, searchQuery.length);
        }
      });
    }
  }

  render();
}

function renderModelCard(m: PreviewModelEntry): string {
  const opClass = m.completeness.operating === 'present' ? 'ok' : m.completeness.operating === 'waived' ? 'waived' : 'missing';
  const exClass = m.completeness.exploded === 'present' ? 'ok' : m.completeness.exploded === 'waived' ? 'waived' : 'missing';
  const reClass =
    m.completeness.reassembly === 'present' || m.completeness.reassembly === 'reverse'
      ? 'ok'
      : m.completeness.reassembly === 'waived'
        ? 'waived'
        : 'missing';

  return `
    <article class="model-card">
      <div class="model-thumb">
        <img
          src="${escapeHtml(m.thumbnail)}"
          alt="${escapeHtml(m.name)} preview render"
          loading="lazy"
          onerror="this.style.display='none'"
        />
        <div class="model-thumb-badges">
          <span class="badge ${statusBadgeClass(m.status)}">${escapeHtml(m.status)}</span>
          <span class="badge badge-neutral">${escapeHtml(m.category)}</span>
        </div>
      </div>
      <div class="model-card-body">
        <div>
          <h2 class="model-card-title">${escapeHtml(m.name)}</h2>
          <div class="model-card-designation">${escapeHtml(m.designation)}</div>
        </div>
        <p class="model-card-summary">${escapeHtml(m.summary)}</p>
        <div class="model-meta-grid">
          <div>Revision: <strong>${escapeHtml(m.revision)}</strong></div>
          <div>Updated: <strong>${escapeHtml(m.lastUpdated)}</strong></div>
          <div>Transfer: <strong>${formatBytes(m.asset.transferBytes)}</strong> (.gz)</div>
          <div>Parts: <strong>${m.metrics.partsCount.toLocaleString()}</strong> · ${(m.metrics.triangleCount / 1000).toFixed(0)}k tris</div>
        </div>
        <div class="completeness-row" title="MEDIS Definition of Complete (operating / exploded / reassembly clips)">
          <span class="role-pill ${opClass}">Operating: ${escapeHtml(m.completeness.operating)}</span>
          <span class="role-pill ${exClass}">Exploded: ${escapeHtml(m.completeness.exploded)}</span>
          <span class="role-pill ${reClass}">Reassembly: ${escapeHtml(m.completeness.reassembly)}</span>
        </div>
        <div class="model-card-footer">
          <div style="display:flex; align-items:center; gap:6px; flex-wrap:wrap;">
            <span class="badge badge-neutral" title="Primary spec evidence tier">Evidence: ${escapeHtml(m.evidenceTier)}</span>
            ${
              m.archives && m.archives.length > 0
                ? `<a
                    class="badge badge-neutral"
                    href="${escapeHtml(m.archives[0].url)}"
                    target="_blank"
                    rel="noopener"
                    title="Download latest or archived model from Google Drive (${m.archives.length} archive link(s))"
                  >
                    Drive (${m.archives.length}) ${icons.externalLink(11)}
                  </a>`
                : ''
            }
          </div>
          <div style="display:flex; align-items:center; gap:6px; flex-wrap:wrap;">
            ${
              hasIpcForEngine(m.id)
                ? `<button class="btn btn-sm" data-open-ipc="${escapeHtml(m.id)}" title="Open Interactive 3D Illustrated Parts Catalog">
                    ${icons.layers(14)} 3D IPC
                  </button>`
                : ''
            }
            <button class="btn btn-primary btn-sm" data-open-model="${escapeHtml(m.id)}">
              ${icons.cube(15)} Open in 3D Viewer
            </button>
          </div>
        </div>
      </div>
    </article>
  `;
}
