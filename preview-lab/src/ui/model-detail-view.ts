import type { ModelRegistry, PreviewModelEntry } from '../types/registry.ts';
import { activityOfModel } from '../arcade/teardown-order.ts';
import applicationsData from '../../registry/applications.json';
import { hasIpcForEngine } from '../ipc/ipc-catalog.ts';
import { shareLink } from '../share-link.ts';
import { applicationGroups, type Applications, type PageGroup } from './applications.ts';
import { escapeHtml, formatMb } from './html.ts';
import { icons } from './icons.ts';
import { pageHeaderActions, wirePageHeaderActions } from './app-shell.ts';
import { shortName, statusLine } from './model-text.ts';
import { showToast } from './toast.ts';
import { thumbnailImg } from './thumbnail.ts';

const MOTIONS = [
  { role: 'operating', title: 'Operating', note: 'The mechanism runs', icon: icons.play },
  { role: 'exploded', title: 'Exploded', note: 'Comes apart into its parts', icon: icons.layers },
  { role: 'reassembly', title: 'Reassembly', note: 'Goes back together', icon: icons.reset },
] as const;

function record(label: string, value: string): string {
  return `<div class="record-row"><dt>${label}</dt><dd>${value}</dd></div>`;
}

function applicationSection(group: PageGroup): string {
  const links = group.items.filter((item) => item.model);
  const rest = group.items.filter((item) => !item.model);
  return `
      <section class="detail-section">
        <h2>${escapeHtml(group.title)}</h2>
        ${group.intro ? `<p>${escapeHtml(group.intro)}</p>` : ''}
        ${links
          .map(
            (item) =>
              `<a class="menu-row" href="#/model/${encodeURIComponent(item.model!)}"><span class="menu-row-text">${escapeHtml(item.title)}<small>${escapeHtml(item.note)}</small></span>${icons.chevron(18)}</a>`
          )
          .join('')}
        ${rest.length ? `<dl class="record">${rest.map((item) => record(escapeHtml(item.title), escapeHtml(item.note))).join('')}</dl>` : ''}
      </section>`;
}

async function share(model: PreviewModelEntry): Promise<void> {
  const url = shareLink(window.location.href);
  try {
    if (navigator.share) {
      await navigator.share({ title: model.name, url });
      return;
    }
    await navigator.clipboard.writeText(url);
    showToast('Link copied');
  } catch (error) {
    if ((error as Error).name !== 'AbortError') showToast('Could not copy the link');
  }
}

export function renderModelDetailView(
  container: HTMLElement,
  registry: ModelRegistry,
  model: PreviewModelEntry
): void {
  const present = MOTIONS.filter((m) => {
    const state = model.completeness[m.role];
    return state === 'present' || state === 'reverse';
  });
  const repo = `https://github.com/${registry.repository}`;
  const id = encodeURIComponent(model.id);
  const activity = activityOfModel(model.id);
  const uses = applicationGroups(applicationsData as Applications, model.id, new Set(registry.models.map((m) => m.id)));
  const downloads = (model.archives ?? [])
    .map(
      (a) => `
      <a class="menu-row" href="${escapeHtml(a.url)}" target="_blank" rel="noopener">
        ${icons.download(22)}
        <span class="menu-row-text">${escapeHtml(a.label)}<small>${escapeHtml(a.revision)} · ${escapeHtml(a.format)}${a.bytes ? ` · ${formatMb(a.bytes)}` : ''}</small></span>
        ${icons.externalLink(18)}
      </a>`
    )
    .join('');

  container.innerHTML = `
    <header class="page-header">
      <a class="icon-link" href="#/library" aria-label="Back to Explore">${icons.arrowLeft(24)}</a>
      <span class="page-header-title">${escapeHtml(shortName(model))}</span>
      <button class="icon-link" data-share="1" aria-label="Share this model">${icons.share(22)}</button>
      ${pageHeaderActions(false)}
    </header>
    <main class="detail">
      <div class="thumb-tile detail-picture">
        ${thumbnailImg(model, `${model.name} preview`, true)}
      </div>
      <div class="detail-intro">
        <h1>${escapeHtml(shortName(model))}</h1>
        <p>${escapeHtml(model.designation)}</p>
        ${statusLine(model.status)}
      </div>
      <dl class="stat-strip">
        <div><dt>parts</dt><dd>${model.metrics.partsCount.toLocaleString()}</dd></div>
        <div><dt>download</dt><dd>${formatMb(model.asset.transferBytes)}</dd></div>
        <div><dt>${present.length === 1 ? 'motion' : 'motions'}</dt><dd>${present.length}</dd></div>
      </dl>
      ${
        present.length
          ? `<ul class="motion-list">${present
              .map(
                (m) => `<li>${m.icon(22)}<span class="menu-row-text">${m.title}<small>${m.note}</small></span></li>`
              )
              .join('')}</ul>`
          : '<p class="fine-print">This model has no motion yet.</p>'
      }
      ${uses.groups.map(applicationSection).join('')}
      ${uses.sources.length ? `<p class="fine-print">Source: ${escapeHtml(uses.sources.join('; '))}</p>` : ''}
      <p class="fine-print">${escapeHtml(model.disclaimer)}</p>

      <section class="detail-section">
        <h2>About this model</h2>
        <p>${escapeHtml(model.summary)}</p>
        <dl class="record">
          ${record('Evidence', escapeHtml(model.evidenceTier))}
          ${record('Revision', escapeHtml(model.revision))}
          ${record('Updated', escapeHtml(model.lastUpdated))}
          ${record('Triangles', `${Math.round(model.metrics.triangleCount / 1000).toLocaleString()}k`)}
          ${record('Scope', escapeHtml(model.engineeringScope))}
          ${record('Source', `<a href="${repo}/tree/main/${escapeHtml(model.sourcePath)}" target="_blank" rel="noopener">${escapeHtml(model.sourcePath)}</a>`)}
        </dl>
        ${
          hasIpcForEngine(model.id)
            ? `<a class="menu-row" href="#/ipc/${id}">${icons.book(22)}<span class="menu-row-text">Parts catalogue<small>Illustrated figures and part numbers</small></span>${icons.chevron(18)}</a>`
            : ''
        }
        ${downloads}
      </section>
    </main>
    <div class="action-bar">
      <div>
        ${activity ? `<a class="button-outline" href="#/arcade/teardown/${encodeURIComponent(activity.id)}?from=model">${escapeHtml(activity.action ?? 'Take it apart')}</a>` : ''}
        <a class="button-primary" href="#/viewer/${id}">Open in 3D</a>
      </div>
    </div>
  `;
  container.querySelector('[data-share]')!.addEventListener('click', () => void share(model));
  wirePageHeaderActions(container);
}
