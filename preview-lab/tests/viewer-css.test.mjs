import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const css = readFileSync(new URL('../src/ui/viewer.css', import.meta.url), 'utf8');

/** The rules the viewer's markup depends on. A stylesheet edit that drops one is caught here. */
const NEEDED = [
  '.v-root', '.v-stage', '.v-float', '.v-notice', '.v-bottom', '.v-dock', '.v-tools', '.v-panel', '.v-panel-scroll',
  '.v-row', '.v-row-main', '.v-segmented', '.v-switch', '.v-select-all', '.v-search',
  '.v-player', '.v-player-row', '.v-player-title', '.v-player-track', '.v-player-line', '.v-player-head',
  '.v-player-stack', '.v-stepper', '.v-ticks', '.v-handle', '.v-arrow', '.v-legend',
  '.v-motion-row', '.v-motion-opens', '.v-part-bar', '.v-part-back', '.v-part-actions', '.v-part-sub',
  '.v-features', '.v-chip', '.v-leaders', '.v-leader-line', '.v-features-head', '.v-feature-kind', '.v-features-button',
  '.v-axes', '.v-axes-disc', '.v-marker-choice', '.v-side-card', '.v-side-right', '.menu-group', '.v-teardown', '.v-teardown-track', '.v-teardown-status', '.v-parts-picker', '.v-visible-only', '.v-system-row', '.v-parts-head', '.v-order-row', '.v-order-grip', '.v-order-check', '.v-grab', '.v-group-head', '.v-group-main', '.v-sub-line', '.v-features-actions',
];

test('the viewer stylesheet still has the rules its markup uses', () => {
  const missing = NEEDED.filter((selector) => {
    const escaped = selector.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    return !new RegExp(`(^|[\\s,>])${escaped}(?![\\w-])`, 'm').test(css);
  });
  assert.deepEqual(missing, []);
});

test('the stylesheet is not suspiciously short', () => {
  assert.ok(css.split('\n').length > 1500);
});
