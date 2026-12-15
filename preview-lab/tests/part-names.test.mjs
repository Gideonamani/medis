import test from 'node:test';
import assert from 'node:assert/strict';
import {
  cleanAssemblyName,
  cleanPartName,
  decorationOwner,
  isMechanicalLabel,
  plainNames,
} from '../src/selection/part-names.ts';
import { buildEngineeringHierarchy } from '../src/selection/hierarchy-resolver.ts';

// Solid names taken from the C172P installation contract (preview build 882710c).
const CASES = [
  ['Crankcase__Crankcase_Left_Half_72081', 'Crankcase left half', ['72081']],
  ['Mount__MS20365-624C_Firewall_Mount_Nut_LL', 'Firewall mount nut lower left', ['MS20365-624C']],
  ['Exhaust__1754009-1_Exhaust_Riser_Cyl2_LH_Fwd', 'Exhaust riser, cylinder 2 left forward', ['1754009-1']],
  ['Harness_bnut_cyl_1_upper', 'Harness B-nut, cylinder 1 upper', []],
  ['SparkPlug__REM38E_cyl_3_upper_terminal', 'Cylinder 3 upper terminal', ['REM38E']],
  ['C172P_28V_alternator_external_cooling_fan', '28V alternator external cooling fan', []],
  ['MZ_6222_sliding_pinion_study', 'MZ 6222 sliding pinion', []],
  ['70484_Oil_suction_screen_envelope', 'Oil suction screen', ['70484']],
  ['Ducting__S1053K24T27_00_Cabin_Heat_Hot_Air_SCAT', 'Cabin heat hot air SCAT', ['S1053K24T27-00']],
  ['Mount__S1450_Firewall_Mount_Washer_UL', 'Firewall mount washer upper left', ['S1450']],
  ['C172P_28V_alternator_stator_end_turn_165', '28V alternator stator end turn 165', []],
];

test('cleans solid names into plain words with part numbers on their own', () => {
  for (const [raw, base, numbers] of CASES) {
    const c = cleanPartName(raw);
    assert.equal(c.base, base, raw);
    assert.deepEqual(c.partNumbers, numbers, raw);
  }
});

test('keeps a trailing counter apart, including one before a part number or a stroke number', () => {
  assert.equal(cleanPartName('Valvetrain__tappet_body_72877_7').ordinal, 7);
  assert.equal(cleanPartName('Cylinder_2__cover_screw_6_STD-1925').ordinal, 6);
  assert.equal(cleanPartName('PistonRod_Cyl3__conrod_bolt_2_s1').ordinal, 2);
  // A cylinder's own number is not a counter.
  assert.equal(cleanPartName('STD-2180_drain_hose_cyl_2').ordinal, undefined);
});

test('cleans assembly prefixes', () => {
  assert.equal(cleanAssemblyName('PistonRod_Cyl4'), 'Piston rod, cylinder 4');
  assert.equal(cleanAssemblyName('AccHousing'), 'Accessory housing');
  assert.equal(cleanAssemblyName('Cylinder_1'), 'Cylinder 1');
  assert.equal(cleanAssemblyName('Prop'), 'Propeller');
});

test('only replaces labels that are the solid name spelt out', () => {
  assert.equal(isMechanicalLabel('Valvetrain__tappet_body_72877_7', 'Valvetrain · tappet body 72877 7'), true);
  assert.equal(isMechanicalLabel('cyl-1-piston', 'Cylinder 1 piston, rings and wrist pin'), false);
  assert.equal(isMechanicalLabel('Prop__A1638-11_Washer_3', undefined), true);
});

test('numbers parts that share a name as n of m within one assembly', () => {
  const parts = [1, 2, 3, 4].map((n) => ({ id: `Induction__S1853-1_filter_fastener_${n}`, assembly: 'induction' }));
  parts.push({ id: 'Valvetrain__idler_shaft_bolt_LW31H_UL_75072_2', assembly: 'valvetrain' });
  parts.push({ id: 'cyl-1-piston', assembly: 'cyl', label: 'Cylinder 1 piston, rings and wrist pin' });
  const names = plainNames(parts);
  assert.deepEqual(names.get('Induction__S1853-1_filter_fastener_3'), {
    label: 'Filter fastener (3 of 4)',
    partNumber: 'S1853-1',
  });
  assert.equal(names.get('Valvetrain__idler_shaft_bolt_LW31H_UL_75072_2').label, 'Idler shaft bolt upper left (no. 2)');
  assert.equal(names.has('cyl-1-piston'), false);
});

