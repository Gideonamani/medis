import type * as THREE from 'three';
import type { CanonicalSystemId, InstallationGroupId } from '../selection/system-taxonomy.ts';

/** Optional additive metadata; legacy group IDs are not canonical systems. */
export interface EngineeringMembership {
  primarySystem?: CanonicalSystemId;
  secondarySystems?: CanonicalSystemId[];
  installationGroup?: InstallationGroupId;
  role?: string;
  teardownLayer?: number;
  variantNote?: string;
  interfaceNote?: string;
}

export interface EngineeringPartNode extends EngineeringMembership {
  /** Stable engineering identifier (preserved from glTF node/mesh name). */
  id: string;
  /** Clean display label for UI. */
  label: string;
  /** Original raw identifier from the GLB. */
  rawName: string;
  /** Parent subassembly ID. */
  subassemblyId: string;
  subassemblyLabel: string;
  /** Top-level engineering system ID. */
  systemId: string;
  systemLabel: string;
  /** Optional part number parsed from identifier or contract. */
  partNumber?: string;
  /** Optional metadata description from contract or inferred group. */
  description?: string;
  /** All Three.js meshes that belong to this engineering part boundary (including cutaway faces). */
  meshes: THREE.Mesh[];
  /** Primary Three.js Object3D anchor for bounds/focus. */
  anchor: THREE.Object3D;
}

export interface EngineeringGroupNode {
  id: string;
  label: string;
  level: 'subassembly' | 'system';
  parentSystemId?: string;
  partIds: string[];
}

export interface EngineeringHierarchy {
  parts: Map<string, EngineeringPartNode>;
  subassemblies: Map<string, EngineeringGroupNode>;
  systems: Map<string, EngineeringGroupNode>;
  meshToPartId: Map<THREE.Mesh, string>;
  orderedSystemIds: string[];
}

export interface PerformanceDiagnostics {
  fileTransferBytes: number;
  fileDecodedBytes: number;
  loadTimeMs: number;
  meshCount: number;
  triangleCount: number;
  drawCalls: number;
  fps: number;
  textureCount: number;
  geometryCount: number;
  estimatedGpuMb: number;
  pixelRatio: number;
  qualityTier: 'high' | 'balanced' | 'mobile-eco';
}

export type PresetViewId =
  | 'iso'
  | 'front'
  | 'rear'
  | 'top'
  | 'bottom'
  | 'port'
  | 'starboard';

export type FeedbackCategory =
  | 'Geometry inaccuracies'
  | 'Missing components'
  | 'Incorrect component positioning'
  | 'Incorrect pipe or cable routing'
  | 'Missing technical information'
  | 'Visualisation ideas'
  | 'Animation ideas'
  | 'Proposed design improvements';
