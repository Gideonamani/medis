import { shareLink } from '../share-link.ts';
import { icons } from './icons.ts';
import { openSheet } from './sheet.ts';
import { openSettingsSheet } from './settings-sheet.ts';
import { showToast } from './toast.ts';
import type { SectionId } from './preferences.ts';

export type AppSection = SectionId | null;

export interface AppShellInfo {
  modelsInDevelopment: number;
  repository: string;
}

const SECTIONS = [
  { id: 'home', label: 'Home', hash: '#/home', icon: icons.home },
  { id: 'explore', label: 'Explore', hash: '#/library', icon: icons.cube },
  { id: 'manuals', label: 'Manuals', hash: '#/manuals', icon: icons.book },
  { id: 'arcade', label: 'Arcade', hash: '#/arcade', icon: icons.gamepad },
] as const;

export const sectionHash = (id: SectionId): string => SECTIONS.find((section) => section.id === id)!.hash;

function sectionLinks(active: AppSection, withIcons: boolean): string {
  return SECTIONS.map(
    (section) => `
      <a href="${section.hash}" ${section.id === active ? 'aria-current="page"' : ''}>
        ${withIcons ? section.icon(24) : ''}<span>${section.label}</span>
      </a>`
  ).join('');
}

/** Spreads the word: the page being looked at, through the phone's own share sheet or a copied link. */
async function sharePage(): Promise<void> {
  const url = shareLink(window.location.href);
  try {
    if (navigator.share) {
      await navigator.share({ title: document.title, url });
      return;
    }
    await navigator.clipboard.writeText(url);
    showToast('Link copied');
  } catch (error) {
    if ((error as Error).name !== 'AbortError') showToast('Could not copy the link');
  }
}

/**
 * Share and Settings for the header of a page that has its own header on a phone, so they are
 * reachable from every page. `withShare: false` leaves out Share where the page has its own.
 */
export function pageHeaderActions(withShare = true): string {
  return `${
    withShare ? `<button class="icon-link" data-page-act="share" aria-label="Share this page">${icons.share(22)}</button>` : ''
  }<button class="icon-link" data-page-act="settings" aria-label="Settings" aria-haspopup="dialog">${icons.settings(22)}</button>`;
}

export function wirePageHeaderActions(root: ParentNode): void {
  root.querySelector('[data-page-act="share"]')?.addEventListener('click', () => void sharePage());
  root.querySelector('[data-page-act="settings"]')?.addEventListener('click', () => openSettingsSheet());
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
      ${row(`${repo}/issues`, icons.alert(22), 'Known issues', 'Open reports on GitHub', true)}
      ${row(`${repo}/issues/new/choose`, icons.flag(22), 'Report an issue', 'Opens GitHub', true)}
      <button class="menu-row" data-open-settings="1">
        ${icons.sliders(22)}<span class="menu-row-text">Settings</span>${icons.chevron(18)}
      </button>
      ${row('#/about', icons.help(22), 'About')}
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
      <a class="wordmark" href="#/home"><strong>MEDIS</strong> <span>Preview Lab</span></a>
      <nav class="app-tabs" aria-label="Sections">${sectionLinks(active, false)}</nav>
      <div class="app-header-actions">
        <button class="menu-btn" data-act="share-page" aria-label="Share this page">${icons.share(22)}</button>
        <button class="menu-btn" data-act="settings" aria-label="Settings" aria-haspopup="dialog">${icons.settings(22)}</button>
        <button class="menu-btn" data-act="menu" aria-label="Menu" aria-haspopup="dialog">${icons.menu(24)}</button>
      </div>
    </div>
  `;
  header.querySelector('[data-act="share-page"]')!.addEventListener('click', () => void sharePage());
  header.querySelector('[data-act="settings"]')!.addEventListener('click', () => openSettingsSheet());
  header.querySelector('[data-act="menu"]')!.addEventListener('click', () => openMenu(info));
  return header;
}

export function createTabBar(active: AppSection): HTMLElement {
  const bar = document.createElement('nav');
  bar.className = 'tab-bar';
  bar.setAttribute('aria-label', 'Sections');
  bar.innerHTML = sectionLinks(active, true);
  return bar;
}
