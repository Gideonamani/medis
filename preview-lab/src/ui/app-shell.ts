import { icons } from './icons.ts';
import { openSheet } from './sheet.ts';
import { openSettingsSheet } from './settings-sheet.ts';

export type AppSection = 'explore' | 'manuals' | null;

export interface AppShellInfo {
  modelsInDevelopment: number;
  repository: string;
  productionPlatform: { name: string; url: string };
}

const SECTIONS = [
  { id: 'explore', label: 'Explore', hash: '#/library', icon: icons.cube },
  { id: 'manuals', label: 'Manuals', hash: '#/manuals', icon: icons.book },
] as const;

function sectionLinks(active: AppSection, withIcons: boolean): string {
  return SECTIONS.map(
    (section) => `
      <a href="${section.hash}" ${section.id === active ? 'aria-current="page"' : ''}>
        ${withIcons ? section.icon(24) : ''}<span>${section.label}</span>
      </a>`
  ).join('');
}

function openMenu(info: AppShellInfo): void {
  const { body, close } = openSheet('Menu');
  const repo = `https://github.com/${info.repository}`;
  const row = (href: string, icon: string, title: string, note = '', external = false) => `
    <a class="menu-row" href="${href}" ${external ? 'target="_blank" rel="noopener"' : ''}>
      ${icon}
      <span class="menu-row-text">${title}${note ? `<small>${note}</small>` : ''}</span>
      ${external ? icons.externalLink(18) : icons.chevron(18)}
    </a>`;
  body.innerHTML = `
    <nav class="menu-list" aria-label="More">
      ${row('#/pipeline', icons.timeline(22), 'Pipeline', `${info.modelsInDevelopment} models in development`)}
      ${row(`${repo}/issues/new/choose`, icons.flag(22), 'Report an issue', 'Opens GitHub', true)}
      <button class="menu-row" data-open-settings="1">
        ${icons.sliders(22)}<span class="menu-row-text">Settings</span>${icons.chevron(18)}
      </button>
      ${row(info.productionPlatform.url, icons.cube(22), info.productionPlatform.name, 'The released teaching site', true)}
      ${row(repo, icons.layers(22), 'Source code', 'GitHub', true)}
    </nav>
    <p class="fine-print">MEDIS Preview Lab shows work in progress for review. Educational reference, not for airworthiness or maintenance.</p>
  `;
  body.querySelector('[data-open-settings]')!.addEventListener('click', () => {
    close();
    openSettingsSheet();
  });
}

export function createAppHeader(active: AppSection, info: AppShellInfo): HTMLElement {
  const header = document.createElement('header');
  header.className = 'app-header';
  header.innerHTML = `
    <div class="app-header-inner">
      <a class="wordmark" href="#/library"><strong>MEDIS</strong> <span>Preview Lab</span></a>
      <nav class="app-tabs" aria-label="Sections">${sectionLinks(active, false)}</nav>
      <button class="menu-btn" aria-label="Menu" aria-haspopup="dialog">${icons.menu(24)}</button>
    </div>
  `;
  header.querySelector('.menu-btn')!.addEventListener('click', () => openMenu(info));
  return header;
}

export function createTabBar(active: AppSection): HTMLElement {
  const bar = document.createElement('nav');
  bar.className = 'tab-bar';
  bar.setAttribute('aria-label', 'Sections');
  bar.innerHTML = sectionLinks(active, true);
  return bar;
}
