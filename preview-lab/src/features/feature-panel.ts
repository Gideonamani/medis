/** A part's features view: its heading and the list of its features, as HTML. */
import { escapeHtml } from '../ui/html.ts';
import { icons } from '../ui/icons.ts';
import type { FeatureKind, PartFeature } from '../types/features.ts';

const KIND_LABELS: Record<FeatureKind, string> = {
  'bearing-surface': 'Bearing surface',
  structure: 'Structure',
  'oil-passage': 'Oil passage',
  mounting: 'Mounting',
  sealing: 'Sealing',
};

export const featureLabel = (feature: PartFeature) =>
  feature.count && feature.count > 1 ? `${feature.name} ×${feature.count}` : feature.name;

/**
 * Whether a pressed target gets a Features button: it is one part, and a sheet is recorded for it.
 * The catalogue answers `null` for a part with no sheet, so test for a sheet, not for `undefined`.
 */
export function targetHasFeatures(
  partIds: readonly string[],
  sheetFor: (partId: string) => unknown
): boolean {
  return partIds.length === 1 && Boolean(sheetFor(partIds[0]));
}

/** The three ways to set the labels: every feature, the ones a sheet starts with, or none. */
export type FeaturesView = 'all' | 'default' | 'none';

export function featureIdsFor(features: readonly PartFeature[], view: FeaturesView): Set<string> {
  if (view === 'all') return new Set(features.map((feature) => feature.id));
  if (view === 'none') return new Set();
  return new Set(features.filter((feature) => feature.defaultVisible).map((feature) => feature.id));
}

/** Whether the labels now showing are exactly what a choice would put on. */
export function featuresViewMatches(
  features: readonly PartFeature[],
  shown: ReadonlySet<string>,
  view: FeaturesView
): boolean {
  const ids = featureIdsFor(features, view);
  return ids.size === shown.size && [...ids].every((id) => shown.has(id));
}

export function featuresPanelMarkup(): string {
  return `
    <div class="v-panel v-panel-features">
      <div class="v-features-head">
        <button class="v-features-back" data-act="features-back" aria-label="Back to the part">
          <span class="v-arrow is-left">${icons.chevron(18)}</span><span class="v-features-back-text">Back to part</span>
        </button>
        <div class="v-features-title"><h2 data-features-title></h2><p data-features-count></p></div>
        <button class="icon-link" data-act="features-close" aria-label="Close">${icons.close(20)}</button>
      </div>
      <div class="v-features-actions" role="group" aria-label="Labels on the model">
        <button class="v-tool" data-act="features-none">Hide all</button>
        <button class="v-tool" data-act="features-default" data-features-default>Default</button>
        <button class="v-tool" data-act="features-all">Show all</button>
      </div>
      <div class="v-panel-scroll"><ul class="v-list"></ul></div>
    </div>`;
}

function featureRow(feature: PartFeature, on: boolean, active: boolean): string {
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
            <span><i class="v-swatch" style="background:${escapeHtml(feature.colour)}"></i>${escapeHtml(featureLabel(feature))}</span>
          </button>
          <button class="icon-link" data-act="feature-vis" data-id="${escapeHtml(feature.id)}" aria-label="${on ? 'Hide' : 'Show'} the ${escapeHtml(feature.name)} label">
            ${on ? icons.eye(20) : icons.eyeOff(20)}
          </button>
          ${detail}
        </li>`;
}

/** The features under their kinds, in the order the kinds first appear on the sheet. */
export function featureListRows(
  features: readonly PartFeature[],
  shown: ReadonlySet<string>,
  activeId: string | null
): string[] {
  const kinds = [...new Set(features.map((feature) => feature.kind))];
  return kinds.flatMap((kind) => [
    `<li class="v-feature-kind">${KIND_LABELS[kind]}</li>`,
    ...features
      .filter((feature) => feature.kind === kind)
      .map((feature) => featureRow(feature, shown.has(feature.id), feature.id === activeId)),
  ]);
}
