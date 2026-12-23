import * as THREE from 'three';
import { GLTFLoader, type GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import type { ModelRegistry, PreviewModelEntry } from '../types/registry.ts';
import { AssetHttpError } from './asset-error.ts';
import type { StudyContract } from '../selection/hierarchy-resolver.ts';
import { applyFamilyVariant, variantOf, type FamilyVariantManifest } from './family-variant.ts';

export interface LoadProgress {
  phase: 'downloading' | 'decompressing' | 'parsing' | 'ready';
  loadedBytes: number;
  totalBytes: number;
  percent: number;
  message: string;
}

export interface LoadedModelBundle {
  entry: PreviewModelEntry;
  gltf: GLTF;
  contract: StudyContract | null;
  loadTimeMs: number;
  transferBytes: number;
  decodedBytes: number;
}

/**
 * Resolves the runtime URL for a model or contract file.
 * Supports configurable `assetBaseUrl` (e.g., `./assets/models/` for Pages artifacts
 * or an external Cloudflare R2 bucket URL) and per-asset `externalUrl` overrides.
 */
export function resolveAssetUrl(
  file: string,
  registry: ModelRegistry,
  externalUrl?: string
): string {
  if (externalUrl && /^https?:\/\//i.test(externalUrl)) {
    return externalUrl;
  }
  const base = registry.assetBaseUrl.endsWith('/')
    ? registry.assetBaseUrl
    : `${registry.assetBaseUrl}/`;
  return `${base}${encodeURIComponent(file)}`;
}

async function fetchWithProgress(
  url: string,
  expectedBytes: number,
  signal: AbortSignal,
  onProgress?: (loaded: number, total: number) => void
): Promise<Uint8Array<ArrayBuffer>> {
  const response = await fetch(url, { signal, cache: 'no-cache' });
  if (!response.ok) {
    throw new AssetHttpError(response.status, response.statusText, url);
  }

  const contentLengthHeader = response.headers.get('content-length');
  const total = contentLengthHeader ? Number(contentLengthHeader) : expectedBytes;

  if (!response.body) {
    const buf = new Uint8Array(await response.arrayBuffer());
    onProgress?.(buf.byteLength, Math.max(total, buf.byteLength));
    return buf;
  }

  const reader = response.body.getReader();
  const chunks: Uint8Array[] = [];
  let loaded = 0;

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    if (value) {
      chunks.push(value);
      loaded += value.byteLength;
      onProgress?.(loaded, Math.max(total, loaded));
    }
  }

  const combined = new Uint8Array(loaded);
  let offset = 0;
  for (const chunk of chunks) {
    combined.set(chunk, offset);
    offset += chunk.byteLength;
  }
  return combined;
}

function isGzipPayload(bytes: Uint8Array): boolean {
  return bytes.length >= 2 && bytes[0] === 0x1f && bytes[1] === 0x8b;
}

async function sha256Hex(bytes: Uint8Array<ArrayBuffer>): Promise<string> {
  if (!globalThis.crypto?.subtle) throw new Error('Model verification requires HTTPS or localhost.');
  const digest = await crypto.subtle.digest('SHA-256', bytes);
  return Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, '0')).join('');
}

async function verifyModelBytes(bytes: Uint8Array<ArrayBuffer>, asset: PreviewModelEntry['asset']): Promise<void> {
  // HTTP Content-Encoding can transparently unwrap a .gz file before fetch returns it.
  const decoded = asset.encoding === 'gzip' && !isGzipPayload(bytes);
  const expected = decoded ? asset.decodedSha256 : asset.sha256;
  if (!expected) throw new Error('Missing decoded SHA-256 for ' + asset.file);
  const actual = await sha256Hex(bytes);
  if (actual !== expected.toLowerCase()) {
    throw new Error('Model SHA-256 mismatch for ' + asset.file + '. Reload to get the latest revision.');
  }
}

