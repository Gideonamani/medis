import type { ModelRegistry } from '../types/registry.ts';
import { findIpcFigure, getIpcFiguresForEngine } from '../ipc/ipc-catalog.ts';
import { escapeHtml } from './html.ts';
import { icons } from './icons.ts';
import { shortName } from './model-text.ts';

export function renderManualsView(container: HTMLElement, registry: ModelRegistry): void {
  const engines = registry.models
    .map((model) => ({ model, figures: getIpcFiguresForEngine(model.id) }))
    .filter((entry) => entry.figures.length > 0);

  container.innerHTML = `
    <main class="manuals">
      <h1 class="page-title">Manuals <span>Parts catalogue</span></h1>
      <h2>Engines</h2>
      <ul class="menu-list">
        ${engines
          .map(({ model, figures }) => {
            const first = findIpcFigure(model.id)!;
            // Combined views repeat the single figures, so count those only.
            const single = figures.filter((figure) => figure.viewType !== 'combined');
            const numbers = new Set(single.flatMap((figure) => figure.items.map((item) => item.partNumber)));
            return `
            <li>
              <a class="menu-row" href="#/ipc/${encodeURIComponent(model.id)}/${encodeURIComponent(first.figureId)}">
                <span class="menu-row-text">${escapeHtml(shortName(model))}<small>${single.length} figures · ${numbers.size.toLocaleString()} part numbers</small></span>
                ${icons.chevron(18)}
              </a>
            </li>`;
          })
          .join('')}
      </ul>
      <p class="fine-print">More engines appear here when their catalogues are ready.</p>
    </main>
  `;
}
