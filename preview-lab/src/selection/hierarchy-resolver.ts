import * as THREE from 'three';
import type {
  EngineeringGroupNode,
  EngineeringHierarchy,
  EngineeringMembership,
  EngineeringPartNode,
} from '../types/viewer.ts';
import { isCanonicalSystemId, SYSTEM_TAXONOMY } from './system-taxonomy.ts';
import { cleanAssemblyName, decorationOwner, plainNames } from './part-names.ts';

export interface ContractGroup {
  id: string;
  label: string;
}

export interface ContractPart extends EngineeringMembership {
  id: string;
  label?: string;
  group?: string;
  description?: string;
}

export interface ContractMotionStage {
  focusParts?: readonly string[];
  cameraDir?: [number, number, number];
  progress: number;
  label: string;
  note?: string;
}

export interface StudyContract {
  schema?: string;
  model?: string;
  scope?: string;
  reference?: string;
  groups?: ContractGroup[];
  parts?: ContractPart[];
  motions?: { id: string; label?: string; stages?: ContractMotionStage[]; display?: { focus?: string[]; visiblePartIds?: string[] } }[];
  systems?: {
    id?: string;
    label?: string;
    motionId: string;
    componentIds: string[];
    systemId?: string;
    revealGhostIds?: string[];
    fluidColors?: Record<string, string>;
    contextGhostIds?: string[];
    /** The view the motion opens in: see-through covers and a teaching cut the reader can change. */
    view?: {
      vizMode?: 'solid' | 'xray';
      /** `at` is the plane's coordinate along the axis, in the model's glTF units. */
      section: { axis: 'x' | 'y' | 'z'; at: number; inverted?: boolean };
      wholeIds?: string[];
    };
    description?: string;
  }[];
}

export interface ParsedIdentifier extends EngineeringMembership {
  partId: string;
  partLabel: string;
  subassemblyId: string;
  subassemblyLabel: string;
  systemId: string;
  systemLabel: string;
  partNumber?: string;
}

/** Runtime contracts are JSON, so validate even when the declared TS type is narrower. */
function membershipOf(part?: ContractPart): EngineeringMembership {
  if (!part) return {};
  const primarySystem = isCanonicalSystemId(part.primarySystem) ? part.primarySystem : undefined;
  const secondarySystems = Array.isArray(part.secondarySystems)
    ? [...new Set(part.secondarySystems.filter(
        id => isCanonicalSystemId(id) && id !== primarySystem))]
    : undefined;
  const installationGroup = part.installationGroup === SYSTEM_TAXONOMY.installationGroup.id
    ? part.installationGroup : undefined;
  return {
    ...(primarySystem ? { primarySystem } : {}),
    ...(secondarySystems?.length ? { secondarySystems } : {}),
    ...(installationGroup ? { installationGroup } : {}),
    ...(typeof part.role === 'string' && part.role.length ? { role: part.role } : {}),
    ...(typeof part.teardownLayer === 'number' && Number.isSafeInteger(part.teardownLayer)
       && part.teardownLayer >= 0 ? { teardownLayer: part.teardownLayer } : {}),
    ...(typeof part.variantNote === 'string' ? { variantNote: part.variantNote } : {}),
    ...(typeof part.interfaceNote === 'string' ? { interfaceNote: part.interfaceNote } : {}),
  };
}

const XCAF_PLACEHOLDER_RE = /^=>\[[0-9:]+\]$|^node_\d+$|^mesh_\d+$/i;
const CUTAWAY_SECTION_SUFFIX_RE = /_section_\d+$/i;
const PART_NUMBER_RE =
  /\b((?:LW|STD|AN|MS|NAS|PC303|C|S|A)-?[0-9A-Z]{2,}(?:-[0-9A-Z]+)*|\d{5,7}(?:-\d+)?)\b/;

export function isPlaceholderName(name: string | undefined | null): boolean {
  if (!name) return true;
  const trimmed = name.trim();
  return trimmed.length === 0 || XCAF_PLACEHOLDER_RE.test(trimmed);
}

/**
 * Strips cutaway section-face suffixes (e.g. `pc303_01_magneto_housing_1_section_2`)
 * so that cutaway red faces bind to the same engineering part boundary as their host solid.
 */
export function canonicalPartBoundaryId(rawId: string): string {
  return rawId.replace(CUTAWAY_SECTION_SUFFIX_RE, '');
}