async function maybeDecompressGzip(bytes: Uint8Array): Promise<ArrayBuffer> {
  if (!isGzipPayload(bytes)) {
    return bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength) as ArrayBuffer;
  }
  if (typeof DecompressionStream === 'undefined') {
    throw new Error(
      'This browser does not support DecompressionStream for .glb.gz decompression. Please use a modern Chromium, Safari, or Firefox browser.'
    );
  }
  const stream = new Blob([bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength) as ArrayBuffer])
    .stream()
    .pipeThrough(new DecompressionStream('gzip'));
  return new Response(stream).arrayBuffer();
}

/**
 * Thoroughly releases GPU geometries, materials, and textures for a previously loaded model
 * so switching models on mobile devices never leaks WebGL memory.
 */
export function disposeObject3D(root: THREE.Object3D): void {
  const geometries = new Set<THREE.BufferGeometry>();
  const materials = new Set<THREE.Material>();
  const textures = new Set<THREE.Texture>();

  root.traverse((obj) => {
    const mesh = obj as THREE.Mesh;
    if (!mesh.isMesh) return;
    if (mesh.geometry) geometries.add(mesh.geometry);
    const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
    for (const mat of mats) {
      if (!mat) continue;
      materials.add(mat);
      for (const value of Object.values(mat)) {
        if (value && typeof value === 'object' && (value as THREE.Texture).isTexture) {
          textures.add(value as THREE.Texture);
        }
      }
    }
  });

  for (const tex of textures) tex.dispose();
  for (const mat of materials) mat.dispose();
  for (const geo of geometries) geo.dispose();
}

/** The engine's recipe from its family library manifest, after checking the manifest's hash. */
async function fetchFamilyVariant(entry: PreviewModelEntry, registry: ModelRegistry, signal: AbortSignal): Promise<FamilyVariantManifest | null> {
  const family = entry.familyVariant;
  if (!family) return null;
  const url = resolveAssetUrl(family.manifest.file, registry, family.manifest.externalUrl);
  const response = await fetch(url, { signal, cache: 'no-cache' });
  if (!response.ok) throw new AssetHttpError(response.status, response.statusText, url);
  const bytes = new Uint8Array(await response.arrayBuffer());
  if ((await sha256Hex(bytes)) !== family.manifest.sha256.toLowerCase()) {
    throw new Error('Family library manifest SHA-256 mismatch for ' + family.manifest.file + '. Reload to get the latest revision.');
  }
  return variantOf(JSON.parse(new TextDecoder().decode(bytes)), family.key);
}

/**
 * The last family library downloaded, unpacked, kept for every viewer: the engines of one family share one GLB, so
 * opening another of them parses the library again without downloading it. One slot on purpose, to keep phone memory
 * low while there is one library; with a second family library, moving between families downloads again (make this
 * a small keyed cache then).
 */
let familyLibrary: { sha256: string; glb: ArrayBuffer; transferBytes: number } | null = null;

/** Whether this model's file is already downloaded, so opening it costs no data. */
export function isDownloaded(entry: PreviewModelEntry): boolean {
  return Boolean(entry.familyVariant) && familyLibrary?.sha256 === entry.asset.sha256;
}

/** Bytes still to download to open this model: none when its family library is already here. */
export function downloadBytes(entry: PreviewModelEntry): number {
  return isDownloaded(entry) ? 0 : entry.asset.transferBytes;
}

export class ModelAssetLoader {
  private readonly loader: GLTFLoader;
  private activeAbort: AbortController | null = null;

  constructor() {
    this.loader = new GLTFLoader();
    this.loader.setMeshoptDecoder(MeshoptDecoder);
  }

  abortPending(): void {
    if (this.activeAbort) {
      this.activeAbort.abort();
      this.activeAbort = null;
    }
  }

