export type DevelopmentStatus =
  | 'Experimental'
  | 'Under Review'
  | 'Validated'
  | 'Released';

export type ModelCategory =
  | 'Powerplant Installation'
  | 'Piston Engine'
  | 'Subassembly'
  | 'Accessory Component';

export type EvidenceTier =
  | 'documented'
  | 'derived'
  | 'measured'
  | 'reconstructed'
  | 'illustrative';

export interface AnimationClipInfo {
  name: string;
  role: 'operating' | 'exploded' | 'reassembly' | 'other';
  durationSec: number;
  channels?: number;
  reverseOf?: string;
}

export interface ModelAssetSource {
  /** Filename served relative to the resolved asset base URL (e.g. "assets/models/<file>"). */
  file: string;
  /** Optional gzip-compressed transfer size in bytes. */
  transferBytes: number;
  /** Uncompressed GLB size in bytes. */
  decodedBytes: number;
  /** SHA-256 of the distributed file (transfer file). */
  sha256: string;
  /** SHA-256 of the decoded GLB payload. */
  decodedSha256?: string;
  /** Encoding of `file`. */
  encoding: 'gzip' | 'identity';
  /** Primary GitHub Release download URL used at build time (or configurable CDN). */
  releaseUrl?: string;
  /** Verified Google Drive file ID used as reproducible archive/fallback source. */
  driveId?: string;
  /** Optional custom external URL (e.g., future Cloudflare R2 object URL). */
  externalUrl?: string;
}

export interface ContractAssetSource {
  file: string;
  bytes: number;
  sha256: string;
  releaseUrl?: string;
  driveId?: string;
  externalUrl?: string;
}

export interface ThumbnailAssetSource {
  file: string;
  bytes: number;
  sha256: string;
  /** Google Drive copy. A thumbnail baked by the bake workflow has only its release copy until archived. */
  driveId?: string;
  releaseUrl?: string;
  externalUrl?: string;
}

/**
 * An engine drawn from its family's shared part library (scripts/family_library.py): `asset` is the library GLB,
 * shared by every engine of the family, and the manifest says which of its parts and clips make up this one.
 */
export interface FamilyVariantSource {
  /** This engine's key in the manifest's `variants`. */
  key: string;
  /** The library manifest: `medis.family-library/v1` (one shared file, a recipe per engine) or `v2` (a base file). */
  manifest: ContractAssetSource;
  /**
   * The library's base, which every engine of the family shares (`medis.family-library/v2`). With a base, the
   * entry's own asset holds only this engine's other parts and its clips; the two files are drawn together.
   */
  base?: ModelAssetSource;
}

export interface ArchiveDownloadEntry {
  revision: string;
  label: string;
  format: 'GLB.gz' | 'GLB' | 'STEP' | 'Contract JSON' | 'Drive Folder';
  bytes?: number;
  sha256?: string;
  /** Google Drive copy, when archived there. `url` is always the download link. */
  driveId?: string;
  url: string;
  publicAccess: boolean;
  note?: string;
}

export interface ModelMetrics {
  nodeCount: number;
  meshCount: number;
  triangleCount: number;
  materialCount: number;
  textureCount: number;
  partsCount: number;
}

export interface CompletenessStatus {
  operating: 'present' | 'missing' | 'waived';
  exploded: 'present' | 'missing' | 'waived';
  reassembly: 'present' | 'reverse' | 'missing' | 'waived';
  complete: boolean;
}

export interface PreviewModelEntry {
  id: string;
  name: string;
  designation: string;
  category: ModelCategory;
  revision: string;
  /** Full hash of the commit the published files were baked from (scripts/bake_preview_model.py). */
  sourceCommit?: string;
  status: DevelopmentStatus;
  evidenceTier: EvidenceTier;
  lastUpdated: string;
  summary: string;
  engineeringScope: string;
  disclaimer: string;
  thumbnail: string;
  thumbnailAsset?: ThumbnailAssetSource;
  featured?: boolean;
  /** Relative path to source module / dossier in Gideonamani/medis. */
  sourcePath: string;
  /** Optional GitHub issue numbers tracking active work on this model. */
  trackingIssues?: number[];
  /** Optional release target in 4212PistonEngine. */
  productionTarget?: string;
  asset: ModelAssetSource;
  contract?: ContractAssetSource;
  /** Set when `asset` is a family part library that this engine shares with others. */
  familyVariant?: FamilyVariantSource;
  /** Keys that stay the same while the model looks the same, for its pictures (scripts/carry-looks.mjs). */
  look?: { files: string; model: string; clips?: Record<string, string>; figures?: Record<string, string> };
  /** Previous revisions and Google Drive download archives for students/reviewers. */
  archives?: ArchiveDownloadEntry[];
  metrics: ModelMetrics;
  animations: AnimationClipInfo[];
  completeness: CompletenessStatus;
  /** Default camera preset framing overrides (optional). */
  defaultView?: {
    azimuthDeg?: number;
    elevationDeg?: number;
    distanceScale?: number;
  };
}

export interface ModelRegistry {
  schema: 'medis.preview-registry/v1';
  generatedAt: string;
  repository: string;
  releaseTag: string;
  /** Configurable base URL for runtime GLB loading (defaults to "./assets/models/" for Pages artifact delivery; swap to R2 URL when migrating). */
  assetBaseUrl: string;
  productionPlatform: {
    name: string;
    repository: string;
    url: string;
  };
  models: PreviewModelEntry[];
}