export function humanizeIdentifier(raw: string): string {
  return raw
    .replace(/^pc303_\d+_/i, '')
    .replace(/__/g, ' · ')
    .replace(/_/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

export function extractPartNumber(raw: string): string | undefined {
  const normalized = raw.replace(/_/g, ' ');
  const match = normalized.match(PART_NUMBER_RE);
  return match ? match[1] : undefined;
}

/**
 * Maps a subassembly / raw part identifier into a high-level engineering system
 * when no explicit contract group is supplied.
 */
export function inferSystemFromName(subassemblyRaw: string, partRaw: string): { id: string; label: string } {
  const combined = `${subassemblyRaw} ${partRaw}`.replace(/_/g, ' ').toLowerCase();

  if (/\b(cowl|cowling|nose cap|firewall|landing light|camloc|louver)\b/.test(combined)) {
    return { id: 'cowling_airframe', label: 'Cowling & Firewall' };
  }
  if (/\b(baffle|oil cooler|intercylinder|blast tube)\b/.test(combined)) {
    return { id: 'cooling_baffles', label: 'Cooling Baffles & Oil Cooler' };
  }
  if (/\b(prop|propeller|spinner|blade|hub|bulkhead prop|crankshaft|ring gear|flywheel)\b/.test(combined)) {
    return { id: 'crankshaft_propeller', label: 'Crankshaft & Propeller' };
  }
  if (/\b(cylinder|cyl\s*[1-4]|piston|conrod|connecting rod|rocker|valve|pushrod|shroud|tappet|barrel|cast head)\b/.test(combined)) {
    return { id: 'cylinders_valvetrain', label: 'Cylinders, Pistons & Valvetrain' };
  }
  if (/\b(crankcase|camshaft|sump|oil pump|accessory housing|suction screen|oil filter|drain)\b/.test(combined)) {
    return { id: 'crankcase_lubrication', label: 'Crankcase, Camshaft & Lubrication' };
  }
  if (/\b(exhaust|muffler|riser|tailpipe|carb|airbox|induction|intake|servo|divider|injector|filter|scat|duct|cabin heat)\b/.test(combined)) {
    return { id: 'induction_exhaust', label: 'Induction, Fuel & Exhaust' };
  }
  if (/\b(magneto|ignition|spark|harness|lead|coil|breaker|distributor|rotor|impulse|pc303|slick|bendix)\b/.test(combined)) {
    return { id: 'ignition', label: 'Ignition System' };
  }
  if (/\b(starter|alternator|belt|pulley|battery|solenoid|governor|vacuum|mount|isolator|truss|plumbing|hose|cable)\b/.test(combined)) {
    return { id: 'accessories_mounts', label: 'Accessories, Mounts & Controls' };
  }

  return { id: 'general_assembly', label: 'General Assembly' };
}

/**
 * Pure parser turning a raw MEDIS glTF node/mesh identifier (and optional contract entry)
 * into a structured 3-level engineering hierarchy: System -> Subassembly -> Part.
 */
export function parseEngineeringIdentifier(
  rawName: string,
  contractPart?: ContractPart,
  contractGroups?: Map<string, ContractGroup>
): ParsedIdentifier {
  const partId = canonicalPartBoundaryId(rawName);
  let subassemblyRaw = 'General';
  let localPartRaw = partId;

  const sep = partId.includes('__') ? '__' : partId.includes(' · ') ? ' · ' : null;
  if (partId.includes('__')) {
    const idx = partId.indexOf('__');
    subassemblyRaw = partId.slice(0, idx);
    localPartRaw = partId.slice(idx + 2);
  } else if (partId.includes(' · ')) {
    const idx = partId.indexOf(' · ');
    subassemblyRaw = partId.slice(0, idx);
    localPartRaw = partId.slice(idx + 3);
  } else if (/^pc303_\d+_/i.test(partId)) {
    // Bendix S-20 PC-303 catalog naming: group by functional subassembly
    const lower = partId.toLowerCase();
    if (/housing|vent|cover|flange|gasket/.test(lower)) {
      subassemblyRaw = 'Housing_and_Covers';
    } else if (/coil|clamp|condenser|breaker|cam|point/.test(lower)) {
      subassemblyRaw = 'Primary_Ignition_and_Breaker';
    } else if (/magnet|rotor|bearing|shaft|impulse|woodruff|shim/.test(lower)) {
      subassemblyRaw = 'Rotating_Magnet_and_Drive';
    } else if (/distributor|gear|block|terminal|brush/.test(lower)) {
      subassemblyRaw = 'Distributor_Assembly';
    } else {
      subassemblyRaw = 'Magneto_Hardware';
    }
  } else if (/^(servo_|divider_|F_6_3A_|Crankcase_|LW-|STD-|78914|70484)/i.test(partId)) {
    if (partId.startsWith('servo_')) subassemblyRaw = 'Fuel_Servo';
    else if (partId.startsWith('divider_')) subassemblyRaw = 'Flow_Divider';
    else if (partId.startsWith('F_6_3A_')) subassemblyRaw = 'Propeller_Governor';
    else if (partId.startsWith('Crankcase_')) subassemblyRaw = 'Crankcase';
    else subassemblyRaw = 'Oil_Sump_and_Drain';
  }

  const subassemblyId = subassemblyRaw.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'general';
  // An assembly taken from the solid name ("PistonRod_Cyl4__...") reads in plain words ("Piston rod, cylinder 4").
  const subassemblyLabel = sep ? cleanAssemblyName(subassemblyRaw) : humanizeIdentifier(subassemblyRaw);

  let systemId: string;
  let systemLabel: string;
  const membership = membershipOf(contractPart);
  const canonical = SYSTEM_TAXONOMY.systems.find(system => system.id === membership.primarySystem);
  if (canonical) {
    systemId = canonical.id;
    systemLabel = canonical.label;
  } else if (membership.installationGroup) {
    const grouping = SYSTEM_TAXONOMY.installationGroup;
    systemId = grouping.id;
    systemLabel = grouping.label;
  } else if (contractPart?.group && contractGroups?.has(contractPart.group)) {
    const grp = contractGroups.get(contractPart.group)!;
    systemId = grp.id;
    systemLabel = grp.label;
  } else {
    const inferred = inferSystemFromName(subassemblyRaw, localPartRaw);
    systemId = inferred.id;
    systemLabel = inferred.label;
  }

  const partLabel = contractPart?.label ?? humanizeIdentifier(localPartRaw || partId);
  const partNumber = extractPartNumber(partId);

  return {
    partId,
    partLabel,
    subassemblyId: `${systemId}::${subassemblyId}`,
    subassemblyLabel,
    systemId,
    systemLabel,
    partNumber,
    ...membership,
  };
}

/**
 * Traverses a loaded Three.js scene graph and constructs an `EngineeringHierarchy`
 * preserving original engineering component identifiers, merging multi-primitive
 * and cutaway-face meshes into coherent part boundaries, and indexing 3 selection levels.
 */
export function buildEngineeringHierarchy(
  root: THREE.Object3D,
  contract?: StudyContract | null
): EngineeringHierarchy {
  const parts = new Map<string, EngineeringPartNode>();
  const subassemblies = new Map<string, EngineeringGroupNode>();
  const systems = new Map<string, EngineeringGroupNode>();
  const meshToPartId = new Map<THREE.Mesh, string>();

  const contractGroups = new Map<string, ContractGroup>();
  if (contract?.groups) {
    for (const g of contract.groups) {
      contractGroups.set(g.id, g);
    }
  }
  const contractParts = new Map<string, ContractPart>();
  const sanitizedParts = new Map<string, ContractPart | null>();
  if (contract?.parts) {
    for (const p of contract.parts) {
      contractParts.set(p.id, p);
      const sanitized = THREE.PropertyBinding.sanitizeNodeName(p.id);
      sanitizedParts.set(sanitized, sanitizedParts.has(sanitized) ? null : p);
    }
  }

  let anonymousCounter = 0;
  const contractLabels = new Map<string, string | undefined>();
  const sectionMeshes: Array<{ id: string; mesh: THREE.Mesh }> = [];

  root.traverse((obj) => {
    const mesh = obj as THREE.Mesh;
    if (!mesh.isMesh) return;
    // Flow arrows are motion helpers, not selectable engineering solids.
    if (mesh.userData?.motion_helper || mesh.parent?.userData?.motion_helper) return;

    // Resolve meaningful engineering identifier:
    // 1. When Three.js GLTFLoader splits a multi-primitive glTF mesh into a Group + child Meshes
    //    named `<meshName>_0`, `<meshName>_1`, ..., prefer the parent Group's engineering name.
    // 2. Fall back to parent non-placeholder name when a node carries an XCAF placeholder ID.
    let rawName = mesh.name;
    const parentName = mesh.parent && mesh.parent !== root ? mesh.parent.name : '';
    if (!isPlaceholderName(parentName)) {
      if (isPlaceholderName(rawName)) {
        rawName = parentName;
      } else if (
        rawName === parentName ||
        (rawName.startsWith(`${parentName}_`) && /^\d+$/.test(rawName.slice(parentName.length + 1)))
      ) {
        rawName = parentName;
      }
    }
    if (isPlaceholderName(rawName)) {
      if (mesh.userData && typeof mesh.userData.name === 'string' && !isPlaceholderName(mesh.userData.name)) {
        rawName = mesh.userData.name;
      } else {
        anonymousCounter += 1;
        rawName = `Part_${anonymousCounter}`;
      }
    }
    // 3. When a glTF node has an XCAF placeholder name (e.g. `=>[0:1:1:3]`) and a multi-primitive mesh,
    //    Three.js GLTFLoader creates a Group with children named `<meshName>_0`, `<meshName>_1`, ...
    if (
      mesh.parent &&
      mesh.parent !== root &&
      isPlaceholderName(mesh.parent.name) &&
      mesh.parent.children.length > 1 &&
      /_\d+$/.test(rawName)
    ) {
      rawName = rawName.replace(/_\d+$/, '');
    }
    // Also strip trailing multi-primitive suffix on standalone split names like `pc303_01_magneto_housing_1_section_2_14`
    rawName = rawName.replace(/(_section_\d+)_\d+$/i, '$1');

    const canonicalId = canonicalPartBoundaryId(rawName);
    const declaredId = mesh.userData?.cad_part_id ?? mesh.parent?.userData?.cad_part_id;
    const contractPart = (typeof declaredId === 'string' ? contractParts.get(declaredId) : undefined)
      ?? contractParts.get(rawName) ?? contractParts.get(canonicalId) ?? sanitizedParts.get(canonicalId) ?? undefined;
    // Red section surfaces belong to their solid, never a separately counted part.
    // Defer until all solids exist, including section primitives appearing first.
    if (CUTAWAY_SECTION_SUFFIX_RE.test(rawName)) {
      sectionMeshes.push({ id: canonicalId, mesh });
      return;
    }
    if (contractPart?.role === 'helper') return;
    const parsed = parseEngineeringIdentifier(rawName, contractPart, contractGroups);

    let partNode = parts.get(parsed.partId);
    if (!partNode) {
      partNode = {
        id: parsed.partId,
        label: parsed.partLabel,
        rawName,
        subassemblyId: parsed.subassemblyId,
        subassemblyLabel: parsed.subassemblyLabel,
        systemId: parsed.systemId,
        systemLabel: parsed.systemLabel,
        partNumber: parsed.partNumber,
        ...membershipOf(contractPart),
        description:
          contractPart?.description ??
          `${parsed.systemLabel} · ${parsed.subassemblyLabel}. Identifier: ${parsed.partId}.`,
        meshes: [],
        anchor: mesh,
      };
      parts.set(parsed.partId, partNode);
      contractLabels.set(parsed.partId, contractPart?.label);

      // Register in subassembly group.
      let sub = subassemblies.get(parsed.subassemblyId);
      if (!sub) {
        sub = {
          id: parsed.subassemblyId,
          label: parsed.subassemblyLabel,
          level: 'subassembly',
          parentSystemId: parsed.systemId,
          partIds: [],
        };
        subassemblies.set(parsed.subassemblyId, sub);
      }
      sub.partIds.push(parsed.partId);

      // Register in top-level system group.
      let sys = systems.get(parsed.systemId);
      if (!sys) {
        sys = {
          id: parsed.systemId,
          label: parsed.systemLabel,
          level: 'system',
          partIds: [],
        };
        systems.set(parsed.systemId, sys);
      }
      sys.partIds.push(parsed.partId);
    }

    partNode.meshes.push(mesh);
    meshToPartId.set(mesh, parsed.partId);
  });

  for (const { id, mesh } of sectionMeshes) {
    const host = parts.get(id);
    if (host) {
      host.meshes.push(mesh);
      meshToPartId.set(mesh, id);
    }
  }

  // A label print or logo on a part is picked as that part: tapping the print on a filter can names the can.
  for (const id of Array.from(parts.keys())) {
    const owner = decorationOwner(id, (other) => other !== id && parts.has(other));
    if (!owner) continue;
    const deco = parts.get(id)!;
    const host = parts.get(owner)!;
    for (const m of deco.meshes) {
      host.meshes.push(m);
      meshToPartId.set(m, owner);
    }
    parts.delete(id);
    for (const group of [subassemblies.get(deco.subassemblyId), systems.get(deco.systemId)]) {
      if (group) group.partIds = group.partIds.filter((p) => p !== id);
    }
  }
  for (const map of [subassemblies, systems]) {
    for (const [id, group] of map) if (group.partIds.length === 0) map.delete(id);
  }

  // Labels that are only the solid name spelt out become plain names with the part number on its own.
  const named = plainNames(
    Array.from(parts.values())
      .filter((p) => !/^pc303_/i.test(p.id))
      .map((p) => ({ id: p.id, assembly: p.subassemblyId, label: contractLabels.get(p.id) }))
  );
  for (const [id, { label, partNumber }] of named) {
    const part = parts.get(id)!;
    part.label = label;
    // The plain-name parser owns the part number of a renamed part, including "none": the id-wide guess
    // would read a model tag such as C172P as one.
    part.partNumber = partNumber;
  }

  // Preserve contract system order when available, then alphabetical for any extras.
  const orderedSystemIds: string[] = [];
  if (contract?.groups) {
    for (const g of contract.groups) {
      if (systems.has(g.id)) orderedSystemIds.push(g.id);
    }
  }
  for (const id of Array.from(systems.keys()).sort()) {
    if (!orderedSystemIds.includes(id)) orderedSystemIds.push(id);
  }

  return {
    parts,
    subassemblies,
    systems,
    meshToPartId,
    orderedSystemIds,
  };
}

/**
 * Resolves all engineering part IDs belonging to a clicked part at the active selection level.
 */
export function resolveSelectionTargetIds(
  hierarchy: EngineeringHierarchy,
  partId: string,
  level: 'part' | 'subassembly' | 'system'
): { targetId: string; targetLabel: string; partIds: string[] } | null {
  const part = hierarchy.parts.get(partId);
  if (!part) return null;

  if (level === 'part') {
    return { targetId: part.id, targetLabel: part.label, partIds: [part.id] };
  }
  if (level === 'subassembly') {
    const sub = hierarchy.subassemblies.get(part.subassemblyId);
    if (!sub) return { targetId: part.id, targetLabel: part.label, partIds: [part.id] };
    return { targetId: sub.id, targetLabel: sub.label, partIds: [...sub.partIds] };
  }
  const sys = hierarchy.systems.get(part.systemId);
  if (!sys) return { targetId: part.id, targetLabel: part.label, partIds: [part.id] };
  return { targetId: sys.id, targetLabel: sys.label, partIds: [...sys.partIds] };
}

/** Explorer projections never duplicate engineering part boundaries or invent metadata for legacy models. */
export function canonicalSystemPartIds(hierarchy: EngineeringHierarchy, systemId: string): string[] {
  if (systemId === SYSTEM_TAXONOMY.installationGroup.id) {
    return [...hierarchy.parts.values()].filter(part => part.installationGroup === systemId).map(part => part.id);
  }
  if (!isCanonicalSystemId(systemId)) return [];
  return [...hierarchy.parts.values()]
    .filter(part => part.primarySystem === systemId || part.secondarySystems?.includes(systemId))
    .map(part => part.id);
}

export function systemExplorerTiers(hierarchy: EngineeringHierarchy) {
  const entries = [...SYSTEM_TAXONOMY.systems, SYSTEM_TAXONOMY.installationGroup];
  return SYSTEM_TAXONOMY.tiers.map(tier => ({
    ...tier,
    groups: entries.filter(system => system.tier === tier.id).map(system => ({
      id: system.id, label: system.label, partIds: canonicalSystemPartIds(hierarchy, system.id),
    })),
  }));
}

export function teardownExplorerLayers(hierarchy: EngineeringHierarchy) {
  const layers = new Map<number, string[]>();
  for (const part of hierarchy.parts.values()) {
    if (part.teardownLayer === undefined) continue;
    const ids = layers.get(part.teardownLayer) ?? [];
    ids.push(part.id);
    layers.set(part.teardownLayer, ids);
  }
  return [...layers].sort(([a], [b]) => a - b).map(([layer, partIds]) => ({ layer, partIds }));
}

export function partsBeforeTeardownLayer(hierarchy: EngineeringHierarchy, layer: number): string[] {
  return teardownExplorerLayers(hierarchy).filter(group => group.layer < layer).flatMap(group => group.partIds);
}

export function isHardwarePart(part: EngineeringMembership | undefined): boolean {
  return part?.role === 'hardware' || part?.role === 'seal';
}

export function isSharedSystemInterface(part: EngineeringMembership, systemId: string): boolean {
  return isCanonicalSystemId(systemId) && part.primarySystem !== systemId &&
    Boolean(part.secondarySystems?.includes(systemId));
}
