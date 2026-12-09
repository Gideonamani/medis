import type * as THREE from 'three';

export interface EngineeringPartNode {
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

export type QualityTier = 'eco' | 'balanced' | 'hd';

export type AssetVariant = 'lite' | 'hd';

export interface PerformanceDiagnostics {
  fileTransferBytes: number;
  fileDecodedBytes: number;
  loadTimeMs: number;
  fromCache: boolean;
  assetVariant: AssetVariant;
  meshCount: number;
  triangleCount: number;
  drawCalls: number;
  batchedBuckets: number;
  interactionCulledCount: number;
  interiorCulledCount: number;
  /** Active-interaction FPS (measured strictly across active frames, never diluted by idle sleep). */
  fps: number;
  /** Rolling active frame-to-frame interval in milliseconds. */
  frameTimeMs: number;
  /** Last frame CPU/WebGL render submit time in milliseconds. */
  renderTimeMs: number;
  isIdle: boolean;
  textureCount: number;
  geometryCount: number;
  estimatedGpuMb: number;
  pixelRatio: number;
  msaaEnabled: boolean;
  qualityTier: QualityTier;
  autoDowngraded: boolean;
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
