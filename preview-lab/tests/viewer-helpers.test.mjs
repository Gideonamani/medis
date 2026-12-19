import test from 'node:test';
import assert from 'node:assert/strict';
import {
  findCatalogueItem,
  selectAllState,
  selectionLevelLabels,
  visibilityLabel,
} from '../src/ui/viewer-helpers.ts';
import { clipProgress, clipTime, groupMotions, motionListMarkup, motionsFor } from '../src/ui/motions.ts';

const same = (id) => id;
const row = (id, glbNodeIds, modeled = true) => ({ id, glbNodeIds, modeled });

test('motions list only the roles a model has, in order', () => {
  assert.deepEqual(motionsFor([]), []);
  const motions = motionsFor([
    { name: 'exploded', role: 'exploded', durationSec: 6 },
    { name: 'operating-cycle', role: 'operating', durationSec: 8 },
    { name: 'reassembly (reverse)', role: 'reassembly', durationSec: 6, reverseOf: 'exploded' },
  ]);
  assert.deepEqual(
    motions.map((m) => [m.role, m.clip, m.reversed]),
    [
      ['operating', 'operating-cycle', false],
      ['exploded', 'exploded', false],
      ['reassembly', 'exploded', true],
    ]
  );
});

test('the scrubber runs forwards for a clip played backwards', () => {
  assert.equal(clipProgress(2, 8, false), 0.25);
  assert.equal(clipProgress(8, 8, true), 0);
  assert.equal(clipTime(0, 8, true), 8);
  assert.equal(clipTime(0.25, 8, false), 2);
  assert.equal(clipProgress(1, 0, false), 0);
});

test('the hidden-parts line names the last thing hidden', () => {
  const state = { hidden: 3, translucent: 0, isolated: 0, lastAction: 'Hide Cowling' };
  assert.equal(visibilityLabel(state), 'Cowling hidden');
  assert.equal(visibilityLabel({ ...state, lastAction: 'Restore x' }), '3 parts hidden');
  assert.equal(visibilityLabel({ ...state, isolated: 1 }), 'Showing only 1 part');
  assert.equal(visibilityLabel({ ...state, hidden: 0 }), 'All parts shown');
});

test('a catalogue row must describe everything selected', () => {
  const figures = [
    {
      figureId: 'combined',
      viewType: 'combined',
      items: [row('all-heads', ['head1', 'head2'])],
    },
    {
      figureId: 'fig8',
      viewType: 'individual',
      items: [row('head', ['head1', 'head2']), row('seat', ['seat1']), row('unmodelled', ['head1'], false)],
    },
  ];
  // The single figure's row wins over the same row in a combined view.
  assert.equal(findCatalogueItem(figures, ['head1'], same).item.id, 'head');
  assert.equal(findCatalogueItem(figures, ['head1', 'head2'], same).figureId, 'fig8');
  assert.equal(findCatalogueItem(figures, ['seat1'], same).item.id, 'seat');
  // A head and a seat together are no single catalogue item.
  assert.equal(findCatalogueItem(figures, ['head1', 'seat1'], same), null);
  assert.equal(findCatalogueItem(figures, ['bolt'], same), null);
  assert.equal(findCatalogueItem(figures, [], same), null);
});

test('selectAllState computes checked, indeterminate, unchecked, and tab-aware labels', () => {
  const hidden = new Set();
  const isHidden = (id) => hidden.has(id);

  // Part tab: all visible -> checked
  const allParts = selectAllState({
    listedIds: ['a', 'b', 'c'],
    isHidden,
    filtered: false,
    matchedGroups: 3,
    level: 'part',
  });
  assert.equal(allParts.checked, true);
  assert.equal(allParts.indeterminate, false);
  assert.equal(allParts.label, 'All parts (3)');

  // Assembly and System tabs use group counts when nothing is hidden
  const allAssemblies = selectAllState({
    listedIds: ['a', 'b', 'c', 'd'],
    isHidden,
    filtered: false,
    matchedGroups: 2,
    level: 'subassembly',
  });
  assert.equal(allAssemblies.label, 'All assemblies (2)');

  const allSystems = selectAllState({
    listedIds: ['a', 'b', 'c', 'd'],
    isHidden,
    filtered: false,
    matchedGroups: 1,
    level: 'system',
  });
  assert.equal(allSystems.label, 'All systems (1)');

  // Some hidden -> indeterminate, with clear hidden-part counts per tab
  hidden.add('b');
  const mixedPart = selectAllState({
    listedIds: ['a', 'b', 'c'],
    isHidden,
    filtered: false,
    matchedGroups: 3,
    level: 'part',
  });
  assert.equal(mixedPart.checked, false);
  assert.equal(mixedPart.indeterminate, true);
  assert.equal(mixedPart.label, 'All parts (1 hidden)');

  const mixedSystem = selectAllState({
    listedIds: ['a', 'b', 'c'],
    isHidden,
    filtered: false,
    matchedGroups: 2,
    level: 'system',
  });
  assert.equal(mixedSystem.checked, false);
  assert.equal(mixedSystem.indeterminate, true);
  assert.equal(mixedSystem.label, 'All systems (1 part hidden)');

  // All hidden -> unchecked
  hidden.add('a');
  hidden.add('c');
  const noneVisPart = selectAllState({
    listedIds: ['a', 'b', 'c'],
    isHidden,
    filtered: false,
    matchedGroups: 3,
    level: 'part',
  });
  assert.equal(noneVisPart.checked, false);
  assert.equal(noneVisPart.indeterminate, false);
  assert.equal(noneVisPart.label, 'All parts (3 hidden)');

  const noneVisAssembly = selectAllState({
    listedIds: ['a', 'b', 'c'],
    isHidden,
    filtered: false,
    matchedGroups: 2,
    level: 'subassembly',
  });
  assert.equal(noneVisAssembly.label, 'All assemblies (3 parts hidden)');

  // Filtered subset -> scoped label
  const filtered = selectAllState({
    listedIds: ['a', 'b'],
    isHidden: (id) => id === 'a',
    filtered: true,
    matchedGroups: 2,
    level: 'part',
  });
  assert.equal(filtered.checked, false);
  assert.equal(filtered.indeterminate, true);
  assert.equal(filtered.label, 'All matching (2) · 1 hidden');
});