  async loadModel(
    entry: PreviewModelEntry,
    registry: ModelRegistry,
    onProgress?: (progress: LoadProgress) => void
  ): Promise<LoadedModelBundle> {
    this.abortPending();
    const abort = new AbortController();
    this.activeAbort = abort;

    const startTime = performance.now();
    const assetUrl = resolveAssetUrl(entry.asset.file, registry, entry.asset.externalUrl);

    onProgress?.({
      phase: 'downloading',
      loadedBytes: 0,
      totalBytes: entry.asset.transferBytes,
      percent: 0,
      message: `Downloading ${entry.name}…`,
    });

    // Fetch optional study contract in parallel (non-fatal if absent).
    const contractPromise: Promise<StudyContract | null> = entry.contract
      ? fetch(resolveAssetUrl(entry.contract.file, registry, entry.contract.externalUrl), {
          signal: abort.signal,
          cache: 'no-cache',
        })
          .then((res) => (res.ok ? (res.json() as Promise<StudyContract>) : null))
          .catch(() => null)
      : Promise.resolve(null);

    const variantPromise = fetchFamilyVariant(entry, registry, abort.signal);
    variantPromise.catch(() => undefined); // its error is raised below, with the model's
    const cached = isDownloaded(entry) ? familyLibrary : null;
    const rawBytes = cached ? new Uint8Array(0) : await fetchWithProgress(
      assetUrl,
      entry.asset.transferBytes,
      abort.signal,
      (loaded, total) => {
        const pct = total > 0 ? Math.min(75, Math.round((loaded / total) * 75)) : 25;
        onProgress?.({
          phase: 'downloading',
          loadedBytes: loaded,
          totalBytes: total,
          percent: pct,
          message: `Downloading ${(loaded / 1048576).toFixed(1)} / ${(total / 1048576).toFixed(1)} MB…`,
        });
      }
    );

    const transferBytes = cached ? cached.transferBytes : rawBytes.byteLength;
    if (abort.signal.aborted) {
      throw new DOMException('Model load aborted', 'AbortError');
    }

    onProgress?.({
      phase: 'decompressing',
      loadedBytes: transferBytes,
      totalBytes: transferBytes,
      percent: 82,
      message:
        cached
          ? 'Reusing the family part library already downloaded…'
          : entry.asset.encoding === 'gzip' || isGzipPayload(rawBytes)
          ? 'Decompressing gzip archive…'
          : 'Preparing GLB buffer…',
    });

    let glbBuffer: ArrayBuffer;
    if (cached) {
      glbBuffer = cached.glb;
    } else {
      await verifyModelBytes(rawBytes, entry.asset);
      glbBuffer = await maybeDecompressGzip(rawBytes);
      if (entry.familyVariant) familyLibrary = { sha256: entry.asset.sha256, glb: glbBuffer, transferBytes: transferBytes };
    }

    if (abort.signal.aborted) {
      throw new DOMException('Model load aborted', 'AbortError');
    }

    onProgress?.({
      phase: 'parsing',
      loadedBytes: transferBytes,
      totalBytes: transferBytes,
      percent: 90,
      message: 'Decoding Meshopt geometry and scene hierarchy…',
    });

    await MeshoptDecoder.ready;
    const [gltf, contract, variant] = await Promise.all([
      new Promise<GLTF>((resolve, reject) => {
        this.loader.parse(glbBuffer, '', resolve, (err) => reject(err));
      }),
      contractPromise,
      variantPromise,
    ]);
    if (variant) applyFamilyVariant(gltf, variant);

    if (abort.signal.aborted) {
      disposeObject3D(gltf.scene);
      throw new DOMException('Model load aborted', 'AbortError');
    }

    // Ensure every mesh has clean double-sided cutaway safety and valid bounding spheres.
    gltf.scene.traverse((obj) => {
      const mesh = obj as THREE.Mesh;
      if (mesh.isMesh && mesh.geometry) {
        mesh.geometry.computeBoundingSphere();
      }
    });

    const loadTimeMs = Math.round(performance.now() - startTime);
    onProgress?.({
      phase: 'ready',
      loadedBytes: transferBytes,
      totalBytes: transferBytes,
      percent: 100,
      message: `Loaded in ${(loadTimeMs / 1000).toFixed(2)}s`,
    });

    if (this.activeAbort === abort) {
      this.activeAbort = null;
    }

    return {
      entry,
      gltf,
      contract,
      loadTimeMs,
      transferBytes: transferBytes,
      decodedBytes: glbBuffer.byteLength,
    };
  }
}