test('finds the part a label print sits on', () => {
  const ids = new Set(['engine_oil_filter_spin_on_canister']);
  const has = (id) => ids.has(id);
  assert.equal(decorationOwner('engine_oil_filter_spin_on_canister_label_print_s4', has), 'engine_oil_filter_spin_on_canister');
  assert.equal(decorationOwner('engine_oil_filter_spin_on_canister_label_black_ink', has), 'engine_oil_filter_spin_on_canister');
  assert.equal(decorationOwner('Slick_4251_right_data_plate', has), null);
});

test('a tapped label print selects the filter can, which shows a plain name', () => {
  const mesh = (name) => ({ isMesh: true, name, parent: null });
  const can = mesh('engine_oil_filter_spin_on_canister');
  const print = mesh('engine_oil_filter_spin_on_canister_label_print_s4');
  const bolts = [1, 2].map((n) => mesh(`Prop__A1638-11_Washer_${n}`));
  const all = [can, print, ...bolts];
  const root = { name: 'Scene', traverse: (fn) => { fn(root); all.forEach(fn); } };
  const contract = {
    parts: all.map((m) => ({ id: m.name, label: m.name.replace(/__/g, ' · ').replace(/_/g, ' ') })),
  };

  const h = buildEngineeringHierarchy(root, contract);
  assert.equal(h.meshToPartId.get(print), 'engine_oil_filter_spin_on_canister');
  assert.equal(h.parts.has('engine_oil_filter_spin_on_canister_label_print_s4'), false);
  assert.equal(h.parts.get('engine_oil_filter_spin_on_canister').meshes.length, 2);
  assert.equal(h.parts.get('engine_oil_filter_spin_on_canister').label, 'Engine oil filter spin on canister');
  const washer = h.parts.get('Prop__A1638-11_Washer_2');
  assert.equal(washer.label, 'Washer (2 of 2)');
  assert.equal(washer.partNumber, 'A1638-11');
  assert.equal(washer.subassemblyLabel, 'Propeller');
});

test('model tags are never part numbers, and a renamed part keeps no stale guess', () => {
  assert.deepEqual(cleanPartName('C172P_28V_alternator_external_cooling_fan').partNumbers, []);
  assert.deepEqual(cleanPartName('Ducting__C172P_ALX8403_Alternator_Blast_Tube').partNumbers, ['ALX8403']);
  const mesh = (name) => ({ isMesh: true, name, parent: null });
  const fan = mesh('C172P_28V_alternator_external_cooling_fan');
  const cable = mesh('C172P_tachometer_drive_cable');
  const root = { name: 'Scene', traverse: (fn) => { fn(root); [fan, cable].forEach(fn); } };
  const h = buildEngineeringHierarchy(root, { parts: [{ id: fan.name, label: fan.name.replace(/_/g, ' ') }] });
  assert.equal(h.parts.get(fan.name).partNumber, undefined);
  assert.equal(h.parts.get(cable.name).label, 'Tachometer drive cable');
  assert.equal(h.parts.get(cable.name).partNumber, undefined);
});

test('a zero-padded counter at the end is a counter; one inside the name is a dash number', () => {
  const end = cleanPartName('Mount__AN960-416_Washer_01');
  assert.deepEqual([end.partNumbers, end.ordinal], [['AN960-416'], 1]);
  const afterNumber = cleanPartName('Mount__AN960-416_01');
  assert.deepEqual([afterNumber.partNumbers, afterNumber.ordinal], [['AN960-416'], 1]);
  const caps = cleanPartName('Battery__C614002-0101_Cell_Cap_06');
  assert.deepEqual([caps.partNumbers, caps.ordinal], [['C614002-0101'], 6]);
  const dash = cleanPartName('Ducting__S1053K24T27_00_Cabin_Heat_Hot_Air_SCAT');
  assert.deepEqual([dash.partNumbers, dash.ordinal], [['S1053K24T27-00'], undefined]);
});
