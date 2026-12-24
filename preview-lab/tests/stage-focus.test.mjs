import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { motionStage } from '../src/ui/stage-focus.ts';

const inventory = JSON.parse(readFileSync(
  new URL('../../scripts/fixtures/canonical_system_inventory.json', import.meta.url), 'utf8'));
const installed = 'c172p-o320-d2j-installation';
const injected = 'lycoming-io320-b1a';
const parts = model => Object.values(inventory[model === installed ? 'c172p-17274010-installation-story' : model]).flat();

function check(model, clip, label, expected) {
  const stage = motionStage(model, clip, { progress: 0, label }, parts(model));
  assert.ok(stage.focusParts?.some(id => expected.test(id)), `${clip}: ${label} expected ${expected}`);
  return stage;
}

test('C172P non-cylinder stages frame the named hardware in the canonical inventory', () => {
  const cases = {
    'starting-system': [
      ['Battery & contactors', /Battery__C614002/], ['Starter feed cable (KA12)', /KA12/],
      ['Pinion torque', /pinion/], ['Ring gear & crankshaft', /72566/],
    ],
    'electrical-charging': [
      ['V-belt mechanical drive', /alternator_belt/], ['Stator generation', /stator_band/],
      ['B+ output feed', /Alternator_B_Lead/],
    ],
    'cooling-airflow': [
      ['Ram air inlets', /Inlet_Lip/], ['Upper high-pressure plenum', /Baffle_Rear/],
      ['Cylinder cooling fins', /nitrided_barrel/], ['8406R oil cooler branch', /8406R/],
      ['Lower cowl exit', /Exit_Lip/],
    ],
    'oil-flow': [
      ['Sump, pickup and pump', /suction_screen/], ['Cooler by-pass valve and 8406R cooler', /8406R/],
      ['Filter, relief valve and oil headers', /spin_on_canister/],
      ['Bearings, crankpins and splash', /crankshaft_forging/], ['Pushrods, rockers and return', /pushrod/],
    ],
    'fuel-flow': [
      ['Firewall strainer', /Firewall_Fuel_Strainer/], ['Ram air and filter', /filter_element_frame/],
      ['Float chamber and venturi', /float_chamber/], ['Sump induction riser', /Oil_sump/],
      ['Intake pipes to the valves', /induction_pipe/],
    ],
    'environmental-heat': [
      ['Fresh-air baffle pickup', /Fresh_Air/], ['Muffler shroud heat exchanger', /Muffler/],
      ['Hot-air SCAT to firewall valve box', /Valve_Box/], ['Carburetor heat branch', /Carb_Heat_SCAT/],
    ],
    'controls-indicating': [
      ['Throttle Bowden cable', /Throttle_Control/], ['Mixture Bowden cable', /Mixture_Control/],
      ['Carburetor heat cable', /Carb_Heat_Control/], ['Tachometer drive & indication', /tachometer_drive/],
    ],
    'fire-protection': [
      ['Engine Fire Zone vs. Cabin Zone', /Bulkhead_Sheet/], ['Firewall thermal deflection', /Bulkhead_Sheet/],
      ['Sealed penetrations & fire-sleeved hoses', /Grommet/],
    ],
  };
  for (const [clip, stages] of Object.entries(cases)) {
    for (const [label, expected] of stages) check(installed, clip, label, expected);
  }
});

test('all six cylinder-driven flows track the named event and approach its own bank', () => {
  for (const n of [3, 2, 4, 1]) {
    for (const [clip, label, expected] of [
      ['ignition-and-spark', `Cylinder ${n} fires`, /REM38E/],
      ['exhaust-flow', `Cylinder ${n} exhaust valve opens`, /exhaust_valve/],
      ['airflow-induction', `Cyl ${n} intake surge`, /intake_valve/],
      ['airflow-four-stroke', `Cyl ${n} power (1-3-2-4)`, /piston_forged/],
      ['valve-train', `Cyl ${n} intake & exhaust lift`, /pushrod/],
      ['propeller-drive', `Cylinder ${n} power stroke`, /piston_forged/],
    ]) {
      const stage = check(installed, clip, label, expected);
      assert.equal(Math.sign(stage.cameraDir[2]), n % 2 ? 1 : -1);
      assert.ok(stage.focusParts.every(id => id.startsWith('Prop__') ||
        new RegExp(`(?:cylinder|cyl)_?${n}(?![0-9])`, 'i').test(id)), stage.focusParts.join(', '));
    }
  }
});

test('standalone hardware and composite captions use their own IDs', () => {
  check(injected, 'fuel-flow', 'RSA-5AD1 servo metering', /servo_2524145/);
  check(injected, 'fuel-flow', 'Flow divider & injector nozzles', /divider_2524232/);
  check(injected, 'oil-flow', 'Tangential rocker drainback to sump', /rocker_oil_drain/);
  check(injected, 'electrical-charging', 'Output terminal', /Delco/);
  const stage = check(injected, 'valve-train', '0° · Cyl 2 Intake / Cyl 4 Exhaust Open', /cyl-2-intake-valve/);
  assert.ok(stage.focusParts.every(id => id.startsWith('cyl-2-')));
});

test('unrelated participants never substitute for missing hardware and explicit targets win', () => {
  const stage = { progress: 5, label: 'Ram air inlets' };
  const missing = motionStage(installed, 'cooling-airflow', stage, ['Cylinder_1__cast_head_LW-12416']);
  assert.deepEqual(missing.focusParts, []);
  assert.equal(missing.cameraDir, undefined);
  const custom = motionStage(installed, 'cooling-airflow', { ...stage, focusParts: ['custom'] }, []);
  assert.deepEqual(custom.focusParts, ['custom']);
  assert.equal(custom.cameraDir, undefined);
});

test('explicit starter targets survive a caption change in both D2J exports', () => {
  const focusParts = ['MZ_6222_sliding_pinion_study', 'StarterRing__72566_149_tooth_visual_ring'];
  for (const model of [installed, 'lycoming-o320-d2j']) {
    const ids = parts(model);
    assert.ok(focusParts.every(id => ids.includes(id)));
    const stage = motionStage(model, 'starting-system', { progress: 42.5, label: 'Renamed', focusParts }, ids);
    assert.deepEqual(stage.focusParts, focusParts);
  }
});

test('sibling O-320s infer Step focus only from matching participants and respect explicit targets', () => {
  const stage = { progress: 0, label: 'Cyl 2 intake surge' };
  const ids = ['cyl-1-intake-valve', 'cyl-2-intake-valve', 'cyl-2-exhaust-valve'];
  for (const model of ['lycoming-o320-e2d', 'lycoming-o320-d2g', 'lycoming-o320-e2h']) {
    const inferred = motionStage(model, 'airflow-induction', stage, ids);
    assert.deepEqual(inferred.focusParts, ['cyl-2-intake-valve'], model);
    assert.equal(Math.sign(inferred.cameraDir[2]), -1);
    const missing = motionStage(model, 'airflow-induction', stage, [ids[0]]);
    assert.deepEqual(missing.focusParts, []);
    assert.equal(missing.cameraDir, undefined);
    const explicit = motionStage(model, 'airflow-induction', { ...stage, focusParts: [ids[0]] }, ids);
    assert.deepEqual(explicit.focusParts, [ids[0]]);
    assert.equal(explicit.cameraDir, undefined);
  }
  assert.equal(motionStage('unknown', 'airflow-induction', stage, ids).focusParts, undefined);
});
