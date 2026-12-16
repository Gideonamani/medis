import test from 'node:test';
import assert from 'node:assert/strict';
import {
  buildEngineeringHierarchy,
  canonicalPartBoundaryId,
  isPlaceholderName,
  parseEngineeringIdentifier,
} from '../src/selection/hierarchy-resolver.ts';

test('recognizes XCAF placeholder names and cutaway section-face suffixes', () => {
  assert.equal(isPlaceholderName('=>[0:1:1:3]'), true);
  assert.equal(isPlaceholderName('pc303_01_magneto_housing_1'), false);
  assert.equal(
    canonicalPartBoundaryId('pc303_01_magneto_housing_1_section_2'),
    'pc303_01_magneto_housing_1'
  );
});

test('parses C172P double-underscore identifiers with contract group mapping', () => {
  const groups = new Map([
    ['crankshaft_propeller', { id: 'crankshaft_propeller', label: 'Crankshaft & Propeller' }],
  ]);
  const parsed = parseEngineeringIdentifier(
    'Crankshaft__prop_bushing_A_LW-18817-S',
    {
      id: 'Crankshaft__prop_bushing_A_LW-18817-S',
      label: 'Crankshaft · prop bushing A LW-18817-S',
      group: 'crankshaft_propeller',
    },
    groups
  );
  assert.equal(parsed.partId, 'Crankshaft__prop_bushing_A_LW-18817-S');
  assert.equal(parsed.systemId, 'crankshaft_propeller');
  assert.equal(parsed.subassemblyLabel, 'Crankshaft');
  assert.equal(parsed.partNumber, 'LW-18817-S');
});

test('parses IO-320 middot identifiers and infers engineering system', () => {
  const parsed = parseEngineeringIdentifier('Cylinder 1 · cast_head_LW-12416');
  assert.equal(parsed.subassemblyLabel, 'Cylinder 1');
  assert.equal(parsed.systemId, 'cylinders_valvetrain');
  assert.equal(parsed.partNumber, 'LW-12416');
});

test('groups Bendix PC-303 cutaway parts into functional magneto subassemblies', () => {
  const parsed = parseEngineeringIdentifier('pc303_03_ignition_coil_1_section_1');
  assert.equal(parsed.partId, 'pc303_03_ignition_coil_1');
  assert.equal(parsed.systemId, 'ignition');
  assert.equal(parsed.subassemblyLabel, 'Primary Ignition and Breaker');
});

test('merges multi-primitive GLTFLoader meshes under XCAF placeholder groups into one engineering part', () => {
  const groupMain = { name: '=>[0:1:1:3]', children: [] };
  const m0 = { isMesh: true, name: 'pc303_01_magneto_housing_1_0', parent: groupMain };
  const m1 = { isMesh: true, name: 'pc303_01_magneto_housing_1_1', parent: groupMain };
  groupMain.children.push(m0, m1);

  const groupSec = { name: '=>[0:1:1:5]', children: [] };
  const s0 = { isMesh: true, name: 'pc303_01_magneto_housing_1_section_1_0', parent: groupSec };
  const s1 = { isMesh: true, name: 'pc303_01_magneto_housing_1_section_1_1', parent: groupSec };
  groupSec.children.push(s0, s1);

  const root = {
    name: 'Scene',
    traverse(fn) {
      fn(root);
      fn(groupMain);
      fn(m0);
      fn(m1);
      fn(groupSec);
      fn(s0);
      fn(s1);
    },
  };

  const hierarchy = buildEngineeringHierarchy(root);
  assert.equal(hierarchy.parts.size, 1);
  const part = hierarchy.parts.get('pc303_01_magneto_housing_1');
  assert.ok(part);
  assert.equal(part.meshes.length, 4);
});

test('canonical primary, shared interface and installation grouping override legacy group without double counting', () => {
  const root = { name: 'Scene', traverse(fn) {
    for (const name of ['Carb__MA4SPA', 'Cowl__skin', 'Carb__MA4SPA_section_1']) {
      fn({ name, isMesh: true, parent: root });
    }
  }};
  const hierarchy = buildEngineeringHierarchy(root, {
    groups: [{ id: 'old', label: 'Legacy' }],
    parts: [
      { id: 'Carb__MA4SPA', group: 'old', primarySystem: 'fuel_metering',
        secondarySystems: ['induction', 'induction', 'fuel_metering', 'unknown'],
        role: 'functional', teardownLayer: 2, variantNote: 'example' , interfaceNote: 'Air and fuel' },
      { id: 'Cowl__skin', group: 'old', installationGroup: 'installation_structure' },
    ],
  });
  const part = hierarchy.parts.get('Carb__MA4SPA');
  assert.equal(part.primarySystem, 'fuel_metering');
  assert.equal(part.systemId, 'fuel_metering');
  assert.deepEqual(part.secondarySystems, ['induction']);
  assert.equal(part.role, 'functional');
  assert.equal(part.teardownLayer, 2);
  assert.equal(part.variantNote, 'example');
  assert.equal(part.interfaceNote, 'Air and fuel');
  assert.equal(part.meshes.length, 2);
  assert.equal(hierarchy.parts.size, 2);
  assert.equal(hierarchy.systems.has('induction'), false); // secondary is metadata, not another tree node
  const cowl = hierarchy.parts.get('Cowl__skin');
  assert.equal(cowl.primarySystem, undefined);
  assert.equal(cowl.installationGroup, 'installation_structure');
  assert.equal(cowl.systemId, 'installation_structure');
});

test('helper-only meshes and orphan cutaway faces are not counted; preceding faces attach to host', () => {
  const root = { name: 'Scene', traverse(fn) {
    for (const name of ['Solid_section_1', 'Orphan_section_2', 'Helper', 'Solid']) {
      fn({ name, isMesh: true, parent: root });
    }
  }};
  const hierarchy = buildEngineeringHierarchy(root, { parts: [{ id: 'Helper', role: 'helper' }] });
  assert.deepEqual([...hierarchy.parts.keys()], ['Solid']);
  assert.equal(hierarchy.parts.get('Solid').meshes.length, 2);
  assert.equal(hierarchy.meshToPartId.size, 2);
});

test('unknown and installation-as-primary metadata fall back to the legacy group', () => {
  const groups = new Map([['old', { id: 'old', label: 'Legacy' }]]);
  const parsed = parseEngineeringIdentifier('Part', {
    id: 'Part', group: 'old', primarySystem: 'installation_structure',
    secondarySystems: 'cooling', teardownLayer: -1,
  }, groups);
  assert.equal(parsed.systemId, 'old');
  assert.equal(parsed.primarySystem, undefined);
  assert.equal(parsed.secondarySystems, undefined);
  assert.equal(parsed.teardownLayer, undefined);
});
