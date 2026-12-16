/** The rows of the Feature Selection list, as HTML. */
import { escapeHtml } from '../ui/html.ts';
import { icons } from '../ui/icons.ts';
import type { FeatureKind, FeatureSheet, PartFeature } from '../types/features.ts';

const KIND_LABELS: Record<FeatureKind, string> = {
  'bearing-surface': 'Bearing surface',
  structure: 'Structure',
  'oil-passage': 'Oil passage',
  mounting: 'Mounting',
  sealing: 'Sealing',
};

export const featureLabel = (feature: PartFeature) =>
  feature.count && feature.count > 1 ? `${feature.name} ×${feature.count}` : feature.name;

export function matchFeatures(sheet: FeatureSheet, query: string): PartFeature[] {
  const q = query.trim().toLowerCase();
  if (!q) return sheet.features;
  return sheet.features.filter((f) =>
    [f.name, KIND_LABELS[f.kind], f.description].some((text) => text.toLowerCase().includes(q))
  );
}

export function featureRows(
  features: PartFeature[],
  shown: ReadonlySet<string>,
  activeId: string | null
): string[] {
  return features.map((feature) => {
    const on = shown.has(feature.id);
    const active = feature.id === activeId;
    const note = [KIND_LABELS[feature.kind], on ? '' : 'label off'].filter(Boolean).join(' · ');
    const detail = active
      ? `<div class="v-feature-text">
            <p>${escapeHtml(feature.description)}</p>
            <p>${escapeHtml(feature.howItWorks)}</p>
            <p class="v-feature-source">${
              feature.source
                ? `Source: ${escapeHtml(feature.source)}`
                : 'General engineering knowledge, not yet checked against a publication.'
            }</p>
          </div>`
      : '';
    return `
        <li class="v-row v-feature ${on ? '' : 'is-hidden'} ${active ? 'is-selected' : ''}">
          <button class="v-row-main" data-act="feature-pick" data-id="${escapeHtml(feature.id)}" aria-expanded="${active}">
            <span><i class="v-swatch" style="background:${escapeHtml(feature.colour)}"></i>${escapeHtml(featureLabel(feature))}</span><small>${escapeHtml(note)}</small>
          </button>
          <button class="icon-link" data-act="feature-vis" data-id="${escapeHtml(feature.id)}" aria-label="${on ? 'Hide' : 'Show'} the ${escapeHtml(feature.name)} label">
            ${on ? icons.eye(20) : icons.eyeOff(20)}
          </button>
          ${detail}
        </li>`;
  });
}

/** Whose features are listed, with a way to put that part on its own where it is not yet. */
export function featureSubjectRow(partId: string, label: string, alone: boolean): string {
  const isolate = alone
    ? ''
    : `<button class="text-button" data-act="feature-part" data-id="${escapeHtml(partId)}">Show on its own</button>`;
  return `<li class="v-subject"><span>${escapeHtml(label)}</span>${isolate}</li>`;
}

/** The parts that can be studied, when the one in hand has no features or none is in hand. */
export function featurePartRows(
  parts: Array<{ partId: string; label: string; count: number }>,
  lead: string
): string[] {
  return [
    `<li class="empty-note">${escapeHtml(lead)}</li>`,
    ...parts.map(
      (part) => `
        <li class="v-row">
          <button class="v-row-main" data-act="feature-part" data-id="${escapeHtml(part.partId)}">
            <span>${escapeHtml(part.label)}</span><small>${part.count} features</small>
          </button>
        </li>`
    ),
  ];
}
