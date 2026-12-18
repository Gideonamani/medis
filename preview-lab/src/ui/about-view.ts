import type { ModelRegistry } from '../types/registry.ts';
import { escapeHtml } from './html.ts';
import { icons } from './icons.ts';
import { pageHeaderActions, wirePageHeaderActions } from './app-shell.ts';

export function renderAboutView(container: HTMLElement, registry: ModelRegistry): void {
  const repo = `https://github.com/${registry.repository}`;
  const build = typeof __MEDIS_BUILD__ === 'string' ? __MEDIS_BUILD__ : 'local';
  const link = (href: string, title: string, note: string) => `
    <li>
      <a class="menu-row" href="${escapeHtml(href)}" target="_blank" rel="noopener">
        <span class="menu-row-text">${escapeHtml(title)}<small>${escapeHtml(note)}</small></span>
        ${icons.externalLink(18)}
      </a>
    </li>`;

  container.innerHTML = `
    <header class="page-header">
      <a class="icon-link" href="#/library" aria-label="Back to Explore">${icons.arrowLeft(24)}</a>
      <span class="page-header-title">About</span>
      ${pageHeaderActions()}
    </header>
    <main class="about">
      <h1>MEDIS Preview Lab</h1>
      <p>3D models of aircraft engines and their systems, built to learn from. Work in progress is shown here for review.</p>
      <dl class="record">
        <div class="record-row"><dt>Version</dt><dd>Preview ${escapeHtml(build)}</dd></div>
      </dl>
      <ul class="menu-list">
        ${link(registry.productionPlatform.url, registry.productionPlatform.name, 'The released teaching site')}
        ${link(repo, 'Source code', 'GitHub')}
        ${link(`${repo}#licence`, 'Licences', 'Code and content terms')}
      </ul>
      <p class="fine-print">Educational reference. Not for airworthiness or maintenance.</p>
    </main>
  `;
  wirePageHeaderActions(container);
}
