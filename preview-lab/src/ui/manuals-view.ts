import type { ModelRegistry } from '../types/registry.ts';
import type { IpcFigureV1 } from '../types/ipc.ts';
import { getIpcFiguresForEngine } from '../ipc/ipc-catalog.ts';
import {
  figureCoverage,
  partNumberCount,
  searchParts,
  singleFigures,
  type FigureCoverage,
} from '../ipc/ipc-search.ts';
import { escapeHtml } from './html.ts';
import { icons } from './icons.ts';
import { pageHeaderActions, wirePageHeaderActions } from './app-shell.ts';
import { shortName } from './model-text.ts';

/** Kept while the app is open, so coming back from a figure shows the same results. */
let lastQuery = '';
const RESULT_LIMIT = 60;

const ATA_TITLES: Record<string, string> = {
  '24-20': 'Alternator',
  '72-20': 'Power section',
  '72-30': 'Cylinders',
  '72-50': 'Lubrication and induction',
  '72-60': 'Accessory drives',
  '73-10': 'Fuel and carburetor',
  '74-20': 'Ignition',
  '80-10': 'Starter',
};

const figureHash = (engineId: string, figure: IpcFigureV1) =>
  `#/ipc/${encodeURIComponent(engineId)}/${encodeURIComponent(figure.figureId)}`;

const COVERAGE: Record<FigureCoverage, { label: string; icon: (size: number) => string }> = {
  full: { label: 'All modeled', icon: icons.coverageFull },
  partial: { label: 'Partly modeled', icon: icons.coveragePartial },
  none: { label: 'Not modeled', icon: icons.coverageNone },
};

const coverageMark = (state: FigureCoverage) =>
  `<span class="coverage-mark is-${state}" role="img" aria-label="${COVERAGE[state].label}" title="${COVERAGE[state].label}">${COVERAGE[state].icon(20)}</span>`;

const row = (href: string, title: string, note: string, mark = '') => `
  <li>
    <a class="menu-row" href="${href}">
      ${mark}
      <span class="menu-row-text">${escapeHtml(title)}<small>${escapeHtml(note)}</small></span>
      ${icons.chevron(18)}
    </a>
  </li>`;

export function renderManualsView(container: HTMLElement, registry: ModelRegistry): void {
  const engines = registry.models
    .map((model) => ({ model, figures: getIpcFiguresForEngine(model.id) }))
    .filter((entry) => entry.figures.length > 0);

  container.innerHTML = `
    <main class="manuals">
      <h1 class="page-title">Manuals <span>Parts catalogue</span></h1>
      <label class="find-field">
        ${icons.search(20)}
        <input type="search" data-query="1" placeholder="Search part name or number" aria-label="Search part name or number" />
      </label>
      <div data-results="1"></div>
    </main>
  `;
  const input = container.querySelector<HTMLInputElement>('[data-query]')!;
  const results = container.querySelector<HTMLElement>('[data-results]')!;

  const showEngines = () => {
    results.innerHTML = `
      <h2>Engines</h2>
      <ul class="menu-list">
        ${engines
          .map(({ model, figures }) =>
            row(
              `#/manuals/${encodeURIComponent(model.id)}`,
              shortName(model),
              `${singleFigures(figures).length} figures · ${partNumberCount(figures).toLocaleString()} part numbers`
            )
          )
          .join('')}
      </ul>
      <p class="fine-print">More engines appear here when their catalogues are ready.</p>
    `;
  };

  const showMatches = (query: string) => {
    const matches = engines.flatMap(({ model, figures }) =>
      searchParts(figures, query).map((match) => ({ ...match, model }))
    );
    if (matches.length === 0) {
      results.innerHTML = `
        <div class="no-results">
          ${icons.search(24)}
          <h2>No parts match “${escapeHtml(query)}”</h2>
          <p>Check the number, or browse by engine.</p>
          <button class="button-primary" data-browse="1">Browse engines</button>
        </div>`;
      return;
    }
    const shown = matches.slice(0, RESULT_LIMIT);
    results.innerHTML = `
      <p class="fine-print">${matches.length === 1 ? '1 match' : `${matches.length.toLocaleString()} matches`}${
        matches.length > shown.length ? `, showing ${shown.length}. Type more to narrow them down.` : ''
      }</p>
      <ul class="menu-list">
        ${shown
          .map(({ model, figure, item }) =>
            row(
              `${figureHash(model.id, figure)}?item=${encodeURIComponent(item.itemNumber)}`,
              item.nomenclature,
              `${item.partNumber} · ${item.figureCallout} · ${shortName(model)}`
            )
          )
          .join('')}
      </ul>`;
  };

  const update = () => {
    lastQuery = input.value;
    const query = input.value.trim();
    if (query) showMatches(query);
    else showEngines();
  };

  input.value = lastQuery;
  input.addEventListener('input', update);
  results.addEventListener('click', (event) => {
    if ((event.target as HTMLElement).closest('[data-browse]')) {
      input.value = '';
      update();
      input.focus();
    }
  });
  update();
}

/** An engine's figures, grouped by catalogue section. */
export function renderFigureListView(
  container: HTMLElement,
  registry: ModelRegistry,
  engineId: string
): void {
  const figures = getIpcFiguresForEngine(engineId);
  const model = registry.models.find((m) => m.id === engineId);
  const sections = new Map<string, IpcFigureV1[]>();
  for (const figure of singleFigures(figures)) {
    const list = sections.get(figure.ataSection);
    if (list) list.push(figure);
    else sections.set(figure.ataSection, [figure]);
  }
  const combined = figures.filter((figure) => figure.viewType === 'combined');
  const parts = (figure: IpcFigureV1) => `${figure.items.length} ${figure.items.length === 1 ? 'part' : 'parts'}`;
  const section = (title: string, list: IpcFigureV1[]) => `
    <h2>${escapeHtml(title)}</h2>
    <ul class="menu-list">
      ${list
        .map((f) => {
          // Titles start "Figure 7 — "; the line under them already says which figure it is.
          const title = f.title.replace(/^Figure[^—]*—\s*/, '');
          const { state, modeled } = figureCoverage(f);
          const count = state === 'partial' ? `${modeled} of ${parts(f)} modeled` : parts(f);
          return row(
            figureHash(engineId, f),
            title,
            `${f.sourceLocator.figure} · ATA ${f.ataSection} · ${count}`,
            coverageMark(state)
          );
        })
        .join('')}
    </ul>`;
  const name = model ? shortName(model) : engineId;

  container.innerHTML = `
    <header class="page-header">
      <a class="icon-link" href="#/manuals" aria-label="Back to Manuals">${icons.arrowLeft(24)}</a>
      <span class="page-header-title">${escapeHtml(name)}</span>
      ${pageHeaderActions()}
    </header>
    <main class="manuals">
      <h1 class="wide-title">${escapeHtml(name)}</h1>
      <ul class="coverage-key" aria-label="What the figure icons mean">
        ${(Object.keys(COVERAGE) as FigureCoverage[])
          .map((state) => `<li><span class="coverage-mark is-${state}">${COVERAGE[state].icon(16)}</span>${COVERAGE[state].label}</li>`)
          .join('')}
      </ul>
      ${Array.from(sections, ([ata, list]) => section(ATA_TITLES[ata] ?? `ATA ${ata}`, list)).join('')}
      ${combined.length ? section('Combined views', combined) : ''}
      <p class="fine-print">Original MEDIS visuals, cross-referenced to Lycoming ${escapeHtml(figures[0].sourceLocator.publication)}. Not for airworthiness or maintenance.</p>
    </main>
  `;
  wirePageHeaderActions(container);
}
