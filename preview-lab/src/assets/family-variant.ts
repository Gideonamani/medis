import * as THREE from 'three';
import type { GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';

/**
 * Engines of one family drawn from a shared part library (scripts/family_library.py, scaling plan #330).
 *
 * The library GLB holds every part of every engine in the family once. An engine hides the library parts it does not
 * have, gives back their own names to its parts stored under `<name>@<engine>` (a part that differs from another
 * engine's part of the same name), and plays its own clips, stored as `<clip>@<engine>`. The first engine of a library
 * keeps every name as it is, so its parts read the same as in its own GLB.
 *
 * A split library (`medis.family-library/v2`) is two files instead: a base with the parts every engine shares, and
 * the engine's own file with its other parts, under their own names, and its clips. `mergeFamilyParts` puts them
 * together.
 */

/** How one engine is built from the library. */
export interface FamilyVariantManifest {
  /** Library nodes this engine does not have. */
  hide: string[];
  /** Library node name -> the engine's own part name. */
  rename: Record<string, string>;
  /** The engine's own clip name -> the library clip that holds it. */
  clips: Record<string, string>;
  /** How many parts the engine has. */
  parts: number;
}

export interface FamilyLibraryManifest {
  schema: 'medis.family-library/v1';
  variants: Record<string, FamilyVariantManifest>;
  library: { nodes: number; shared_by_all: number; variants: string[] };
}

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);

/** A plain object whose every value is a string (a name map), or null. */
function stringMap(value: unknown): Record<string, string> | null {
  if (!isRecord(value)) return null;
  return Object.values(value).every((v) => typeof v === 'string') ? (value as Record<string, string>) : null;
}

/** The named engine's recipe, or an error that says what is wrong with the manifest. */
export function variantOf(manifest: unknown, key: string): FamilyVariantManifest {
  if (!isRecord(manifest) || manifest.schema !== 'medis.family-library/v1' || !isRecord(manifest.variants)) {
    throw new Error('The family library manifest is not a medis.family-library/v1 file.');
  }
  const variant = Object.hasOwn(manifest.variants, key) ? manifest.variants[key] : undefined;
  if (!isRecord(variant)) throw new Error(`The family library has no engine "${key}".`);
  const { hide, parts } = variant;
  const rename = stringMap(variant.rename);
  const clips = stringMap(variant.clips);
  if (!Array.isArray(hide) || !hide.every((n) => typeof n === 'string') || !rename || !clips
      || typeof parts !== 'number' || !Number.isInteger(parts) || parts < 0) {
    throw new Error(`The family library's recipe for "${key}" is malformed: it needs a list of hidden part names, `
      + 'name and clip maps of strings, and a part count.');
  }
  return { hide: hide as string[], rename, clips, parts };
}

/** Node names as GLTFLoader writes them (spaces become underscores; `[ ] . : /` are dropped). */
const loaderName = (name: string): string => THREE.PropertyBinding.sanitizeNodeName(name);

function splitTrackName(name: string): [string, string] {
  const dot = name.lastIndexOf('.');
  return dot < 0 ? [name, ''] : [name.slice(0, dot), name.slice(dot)];
}

/**
 * Turns a loaded family library into one engine, in place: hidden parts leave the scene, renamed parts take their
 * own names, and only the engine's clips stay, under their own names and retargeted to those parts. Returns how many
 * parts were hidden.
 */
export function applyFamilyVariant(gltf: Pick<GLTF, 'scene' | 'animations'>, variant: FamilyVariantManifest): number {
  const hide = new Set(variant.hide.map(loaderName));
  const rename = new Map(Object.entries(variant.rename).map(([lib, own]) => [loaderName(lib), loaderName(own)]));

  const doomed: THREE.Object3D[] = [];
  gltf.scene.traverse((obj) => {
    if (obj !== gltf.scene && hide.has(obj.name)) doomed.push(obj);
  });
  for (const obj of doomed) obj.removeFromParent();

  // Rename after removal, so a kept part never shares its name with a hidden one still in the scene.
  gltf.scene.traverse((obj) => {
    const own = rename.get(obj.name);
    if (own !== undefined) obj.name = own;
  });

  const wanted = new Map(Object.entries(variant.clips).map(([own, lib]) => [lib, own]));
  gltf.animations = gltf.animations
    .filter((clip) => wanted.has(clip.name))
    .map((clip) => {
      const tracks = clip.tracks
        .filter((track) => !hide.has(splitTrackName(track.name)[0]))
        .map((track) => {
          const [target, path] = splitTrackName(track.name);
          const own = rename.get(target);
          if (own !== undefined) track.name = own + path;
          return track;
        });
      return new THREE.AnimationClip(wanted.get(clip.name) as string, clip.duration, tracks, clip.blendMode);
    });
  return doomed.length;
}

/**
 * Puts an engine's own file of a split family library together with the library's base, in place of the base: the
 * engine's parts join the base's scene, and its clips become the model's. A clip that moves a base part reaches it
 * through an empty stand-in of the same name in the engine's file (`extras.familyBasePart`), which is dropped here, so
 * its tracks find the base part by name. Returns how many parts the engine's file added.
 */
export function mergeFamilyParts(
  base: Pick<GLTF, 'scene' | 'animations'>,
  own: Pick<GLTF, 'scene' | 'animations'>,
): number {
  const present = new Set<string>();
  base.scene.traverse((obj) => {
    if (obj !== base.scene) present.add(obj.name);
  });
  const moving: THREE.Object3D[] = [];
  const missing: string[] = [];
  for (const obj of own.scene.children) {
    if (obj.userData?.familyBasePart) {
      if (!present.has(obj.name)) missing.push(obj.name);
      continue;
    }
    if (present.has(obj.name)) throw new Error(`The engine's file and the family base both have a part "${obj.name}".`);
    moving.push(obj);
  }
  if (missing.length) {
    throw new Error(`The engine's clips move parts the family base does not have: ${missing.slice(0, 3).join(', ')}.`);
  }
  for (const obj of moving) base.scene.add(obj);
  base.animations = own.animations;
  return moving.length;
}
