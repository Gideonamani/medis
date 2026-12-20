import * as THREE from 'three';
import { GLTFLoader, type GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import type { ModelRegistry, PreviewModelEntry } from '../types/registry.ts';
import { AssetHttpError } from './asset-error.ts';
import type { StudyContract } from '../selection/hierarchy-resolver.ts';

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

async function verifyModelBytes(bytes: Uint8Array<ArrayBuffer>, asset: PreviewModelEntry['asset']): Promise<void> {
  // HTTP Content-Encoding can transparently unwrap a .gz file before fetch returns it.
  const decoded = asset.encoding === 'gzip' && !isGzipPayload(bytes);
  const expected = decoded ? asset.decodedSha256 : asset.sha256;
  if (!expected) throw new Error('Missing decoded SHA-256 for ' + asset.file);
  if (!globalThis.crypto?.subtle) throw new Error('Model verification requires HTTPS or localhost.');
  const digest = await crypto.subtle.digest('SHA-256', bytes);
  const actual = Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, '0')).join('');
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

    const rawBytes = await fetchWithProgress(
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

    if (abort.signal.aborted) {
      throw new DOMException('Model load aborted', 'AbortError');
    }

    onProgress?.({
      phase: 'decompressing',
      loadedBytes: rawBytes.byteLength,
      totalBytes: rawBytes.byteLength,
      percent: 82,
      message:
        entry.asset.encoding === 'gzip' || isGzipPayload(rawBytes)
          ? 'Decompressing gzip archive…'
          : 'Preparing GLB buffer…',
    });

    await verifyModelBytes(rawBytes, entry.asset);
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
      loadedBytes: rawBytes.byteLength,
      totalBytes: rawBytes.byteLength,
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
      transferBytes: rawBytes.byteLength,
      decodedBytes: glbBuffer.byteLength,
    };
  }
}
