import type { ModelCategory, ModelRegistry, PreviewModelEntry } from '../types/registry.ts';
import { escapeHtml, formatMb } from './html.ts';
import { icons } from './icons.ts';
import { STALE_NOTICE_HTML, thumbnailImg, watchForStalePictures } from './thumbnail.ts';
import { kindLine, shortDetail, shortName, statusLine } from './model-text.ts';

const FILTERS: Array<{ label: string; categories: ModelCategory[] | null }> = [
  { label: 'All', categories: null },
  { label: 'Powerplants', categories: ['Powerplant Installation'] },
  { label: 'Engines', categories: ['Piston Engine'] },
  { label: 'Accessories', categories: ['Accessory Component', 'Subassembly'] },
];

const detailHash = (model: PreviewModelEntry) => `#/model/${encodeURIComponent(model.id)}`;

const thumbnail = thumbnailImg;

function modelRow(model: PreviewModelEntry): string {
  return `
    <li>
      <a class="model-item" href="${detailHash(model)}">
        <span class="thumb-tile">${thumbnail(model, '')}</span>
        <span class="model-item-text">
          <span class="model-item-name">${escapeHtml(shortName(model))}</span>
          <span class="model-item-kind">${escapeHtml(kindLine(model))}</span>
          ${statusLine(model.status)}
        </span>
      </a>
    </li>`;
}

export function renderLibraryView(
  container: HTMLElement,
  registry: ModelRegistry,
  modelsInDevelopment: number
): void {
  const featured = registry.models.find((m) => m.featured) ?? registry.models[0];
  // Engines of one family share their part library file or its base: count each file once.
  const files = new Map<string, number>();
  for (const m of registry.models) {
    files.set(m.asset.file, m.asset.transferBytes);
    const base = m.familyVariant?.base;
    if (base) files.set(base.file, base.transferBytes);
  }
  const totalBytes = [...files.values()].reduce((sum, bytes) => sum + bytes, 0);
  let filter = FILTERS[0];
  let query = '';

  container.innerHTML = `
    <main class="explore">
      <section class="explore-hero">
        <div class="explore-intro">
          <h1>Tinker in 3D</h1>
          <p>Interactive aircraft systems, components and maintenance learning models.</p>
        </div>
        <div class="thumb-tile explore-picture">${thumbnail(featured, `${featured.name} preview`, true)}</div>
        <div class="explore-featured">
          <div>
            <div class="model-item-name">${escapeHtml(shortName(featured))}</div>
            <div class="model-item-kind">${escapeHtml(featured.designation.split('·').pop()!.trim())}</div>
          </div>
          <a class="button-primary" href="${detailHash(featured)}">Explore model</a>
        </div>
      </section>

      <dl class="stat-strip">
        <div><dt>models</dt><dd>${registry.models.length}</dd></div>
        <div><dt>in development</dt><dd>${modelsInDevelopment}</dd></div>
        <div><dt>total size</dt><dd>${formatMb(totalBytes)}</dd></div>
      </dl>

      <section class="library" aria-labelledby="library-title">
        <div class="section-head">
          <h2 id="library-title">Model library</h2>
          <button class="text-button view-all">View all</button>
        </div>
        <div class="library-tools">
          <div class="chip-row" role="group" aria-label="Filter by kind">
            ${FILTERS.map(
              (f, i) => `<button class="chip" data-filter="${i}" aria-pressed="${f === filter}">${f.label}</button>`
            ).join('')}
          </div>
          <label class="search-field">
            ${icons.search(18)}
            <input type="search" placeholder="Search models and parts" aria-label="Search models and parts" />
          </label>
        </div>
        ${STALE_NOTICE_HTML}
        <ul class="model-list"></ul>
      </section>
    </main>
  `;

  const list = container.querySelector<HTMLUListElement>('.model-list')!;
  watchForStalePictures(container.querySelector<HTMLElement>('.stale-note')!);
  const renderList = () => {
    const needle = query.trim().toLowerCase();
    const shown = registry.models.filter((m) => {
      if (filter.categories && !filter.categories.includes(m.category)) return false;
      if (!needle) return true;
      const text = `${m.name} ${m.designation} ${shortDetail(m)} ${m.id} ${m.summary} ${m.revision} ${m.status}`;
      return text.toLowerCase().includes(needle);
    });
    list.innerHTML = shown.length
      ? shown.map(modelRow).join('')
      : '<li class="empty-note">No models match.</li>';
  };

  container.querySelectorAll<HTMLButtonElement>('[data-filter]').forEach((button) => {
    button.addEventListener('click', () => {
      filter = FILTERS[Number(button.dataset.filter)];
      container
        .querySelectorAll<HTMLButtonElement>('[data-filter]')
        .forEach((b) => b.setAttribute('aria-pressed', String(b === button)));
      renderList();
    });
  });
  container.querySelector<HTMLInputElement>('.search-field input')!.addEventListener('input', (event) => {
    query = (event.target as HTMLInputElement).value;
    renderList();
  });
  container.querySelector('.view-all')!.addEventListener('click', () => {
    container.querySelector<HTMLButtonElement>('[data-filter="0"]')!.click();
    container.querySelector('.library')!.scrollIntoView({ behavior: 'smooth', block: 'start' });
  });

  renderList();
}
