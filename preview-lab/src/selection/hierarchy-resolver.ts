import type * as THREE from 'three';
import type {
  EngineeringGroupNode,
  EngineeringHierarchy,
  EngineeringPartNode,
} from '../types/viewer.ts';

export interface ContractGroup {
  id: string;
  label: string;
}

export interface ContractPart {
  id: string;
  label?: string;
  group?: string;
  description?: string;
}

export interface StudyContract {
  schema?: string;
  model?: string;
  scope?: string;
  reference?: string;
  groups?: ContractGroup[];
  parts?: ContractPart[];
}

export interface ParsedIdentifier {
  partId: string;
  partLabel: string;
  subassemblyId: string;
  subassemblyLabel: string;
  systemId: string;
  systemLabel: string;
  partNumber?: string;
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

  if (partId.includes('__')) {
    const idx = partId.indexOf('__');
    subassemblyRaw = partId.slice(0, idx);
    localPartRaw = partId.slice(idx + 2);
  } else if (/[\s_]+·[\s_]+/.test(partId)) {
    const m = partId.match(/^(.*?)[\s_]+·[\s_]+(.*)$/);
    if (m) {
      subassemblyRaw = m[1];
      localPartRaw = m[2];
    }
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
  } else if (/^(31C-15_Carb_|66224_Carburetor|10-5217_)/i.test(partId)) {
    subassemblyRaw = 'Carburetor_MA_4SPA';
  } else if (/^(69603_intake_|D2J_induction_pipe_|73346_intake_)/i.test(partId)) {
    subassemblyRaw = 'Induction_Pipes';
  } else if (/^Slick_4251_left_/i.test(partId)) {
    subassemblyRaw = 'Left_Magneto_Slick_4251';
  } else if (/^Slick_4251_right_/i.test(partId)) {
    subassemblyRaw = 'Right_Magneto_Slick_4251';
  } else if (/^C172P_(?:28V_)?alternator_/i.test(partId)) {
    subassemblyRaw = 'Alternator_and_Drive';
  } else if (/^MZ_6222_/i.test(partId)) {
    subassemblyRaw = 'Starter_MZ_6222';
  } else if (/^75736_Oil_/i.test(partId)) {
    subassemblyRaw = 'Oil_Filler_and_Dipstick';
  } else if (/^(?:engine_)?oil_filter_/i.test(partId)) {
    subassemblyRaw = 'Oil_Filter_Assembly';
  } else if (/^breather_/i.test(partId)) {
    subassemblyRaw = 'Crankcase_Breather';
  } else if (/^(?:68759|68760|68761)_oil_drain_tube_/i.test(partId)) {
    subassemblyRaw = 'Oil_Drain_Tubes';
  } else if (/^(?:Harness_|Support_[RL]_(?:top|lower)_)/i.test(partId)) {
    subassemblyRaw = 'Ignition_Harness';
  } else if (/^crankshaft_/i.test(partId)) {
    subassemblyRaw = 'Crankshaft';
  } else if (/^cyl-([1-4])-/i.test(partId)) {
    const cylMatch = partId.match(/^cyl-([1-4])-/i);
    subassemblyRaw = `Cylinder_${cylMatch![1]}`;
  }

  const subassemblyId = subassemblyRaw.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'general';
  const subassemblyLabel = humanizeIdentifier(subassemblyRaw);

  let systemId: string;
  let systemLabel: string;
  if (contractPart?.group && contractGroups?.has(contractPart.group)) {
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
  if (contract?.parts) {
    for (const p of contract.parts) {
      contractParts.set(p.id, p);
    }
  }

  let anonymousCounter = 0;

  root.traverse((obj) => {
    const mesh = obj as THREE.Mesh;
    if (!mesh.isMesh) return;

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
    const contractPart = contractParts.get(rawName) ?? contractParts.get(canonicalId);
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
        description:
          contractPart?.description ??
          `${parsed.systemLabel} · ${parsed.subassemblyLabel}. Identifier: ${parsed.partId}.`,
        meshes: [],
        anchor: mesh,
      };
      parts.set(parsed.partId, partNode);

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
