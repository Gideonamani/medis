import { resolveMotionParts } from '../selection/motion-parts.ts';
import type { StudyContract } from '../selection/hierarchy-resolver.ts';
import type { EngineeringHierarchy } from '../types/viewer.ts';
import type { MotionView } from './lesson-view.ts';

type StudySystem = NonNullable<StudyContract['systems']>[number];

/** The view a system entry asks its motion to open in, with its part ids as this model names them. */
export function motionView(
  hierarchy: EngineeringHierarchy,
  system: StudySystem,
  /** The viewer's section position, -1 to 1, of a coordinate on an axis. */
  positionAt: (axis: 'x' | 'y' | 'z', at: number) => number
): MotionView | null {
  const view = system.view;
  if (!view || !['x', 'y', 'z'].includes(view.section?.axis) || !Number.isFinite(view.section.at)) return null;
  return {
    vizMode: view.vizMode === 'solid' ? 'solid' : 'xray',
    section: {
      axis: view.section.axis,
      position: positionAt(view.section.axis, view.section.at),
      inverted: Boolean(view.section.inverted),
    },
    coverIds: resolveMotionParts(hierarchy, system.contextGhostIds ?? []),
    wholeIds: resolveMotionParts(hierarchy, view.wholeIds ?? []),
  };
}
