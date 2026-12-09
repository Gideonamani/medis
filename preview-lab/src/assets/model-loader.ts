import * as THREE from 'three';
import { GLTFLoader, type GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import type { ModelAssetSource, ModelRegistry, PreviewModelEntry } from '../types/registry.ts';
import type { AssetVariant } from '../types/viewer.ts';
import type { StudyContract } from '../selection/hierarchy-resolver.ts';
import { readCachedBytes, writeCachedBytes } from './asset-cache.ts';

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
  fromCache: boolean;
  assetVariant: AssetVariant;
  assetSource: ModelAssetSource;
}

/**
 * Returns true when running on a touch/mobile device or narrow mobile viewport.
 */
export function isMobileViewportOrTouch(): boolean {
  if (typeof window === 'undefined') return false;
  const isTouch = 'ontouchstart' in window || navigator.maxTouchPoints > 0;
  return isTouch || window.innerWidth <= 820;
}

/**
 * Picks the recommended asset variant for the current device.
 * Touch/mobile devices default to Mobile Lite LOD when available.
 */
export function detectDefaultAssetVariant(entry: PreviewModelEntry): AssetVariant {
  if (entry.assetMobile && isMobileViewportOrTouch()) {
    return 'lite';
  }
  return 'hd';
}

export function selectModelAssetSource(
  entry: PreviewModelEntry,
  variant: AssetVariant
): { source: ModelAssetSource; resolvedVariant: AssetVariant } {
  if (variant === 'lite' && entry.assetMobile) {
    return { source: entry.assetMobile, resolvedVariant: 'lite' };
  }
  return { source: entry.asset, resolvedVariant: 'hd' };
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
): Promise<Uint8Array> {
  const response = await fetch(url, { signal, cache: 'force-cache' });
  if (!response.ok) {
    throw new Error(`Failed to fetch model asset (${response.status} ${response.statusText}): ${url}`);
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
    const batched = obj as THREE.BatchedMesh;
    if (batched.isBatchedMesh) {
      batched.dispose();
    }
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

async function loadContractWithCache(
  entry: PreviewModelEntry,
  registry: ModelRegistry,
  signal: AbortSignal
): Promise<StudyContract | null> {
  const contract = entry.contract;
  if (!contract) return null;

  const cached = await readCachedBytes(contract.sha256, contract.file, contract.bytes);
  if (cached) {
    try {
      return JSON.parse(new TextDecoder().decode(cached)) as StudyContract;
    } catch {
      // Fall through to network fetch if cached JSON is malformed.
    }
  }

  try {
    const url = resolveAssetUrl(contract.file, registry, contract.externalUrl);
    const res = await fetch(url, { signal, cache: 'force-cache' });
    if (!res.ok) return null;
    const raw = new Uint8Array(await res.arrayBuffer());
    void writeCachedBytes(contract.sha256, contract.file, raw, 'application/json');
    return JSON.parse(new TextDecoder().decode(raw)) as StudyContract;
  } catch {
    return null;
  }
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
    onProgress?: (progress: LoadProgress) => void,
    options?: { variant?: AssetVariant }
  ): Promise<LoadedModelBundle> {
    this.abortPending();
    const abort = new AbortController();
    this.activeAbort = abort;

    const requestedVariant = options?.variant ?? detectDefaultAssetVariant(entry);
    const { source: activeAsset, resolvedVariant } = selectModelAssetSource(entry, requestedVariant);

    const startTime = performance.now();
    const assetUrl = resolveAssetUrl(activeAsset.file, registry, activeAsset.externalUrl);

    onProgress?.({
      phase: 'downloading',
      loadedBytes: 0,
      totalBytes: activeAsset.transferBytes,
      percent: 4,
      message: `Checking device cache for ${entry.name} (${resolvedVariant === 'lite' ? 'Mobile Lite' : 'HD'})…`,
    });

    // Fetch optional study contract in parallel (non-fatal if absent, also SHA-256 cached).
    const contractPromise = loadContractWithCache(entry, registry, abort.signal);

    // 1. Check SHA-256 keyed CacheStorage first (0 bytes network transfer on repeat visits).
    let rawBytes = await readCachedBytes(activeAsset.sha256, activeAsset.file, activeAsset.transferBytes);
    let fromCache = rawBytes !== null;

    if (fromCache && rawBytes) {
      onProgress?.({
        phase: 'downloading',
        loadedBytes: rawBytes.byteLength,
        totalBytes: rawBytes.byteLength,
        percent: 75,
        message: `Loaded ${(rawBytes.byteLength / 1048576).toFixed(2)} MB from device cache (0 B network)…`,
      });
    } else {
      rawBytes = await fetchWithProgress(
        assetUrl,
        activeAsset.transferBytes,
        abort.signal,
        (loaded, total) => {
          const pct = total > 0 ? Math.min(75, Math.round((loaded / total) * 75)) : 25;
          onProgress?.({
            phase: 'downloading',
            loadedBytes: loaded,
            totalBytes: total,
            percent: pct,
            message: `Downloading ${resolvedVariant === 'lite' ? 'Lite ' : ''}${(loaded / 1048576).toFixed(1)} / ${(total / 1048576).toFixed(1)} MB…`,
          });
        }
      );
      fromCache = false;
      // Persist in CacheStorage keyed by immutable SHA-256 (fire-and-forget).
      void writeCachedBytes(
        activeAsset.sha256,
        activeAsset.file,
        rawBytes,
        activeAsset.encoding === 'gzip' ? 'application/gzip' : 'model/gltf-binary'
      );
    }

    if (abort.signal.aborted) {
      throw new DOMException('Model load aborted', 'AbortError');
    }

    onProgress?.({
      phase: 'decompressing',
      loadedBytes: rawBytes.byteLength,
      totalBytes: rawBytes.byteLength,
      percent: 82,
      message:
        activeAsset.encoding === 'gzip' || isGzipPayload(rawBytes)
          ? 'Decompressing gzip archive…'
          : 'Preparing GLB buffer…',
    });

    const glbBuffer = await maybeDecompressGzip(rawBytes);

    if (abort.signal.aborted) {
      throw new DOMException('Model load aborted', 'AbortError');
    }

    onProgress?.({
      phase: 'parsing',
      loadedBytes: rawBytes.byteLength,
      totalBytes: rawBytes.byteLength,
      percent: 90,
      message: 'Decoding Meshopt geometry and scene hierarchy…',
    });

    await MeshoptDecoder.ready;
    const [gltf, contract] = await Promise.all([
      new Promise<GLTF>((resolve, reject) => {
        this.loader.parse(glbBuffer, '', resolve, (err) => reject(err));
      }),
      contractPromise,
    ]);

    if (abort.signal.aborted) {
      disposeObject3D(gltf.scene);
      throw new DOMException('Model load aborted', 'AbortError');
    }

    // Ensure every mesh has valid bounding spheres & boxes for culling and fast raycasting.
    gltf.scene.traverse((obj) => {
      const mesh = obj as THREE.Mesh;
      if (mesh.isMesh && mesh.geometry) {
        mesh.geometry.computeBoundingSphere();
        mesh.geometry.computeBoundingBox();
      }
    });

    const loadTimeMs = Math.round(performance.now() - startTime);
    onProgress?.({
      phase: 'ready',
      loadedBytes: rawBytes.byteLength,
      totalBytes: rawBytes.byteLength,
      percent: 100,
      message: `Loaded in ${(loadTimeMs / 1000).toFixed(2)}s${fromCache ? ' (cached)' : ''}`,
    });

    if (this.activeAbort === abort) {
      this.activeAbort = null;
    }

    return {
      entry,
      gltf,
      contract,
      loadTimeMs,
      transferBytes: rawBytes.byteLength,
      decodedBytes: glbBuffer.byteLength,
      fromCache,
      assetVariant: resolvedVariant,
      assetSource: activeAsset,
    };
  }
}
