import type { ContractMotionStage } from '../selection/hierarchy-resolver.ts';
import type { Stage } from './motion-player.ts';

// Older exports have stage captions but no camera annotations. Match within each
// system's own participants, using the families in scripts/web_system_flows.py.
const pinion = /MZ_6222_(sliding|retracted)_pinion|72566_149_tooth/;
const drive = /v_belt_pulley|C172P_alternator_belt|74414_support/;
const targets = new Map<string, Map<string, RegExp>>([
  ['starting-system', new Map([
    ['Battery & contactors', /Battery__C614002|starter_contactor|master_battery_contactor/i],
    ['Starter feed cable (KA12)', /Battery__0570311-KA12|MZ_6222_terminal/],
    ['Starter supply', /MZ_6222_(terminal|motor)/],
    ['Pinion torque', pinion],
    ['Pinion drive', pinion],
    ['Ring gear & crankshaft', /72566_149_tooth|crankshaft_forging/],
    ['Crankshaft torque', /72566_149_tooth|crankshaft_forging/],
  ])],
  ['electrical-charging', new Map([
    ['V-belt mechanical drive', drive],
    ['Mechanical drive', drive],
    ['Stator generation', /alternator_stator_band|Delco_1101915_field_frame/],
    ['B+ output feed', /alternator_output_stud|Alternator_B_Lead/],
    ['Output terminal', /alternator_output_stud|Delco_1101915_barrel_terminal/],
  ])],
  ['cooling-airflow', new Map([
    ['Ram air inlets', /Nose_Cap_Inlet_Lip/],
    ['Upper high-pressure plenum', /Baffle__.*(Seal_Cyl[1-4]_Upper|Baffle_Rear_Vertical)/],
    ['Cylinder cooling fins', /nitrided_barrel|cast_head/],
    ['8406R oil cooler branch', /8406R_Stewart_Warner_Oil_Cooler/],
    ['Lower cowl exit', /Cooling_Exit_Lip/],
  ])],
  ['fuel-flow', new Map([
    ['Firewall strainer', /Firewall_Fuel_Strainer/],
    ['Ram air and filter', /Cold_Ram_Air_Hose|filter_element_frame/],
    ['Float chamber and venturi', /10-5217_(float_chamber|updraft_air_body)/],
    ['Sump induction riser', /Oil_sump_casting|10-5217_updraft_air_body/],
    ['Intake pipes to the valves', /D2J_induction_pipe|intake_valve/],
    ['Float bowl & venturi', /10-5217_(float_chamber|updraft_air_body)/],
    ['Sump induction plenum', /induction_pipe|Induction_runner|Oil_sump_casting/],
    ['Induction pipes to ports', /intake_port_gasket|intake-valve/],
    ['Fuel pump supply', /fuel_pump_HiP|unmetered_fuel_inlet/],
    ['RSA-5AD1 servo metering', /servo_2524145/],
    ['Flow divider & injector nozzles', /divider_2524232|Fuel_nozzle_/],
  ])],
  ['oil-flow', new Map([
    ['Sump, pickup and pump', /Oil_suction_screen|Oil_pump_body|Oil_sump_casting/],
    ['Cooler by-pass valve and 8406R cooler', /53E22144_thermostatic_valve|8406R_Stewart_Warner_Oil_Cooler/],
    ['Filter, relief valve and oil headers', /oil_filter_spin_on_canister$|oil_relief/i],
    ['Bearings, crankpins and splash', /crankshaft_forging|conrod_bearing_shell/],
    ['Pushrods, rockers and return', /__pushrod_[12]$|__rocker_[12]$|oil_drain_tube/i],
    ['Sump oil pool & suction screen', /Oil_suction_screen|Oil_sump_casting/],
    ['Gear pump & spin-on filter', /Oil_pump_driv|oil_filter_spin_on_canister$/],
    ['Main gallery, cam & hollow pushrods', /camshaft-and-gear|pushrod|crankshaft_forging/],
    ['Tangential rocker drainback to sump', /rocker_oil_drain_elbow|Oil_drainback_tube/],
  ])],
  ['environmental-heat', new Map([
    ['Fresh-air baffle pickup', /Cabin_Heat_Baffle_Collar|Cabin_Heat_Fresh_Air/],
    ['Muffler shroud heat exchanger', /Muffler_Cabin_Heat_Shroud|Transverse_Muffler/],
    ['Hot-air SCAT to firewall valve box', /Cabin_Heat_Hot_Air|Firewall_Cabin_Heat_Valve_Box/],
    ['Carburetor heat branch', /Carb_Heat_SCAT|0552164-4_formed_housing/],
  ])],
  ['controls-indicating', new Map([
    ['Throttle Bowden cable', /Throttle_Control_Cable|throttle_control_lever/],
    ['Mixture Bowden cable', /Mixture_Control_Cable|mixture_control_lever/],
    ['Carburetor heat cable', /Carb_Heat_Control_Cable|0552164-4_formed_housing/],
    ['Tachometer drive & indication', /tachometer_drive_shaft|Tachometer_Grommet/],
  ])],
  ['fire-protection', new Map([
    ['Engine Fire Zone vs. Cabin Zone', /Firewall_Bulkhead_Sheet|Firewall_Channel/],
    ['Firewall thermal deflection', /Firewall_Bulkhead_Sheet/],
    ['Sealed penetrations & fire-sleeved hoses', /Grommet|Plumbing__S2495-8-/],
  ])],
]);

