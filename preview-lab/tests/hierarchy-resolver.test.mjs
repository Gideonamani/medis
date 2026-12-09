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

test('parses IO-320 middot identifiers (both raw and GLTFLoader-sanitized) and infers engineering system', () => {
  const parsed = parseEngineeringIdentifier('Cylinder 1 · cast_head_LW-12416');
  assert.equal(parsed.subassemblyLabel, 'Cylinder 1');
  assert.equal(parsed.systemId, 'cylinders_valvetrain');
  assert.equal(parsed.partNumber, 'LW-12416');

  const sanitized = parseEngineeringIdentifier('Cylinder_1_·_cast_head_LW-12416');
  assert.equal(sanitized.subassemblyLabel, 'Cylinder 1');
  assert.equal(sanitized.systemId, 'cylinders_valvetrain');
  assert.equal(sanitized.partNumber, 'LW-12416');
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

test('maps unprefixed C172P and O-320-D2J parts into meaningful subassemblies instead of General', () => {
  const cases = [
    ['10-5217_updraft_air_body', 'Carburetor MA 4SPA'],
    ['31C-15_Carb_stud_1', 'Carburetor MA 4SPA'],
    ['D2J_induction_pipe_cyl_1', 'Induction Pipes'],
    ['73346_intake_bolt_cyl_3_1', 'Induction Pipes'],
    ['Slick_4251_left_main_frame', 'Left Magneto Slick 4251'],
    ['Slick_4251_right_distributor_housing', 'Right Magneto Slick 4251'],
    ['C172P_28V_alternator_stator_band', 'Alternator and Drive'],
    ['MZ_6222_motor_can', 'Starter MZ 6222'],
    ['75736_Oil_dipstick_cap', 'Oil Filler and Dipstick'],
    ['engine_oil_filter_spin_on_canister', 'Oil Filter Assembly'],
    ['breather_draft_elbow', 'Crankcase Breather'],
    ['68759_oil_drain_tube_cyl_1', 'Oil Drain Tubes'],
    ['Harness_lead_cyl_1_upper', 'Ignition Harness'],
    ['Support_R_top_bracket_stay', 'Ignition Harness'],
    ['crankshaft_forging_75008', 'Crankshaft'],
    ['cyl-2-piston', 'Cylinder 2'],
    ['cyl-4-exhaust-valve', 'Cylinder 4'],
  ];

  for (const [partId, expectedSub] of cases) {
    const parsed = parseEngineeringIdentifier(partId);
    assert.equal(parsed.subassemblyLabel, expectedSub, `expected ${partId} -> ${expectedSub}`);
    assert.notEqual(parsed.subassemblyLabel, 'General');
  }
});

