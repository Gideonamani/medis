import test from 'node:test';
import assert from 'node:assert/strict';
import { AIRFRAME_QUESTIONS, changesBetween, coverage, groupParts, missingFromRecord, reportOf } from '../scripts/arcade-coverage.mjs';
import { ARCADE_PARTS } from '../src/arcade/arcade-parts.ts';

const model = (...names) => ({
  scenes: [{ nodes: names.map((_, i) => i) }],
  nodes: names.map((name) => ({ name, mesh: 0 })),
});

test('a question with no part and a part with no question are both listed', () => {
  const { noPart, uncovered } = coverage(model('MZ_6222_motor_can', 'Airborne_211CC_vacuum_pump_casting'));
  assert.ok(!noPart.includes('Starter motor'));
  assert.ok(noPart.includes('Magnetos'));
  assert.deepEqual(uncovered.map(({ label }) => label), ['Airborne vacuum pump casting']);
});

test('a part that only Quick Fire has says what the game takes it for', () => {
  const { uncovered, quickOnly } = coverage(model('Slick_4370_right_main_frame', 'LW-15472_Fuel_pump_rocker_arm'));
  assert.deepEqual(uncovered, []);
  assert.deepEqual(quickOnly.map(({ as }) => as), ['Magneto', 'Rocker arm']);
});

test('covers, flow shapes, fasteners and lettering are not parts to ask about', () => {
  const gltf = model('Cowl__Nose', 'oil_flow', 'STD-1410_nut', 'Real_part');
  gltf.nodes[1].extras = { motion_helper: 'oil-flow' };
  const { uncovered } = coverage(gltf, { roles: new Map([['STD-1410_nut', 'hardware'], ['Real_part', 'component']]) });
  assert.deepEqual(uncovered.map(({ label }) => label), ['Real part']);
});

test('a bare engine is not asked about the airframe', () => {
  const ids = new Set(ARCADE_PARTS.map(({ id }) => id));
  assert.deepEqual([...AIRFRAME_QUESTIONS].filter((id) => !ids.has(id)), [], 'gone from ARCADE_PARTS');
  assert.ok(!coverage(model('a')).noPart.includes('Firewall'));
  assert.ok(coverage(model('a'), { installation: true }).noPart.includes('Firewall'));
});

test('the pieces of one accessory are one line, and unlike parts are not merged', () => {
  assert.deepEqual(groupParts(['LW-15472_Fuel_pump_upper_body', 'LW-15472_Fuel_pump_lower_body']),
    [{ label: 'LW-15472 Fuel pump', count: 2 }]);
  assert.deepEqual(groupParts(['Cylinder_1_·_exhaust_seat', 'Cylinder_2_·_exhaust_seat', 'Cylinder_1_·_exhaust_guide']),
    [{ label: 'exhaust seat', count: 2 }, { label: 'exhaust guide', count: 1 }]);
});

test('a recorded part that the model does not show is listed', () => {
  const record = {
    stations: { magneto_left: {}, magneto_right: {} },
    pending_stations: { vacuum_pump: 'Not indexed yet.', crankshaft: 'A note, not a station.' },
    installation_parts: [{ part_number: 'LW-12706', name: 'Magneto adapter (left)' }, { part_number: '61544', name: 'Plunger' }],
  };
  const names = ['Slick_4371_left_main_frame', '60430_vacuum_pump_cover', '61544_Fuel_pump_plunger'];
  assert.deepEqual(missingFromRecord(record, names), ['magneto right', 'vacuum pump', 'Magneto adapter (LW-12706)']);
  assert.deepEqual(missingFromRecord(record, [...names, 'Slick_4371_right_main_frame', 'Vacuum__211CC_body', 'LW12706_adapter']), []);
});

test('the bake is told which gaps are new and which are closed', () => {
  const result = (over) => reportOf([{ name: 'Engine', asked: 2, noPart: [], uncovered: [], quickOnly: [], notOnModel: [], ...over }]);
  const before = result({ notOnModel: ['vacuum pump'], uncovered: [{ label: 'Governor', count: 3 }] });
  const after = result({ uncovered: [{ label: 'Governor', count: 5 }, { label: 'Fuel pump', count: 9 }] });
  const text = changesBetween(before, after);
  assert.match(text, /1 new:\n\n- Engine, parts with no question: Fuel pump\n/);
  assert.match(text, /1 closed:\n\n- Engine, on record, not on the model: vacuum pump\n/);
  assert.match(changesBetween(after, after), /No new gap/);
});
