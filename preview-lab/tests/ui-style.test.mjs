import test from 'node:test';
import assert from 'node:assert/strict';
import { compareWithBaseline, readBaseline, scanCss, scanUi } from '../scripts/ui-style.mjs';

const kinds = (css) => scanCss(css, 't.css').map((f) => f.kind);

test('the stylesheets add no colour literal or native button beyond the baseline', () => {
  const { fresh, fixed } = compareWithBaseline(scanUi(), readBaseline());
  assert.deepEqual(
    fresh.map((f) => `${f.file}:${f.line}  ${f.selector}\n    ${f.detail}`),
    [],
    'New breaches of the design system. Use a token from src/ui/theme.css (see docs/preview-lab/DESIGN_SYSTEM.md) ' +
      'and a class for every button. Never add to tests/ui-style-baseline.json. A deliberate literal with a reason takes ' +
      '/* ui-style-allow: reason */ on its line or the line above.',
  );
  assert.deepEqual(
    fixed,
    [],
    'These baseline entries no longer occur. Delete them from tests/ui-style-baseline.json so they cannot return.',
  );
});

test('literal colours are found in every written form, and tokens are not', () => {
  assert.deepEqual(kinds('.a { color: #fff; }'), ['colour']);
  assert.deepEqual(kinds('.a { color: #FFCE46; }'), ['colour']);
  assert.deepEqual(kinds('.a { background: #ffce4680; }'), ['colour']);
  assert.deepEqual(kinds('.a { background: rgb(0 0 0 / 75%); }'), ['colour']);
  assert.deepEqual(kinds('.a { background: rgba(0, 0, 0, .5); }'), ['colour']);
  assert.deepEqual(kinds('.a { background: hsl(40 90% 60%); }'), ['colour']);
  assert.deepEqual(kinds('.a { background: white; }'), ['colour']);
  assert.deepEqual(kinds('.a { border: 1px solid Black; }'), ['colour']);
  assert.deepEqual(kinds('.a { color: var(--text-primary, #e2eef2); }'), ['colour']);
  assert.deepEqual(kinds('.a { --halo: #fff; }'), ['colour']);
  assert.deepEqual(kinds('.a { box-shadow: 0 1px 2px rgba(0,0,0,.3); }'), ['colour']);
  assert.deepEqual(kinds('.a { color: var(--text-primary); background: var(--surface-elevated); }'), []);
  assert.deepEqual(kinds('.a { background: color-mix(in srgb, var(--accent-fill) 24%, transparent); }'), []);
  assert.deepEqual(kinds('.a { color: currentColor; border-color: transparent; }'), []);
});

test('words and values that only look like colours are left alone', () => {
  assert.deepEqual(kinds('.a { white-space: nowrap; }'), []);
  assert.deepEqual(kinds('.a { background: url("x.svg#fff"); }'), []);
  assert.deepEqual(kinds(".a { content: '#fff'; font-family: 'Black Ops One'; }"), []);
  assert.deepEqual(kinds('.a { color: var(--white-ish); }'), []);
  assert.deepEqual(kinds('#abc, .x:not(#def) { margin: 0; }'), []);
  assert.deepEqual(kinds('/* color: #fff; */ .a { margin: 0; }'), []);
  assert.deepEqual(kinds('.a { grid-area: tan; }'), []);
});

test('rules inside media queries and keyframes are read, with their own selector', () => {
  const css = '@media (max-width: 600px) { .a { color: #fff; } }\n@keyframes k { from { color: red; } }';
  const found = scanCss(css, 't.css');
  assert.deepEqual(found.map((f) => f.selector), ['.a', 'from']);
  assert.deepEqual(found.map((f) => f.line), [1, 2]);
});

test('a deliberate literal passes only with a reason', () => {
  assert.deepEqual(kinds('.qr {\n  /* ui-style-allow: a QR code needs a white ground */\n  background: white;\n}'), []);
  assert.deepEqual(kinds('.qr { background: white; /* ui-style-allow: QR ground */ }'), []);
  assert.deepEqual(kinds('.qr {\n  /* ui-style-allow */\n  background: white;\n}'), ['colour']);
});

test('a restyled button without a background is caught', () => {
  assert.deepEqual(kinds('.dock button { min-height: 44px; padding-inline: 10px; border-radius: 16px; }'), ['native-button']);
  assert.deepEqual(kinds('.dock button { border-radius: 16px; background: var(--surface-subtle); }'), []);
  assert.deepEqual(kinds('.dock button { border-radius: 16px; all: unset; }'), []);
  // Layout alone does not restyle it, and classed buttons are styled by their class.
  assert.deepEqual(kinds('.tray button { min-height: 44px; }'), []);
  assert.deepEqual(kinds('.btn { background: var(--bg-surface); }'), []);
  // A narrower rule counts with the plain rule it adjusts.
  assert.deepEqual(
    kinds('.tools button { color: var(--text-primary); background: var(--surface-subtle); }\n.side .tools button { padding: 0 4px; }'),
    [],
  );
});

test('the baseline reports new and fixed findings', () => {
  const findings = scanCss('.a { color: #fff; }\n.b { color: #000; }', 't.css');
  const baseline = ['t.css | .a | color: #fff', 't.css | .gone | color: #123'];
  const { fresh, fixed } = compareWithBaseline(findings, baseline);
  assert.deepEqual(fresh.map((f) => f.selector), ['.b']);
  assert.deepEqual(fixed, ['t.css | .gone | color: #123']);
});