test('selectionLevelLabels names the Parts button, sheet heading and close button for each level', () => {
  assert.deepEqual(selectionLevelLabels('part'), {
    toolbarLabel: 'Parts',
    panelHeading: 'Part Selection',
    closeLabel: 'Close part selection',
  });
  assert.deepEqual(selectionLevelLabels('subassembly'), {
    toolbarLabel: 'Assemblies',
    panelHeading: 'Assembly Selection',
    closeLabel: 'Close assembly selection',
  });
  assert.deepEqual(selectionLevelLabels('system'), {
    toolbarLabel: 'Systems',
    panelHeading: 'System Selection',
    closeLabel: 'Close system selection',
  });
});

test('selectionLevelLabels keeps the toolbar label in step with the "All …" row of the same level', () => {
  for (const level of ['part', 'subassembly', 'system']) {
    const { toolbarLabel } = selectionLevelLabels(level);
    const { label } = selectAllState({
      listedIds: ['a'],
      isHidden: () => false,
      filtered: false,
      matchedGroups: 1,
      level,
    });
    assert.equal(label.startsWith(`All ${toolbarLabel.toLowerCase()} `), true, `${level}: ${label}`);
  }
});

test('canonical flows are discoverable without exposing unrelated diagnostic clips', () => {
  const list = motionsFor(['starting-system', 'electrical-charging', 'cooling-airflow', 'debug'].map(name =>
    ({ name, role: 'other', durationSec: 8 })));
  assert.deepEqual(list.map(m => m.clip), ['starting-system', 'electrical-charging', 'cooling-airflow']);
});

test('the motions list groups whole-engine motions, then flows by system tier', () => {
  const motions = motionsFor([
    { name: 'operating-cycle', role: 'operating', durationSec: 8 },
    ...['starting-system', 'electrical-charging', 'cooling-airflow', 'oil-flow'].map(name =>
      ({ name, role: 'other', durationSec: 8 })),
  ]);
  const read = (groups) => groups.map(g => [g.label, g.motions.map(m => m.label)]);
  assert.deepEqual(read(groupMotions(motions)), [
    ['Whole engine', ['Operating']],
    ['Air, fuel & thermal', ['Oil flow', 'Cooling airflow']],
    ['Electrical, control & safety', ['Starting', 'Charging']],
  ]);
  // The study's own system wins over the one the clip's name suggests; an unknown one is ignored.
  const moved = groupMotions(motions, new Map([['oil-flow', 'power_section'], ['cooling-airflow', 'nonsense']]));
  assert.deepEqual(read(moved)[1], ['Core & propulsion', ['Oil flow']]);
  assert.deepEqual(read(moved)[2], ['Air, fuel & thermal', ['Cooling airflow']]);
  assert.deepEqual(groupMotions([]), []);
});

test('the propeller clip lists under core and propulsion', () => {
  const motions = motionsFor(['propeller-drive', 'exhaust-flow'].map(name => ({ name, role: 'other', durationSec: 8 })));
  const read = (groups) => groups.map(g => [g.label, g.motions.map(m => m.label)]);
  assert.deepEqual(read(groupMotions(motions)), [
    ['Core & propulsion', ['Propeller thrust']],
    ['Air, fuel & thermal', ['Exhaust flow']],
  ]);
});

test('the motions list counts stages for system flows only, and escapes names', () => {
  const html = motionListMarkup(
    [{ label: 'A & B', motions: [
      { role: 'exploded', label: 'Exploded', clip: 'exploded', reversed: false },
      { role: 'cooling-airflow', label: 'Cooling <airflow>', clip: 'cooling-airflow', reversed: false },
    ] }],
    new Map([['exploded', 12], ['cooling-airflow', 5]]),
  );
  assert.match(html, /data-act="motion" data-id="exploded"/);
  assert.match(html, /5 stages/);
  assert.doesNotMatch(html, /12 stages/);
  assert.match(html, /Cooling &lt;airflow&gt;/);
  assert.match(html, /A &amp; B/);
});
