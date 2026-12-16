import test from 'node:test';
import assert from 'node:assert/strict';
import {
  buildEngineeringHierarchy,
  canonicalSystemPartIds,
  systemExplorerTiers,
  teardownExplorerLayers,
  partsBeforeTeardownLayer,
  isHardwarePart,
  isSharedSystemInterface,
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


test('Explorer projects four canonical tiers, shared membership, and sparse outside-in layers without duplicating solids', () => {
  const root = { name: 'Scene', traverse(fn) {
    for (const [name, userData] of [
      ['Carburetor__body', { cad_part_id: 'Carburetor · body' }],
      ['Carburetor__body_section_1', {}], ['Cowl', {}], ['Crankshaft', {}],
      ['Bolt', {}], ['Gasket', {}], ['Legacy', {}], ['FlowArrow', { motion_helper: true }],
    ]) fn({ name, userData, isMesh: true, parent: root });
  }};
  const hierarchy = buildEngineeringHierarchy(root, { parts: [
    { id: 'Carburetor · body', primarySystem: 'fuel_metering', secondarySystems: ['induction'],
      interfaceNote: 'Meters fuel into induction airflow.', role: 'component', teardownLayer: 2 },
    { id: 'Cowl', installationGroup: 'installation_structure', teardownLayer: 0 },
    { id: 'Crankshaft', primarySystem: 'power_section', teardownLayer: 8 },
    { id: 'Bolt', primarySystem: 'fuel_metering', role: 'hardware', teardownLayer: 2 },
    { id: 'Gasket', primarySystem: 'induction', role: 'seal', teardownLayer: 2 },
  ] });
  const tiers = systemExplorerTiers(hierarchy);
  assert.equal(tiers.length, 4);
  assert.equal(tiers.flatMap(t => t.groups).length, 15);
  assert.equal(tiers[3].groups[0].id, 'installation_structure');
  const carb = [...hierarchy.parts.values()].find(p => p.interfaceNote);
  assert.ok(carb);
  assert.equal(carb.meshes.length, 2);
  assert.deepEqual(canonicalSystemPartIds(hierarchy, 'fuel_metering'), [carb.id, 'Bolt']);
  assert.deepEqual(canonicalSystemPartIds(hierarchy, 'induction'), [carb.id, 'Gasket']);
  assert.deepEqual(canonicalSystemPartIds(hierarchy, 'installation_structure'), ['Cowl']);
  assert.equal(isSharedSystemInterface(carb, 'induction'), true);
  assert.equal(isSharedSystemInterface(carb, 'fuel_metering'), false);
  assert.equal(hierarchy.parts.size, 6);
  assert.deepEqual(teardownExplorerLayers(hierarchy).map(g => g.layer), [0, 2, 8]);
  assert.deepEqual(partsBeforeTeardownLayer(hierarchy, 0), []);
  assert.deepEqual(partsBeforeTeardownLayer(hierarchy, 2), ['Cowl']);
  assert.deepEqual(partsBeforeTeardownLayer(hierarchy, 8), ['Cowl', carb.id, 'Bolt', 'Gasket']);
  assert.ok(isHardwarePart(hierarchy.parts.get('Bolt')));
  assert.ok(isHardwarePart(hierarchy.parts.get('Gasket')));
  assert.equal(isHardwarePart(carb), false);
  assert.equal(isHardwarePart(hierarchy.parts.get('Legacy')), false);
});

test('legacy inferred hierarchy does not masquerade as explicit canonical membership or teardown layers', () => {
  const root = { name: 'Scene', traverse(fn) {
    fn({ name: 'Carburetor__body', isMesh: true, parent: root });
  }};
  const hierarchy = buildEngineeringHierarchy(root);
  assert.equal(hierarchy.parts.size, 1);
  assert.ok(systemExplorerTiers(hierarchy).every(t => t.groups.every(g => g.partIds.length === 0)));
  assert.deepEqual(teardownExplorerLayers(hierarchy), []);
});
