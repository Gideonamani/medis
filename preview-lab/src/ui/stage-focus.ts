import type { ContractMotionStage } from '../selection/hierarchy-resolver.ts';
import type { Stage } from './motion-player.ts';

// Viewer annotations for the two published D2J starting sequences. Resolve only
// participating node IDs, using the same families as web_system_flows.py.
const startingTargets = new Map<string, RegExp>([
  ['Battery & contactors', /Battery__C614002|starter_contactor|master_battery_contactor/i],
  ['Starter feed cable (KA12)', /Battery__0570311-KA12|MZ_6222_terminal/],
  ['Starter supply', /MZ_6222_(terminal|motor)/],
  ['Pinion torque', /MZ_6222_(sliding|retracted)_pinion|72566_149_tooth/],
  ['Pinion drive', /MZ_6222_(sliding|retracted)_pinion|72566_149_tooth/],
  ['Ring gear & crankshaft', /72566_149_tooth|crankshaft_forging/],
  ['Crankshaft torque', /72566_149_tooth|crankshaft_forging/],
]);

export function motionStage(model: string, clip: string, stage: ContractMotionStage, ids: readonly string[]): Stage {
  const label = String(stage.label ?? '');
  const reference = clip === 'starting-system' &&
    (model === 'c172p-o320-d2j-installation' || model === 'lycoming-o320-d2j');
  const pattern = reference ? startingTargets.get(label) : undefined;
  const focusParts = Array.isArray(stage.focusParts)
    ? stage.focusParts.filter(id => typeof id === 'string')
    : pattern ? ids.filter(id => pattern.test(id)) : undefined;
  const dir = stage.cameraDir;
  const cameraDir = Array.isArray(dir) && dir.length === 3 && dir.every(Number.isFinite)
    && Math.hypot(...dir) > 0 ? dir : undefined;
  return { progress: Number(stage.progress), label, note: String(stage.note ?? ''), focusParts, cameraDir };
}
