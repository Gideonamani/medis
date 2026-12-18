import * as THREE from 'three';
import type { EngineeringHierarchy } from '../types/viewer.ts';

export function resolveMotionParts(hierarchy: EngineeringHierarchy, ids: readonly string[]): string[] {
  const resolved = new Set<string>();
  for (const id of ids) {
    if (typeof id !== 'string') continue;
    const key = hierarchy.parts.has(id) ? id : THREE.PropertyBinding.sanitizeNodeName(id);
    if (hierarchy.parts.has(key)) resolved.add(key);
  }
  return [...resolved];
}

/** GLTFLoader may animate a parent group shared by several mesh primitives. */
export function operatingParts(hierarchy: EngineeringHierarchy, clip: THREE.AnimationClip, focus?: string[]): string[] {
  const explicit = resolveMotionParts(hierarchy, Array.isArray(focus) ? focus : []);
  if (explicit.length) return explicit;
  const targets = new Set(clip.tracks.map(track => THREE.PropertyBinding.parseTrackName(track.name).nodeName));
  const ids: string[] = [];
  for (const [id, part] of hierarchy.parts) {
    if (part.meshes.some(mesh => {
      for (let node: THREE.Object3D | null = mesh; node; node = node.parent) {
        if ((node.name && targets.has(node.name)) || targets.has(node.uuid)) return true;
      }
      return false;
    })) ids.push(id);
  }
  return ids;
}