const cylinderTargets = new Map([
  ['airflow-induction', /intake[-_](port|valve)|induction_pipe|Induction_runner/],
  ['exhaust-flow', /exhaust[-_](port|valve|riser)/i],
  ['airflow-four-stroke', /piston|nitrided_barrel|cast_head|port_gasket/],
  ['valve-train', /[-_](valve|rocker|pushrod|tappet)/],
  ['ignition-and-spark', /spark_plug_insert|REM38E/],
  ['propeller-drive', /piston_forged/],
]);

// Camera offsets use glTF axes: X forward, Y up, Z starboard. Look in
// from the active bank instead of looking through the opposite cylinders.
function approach(clip: string, label: string, cylinder?: string): Stage['cameraDir'] {
  if (cylinder && cylinderTargets.has(clip)) {
    const side = Number(cylinder) % 2 ? 1 : -1;
    return [0.5, clip === 'exhaust-flow' || clip === 'airflow-induction' ? -0.4 : 0.45, side];
  }
  if (clip === 'cooling-airflow') {
    switch (label) {
      case 'Ram air inlets': return [1, 0.15, 0.2];
      case 'Upper high-pressure plenum': return [0.25, 1, 0.2];
      case 'Cylinder cooling fins': return [0.4, 0.4, 1];
      case '8406R oil cooler branch': return [-0.5, 0.4, 1];
      case 'Lower cowl exit': return [-0.35, -1, 0.4];
    }
  }
  if (clip === 'fire-protection') {
    return label === 'Engine Fire Zone vs. Cabin Zone' ? [0.25, 0.25, 1] : [1, 0.2, 0.35];
  }
  return undefined;
}

function stageTargets(clip: string, label: string, ids: readonly string[], cylinder?: string) {
  const pattern = targets.get(clip)?.get(label);
  if (pattern) return ids.filter(id => pattern.test(id));

  // Follow the named event, not the stage index. Firing order and clip offsets
  // differ. Composite four-stroke captions put the power cylinder first.
  const family = cylinderTargets.get(clip);
  if (!family || !cylinder) return undefined;
  const belongs = new RegExp(`(?:cylinder|cyl)[ _-]?${cylinder}(?![0-9])`, 'i');
  return ids.filter(id => (belongs.test(id) && family.test(id)) ||
    (clip === 'propeller-drive' && /Prop__.*(Propeller_Spacer|Spinner_Bulkhead_Aft)/.test(id)));
}

// These exports share the system captions and part naming used by web_system_flows.py.
const referenceModels = new Set([
  'c172p-o320-d2j-installation', 'lycoming-o320-d2j', 'lycoming-io320-b1a', 'pa30-io320-b1a-left',
  'lycoming-o320-e2d', 'lycoming-o320-d2g', 'lycoming-o320-e2h',
]);

export function motionStage(model: string, clip: string, stage: ContractMotionStage, ids: readonly string[]): Stage {
  const label = String(stage.label ?? '');
  const cylinder = /\bCyl(?:inder)? ([1-4])\b/i.exec(label)?.[1];
  const reference = referenceModels.has(model);
  const focusParts = Array.isArray(stage.focusParts)
    ? stage.focusParts.filter(id => typeof id === 'string')
    : reference ? stageTargets(clip, label, ids, cylinder) : undefined;
  const inferred = !Array.isArray(stage.focusParts) && focusParts?.length;
  const dir = stage.cameraDir ?? (inferred ? approach(clip, label, cylinder) : undefined);
  const cameraDir = Array.isArray(dir) && dir.length === 3 && dir.every(Number.isFinite)
    && Math.hypot(...dir) > 0 ? dir : undefined;
  return { progress: Number(stage.progress), label, note: String(stage.note ?? ''), focusParts, cameraDir };
}
