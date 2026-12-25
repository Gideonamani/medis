import * as THREE from 'three';
import { GLTFLoader, type GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import type { ModelRegistry, PreviewModelEntry } from '../types/registry.ts';
import { AssetHttpError } from './asset-error.ts';
import type { StudyContract } from '../selection/hierarchy-resolver.ts';
import { applyFamilyVariant, mergeFamilyParts, variantOf, type FamilyVariantManifest } from './family-variant.ts';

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

/** The engine's recipe from its family library manifest, after checking the manifest's hash. A split library
 * (one with a base) needs no recipe: the engine's own file already holds its parts under their own names. */
async function fetchFamilyVariant(entry: PreviewModelEntry, registry: ModelRegistry, signal: AbortSignal): Promise<FamilyVariantManifest | null> {
  const family = entry.familyVariant;
  if (!family || family.base) return null;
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

/** Whether this model's file is already downloaded, so opening it costs no data. A split library's engine always
 * downloads its own file; only its base can already be here. */
export function isDownloaded(entry: PreviewModelEntry): boolean {
  return Boolean(entry.familyVariant) && !entry.familyVariant?.base && familyLibrary?.sha256 === entry.asset.sha256;
}

/** Whether this engine's family base is already downloaded. */
function baseDownloaded(entry: PreviewModelEntry): boolean {
  const base = entry.familyVariant?.base;
  return Boolean(base) && familyLibrary?.sha256 === base?.sha256;
}

/** Bytes a model takes to download from nothing: its file, and its family base where it has one. */
export function modelBytes(entry: PreviewModelEntry): number {
  return entry.asset.transferBytes + (entry.familyVariant?.base?.transferBytes ?? 0);
}

/** Bytes still to download to open this model: none when its family library is already here, and only the engine's
 * own file when its family base is. */
export function downloadBytes(entry: PreviewModelEntry): number {
  if (isDownloaded(entry)) return 0;
  return entry.asset.transferBytes + (baseDownloaded(entry) ? 0 : (entry.familyVariant?.base?.transferBytes ?? 0));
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
      totalBytes: downloadBytes(entry),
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
    // A split family library: the base every engine shares (kept once downloaded) and this engine's own file.
    const base = entry.familyVariant?.base;
    const cachedBase = base && baseDownloaded(entry) ? familyLibrary : null;
    const baseToFetch = base && !cachedBase ? base : null;
    const total = (cached ? 0 : entry.asset.transferBytes) + (baseToFetch?.transferBytes ?? 0);
    let before = 0;
    const report = (loaded: number) => {
      const done = before + loaded;
      const pct = total > 0 ? Math.min(75, Math.round((done / total) * 75)) : 25;
      onProgress?.({
        phase: 'downloading',
        loadedBytes: done,
        totalBytes: total,
        percent: pct,
        message: `Downloading ${(done / 1048576).toFixed(1)} / ${(total / 1048576).toFixed(1)} MB…`,
      });
    };
    let baseBuffer: ArrayBuffer | null = cachedBase ? cachedBase.glb : null;
    let baseTransfer = 0;
    if (baseToFetch) {
      const baseRaw = await fetchWithProgress(
        resolveAssetUrl(baseToFetch.file, registry, baseToFetch.externalUrl), baseToFetch.transferBytes, abort.signal,
        (loaded) => report(loaded));
      if (abort.signal.aborted) throw new DOMException('Model load aborted', 'AbortError');
      await verifyModelBytes(baseRaw, baseToFetch);
      baseBuffer = await maybeDecompressGzip(baseRaw);
      baseTransfer = baseRaw.byteLength;
      familyLibrary = { sha256: baseToFetch.sha256, glb: baseBuffer, transferBytes: baseTransfer };
      before = baseTransfer;
    }
    const rawBytes = cached ? new Uint8Array(0) : await fetchWithProgress(
      assetUrl,
      entry.asset.transferBytes,
      abort.signal,
      (loaded) => report(loaded)
    );

    const transferBytes = cached ? cached.transferBytes : rawBytes.byteLength + baseTransfer;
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
      if (entry.familyVariant && !base) familyLibrary = { sha256: entry.asset.sha256, glb: glbBuffer, transferBytes: transferBytes };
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
    const parse = (buffer: ArrayBuffer) => new Promise<GLTF>((resolve, reject) => {
      this.loader.parse(buffer, '', resolve, (err) => reject(err));
    });
    const [own, baseGltf, contract, variant] = await Promise.all([
      parse(glbBuffer),
      baseBuffer ? parse(baseBuffer) : Promise.resolve(null),
      contractPromise,
      variantPromise,
    ]);
    let gltf = own;
    if (baseGltf) {
      mergeFamilyParts(baseGltf, own);
      gltf = baseGltf;
    }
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
      decodedBytes: glbBuffer.byteLength + (baseBuffer?.byteLength ?? 0),
    };
  }
}
