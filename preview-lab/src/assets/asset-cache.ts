/**
 * Persistent browser CacheStorage layer keyed by immutable asset SHA-256.
 *
 * Ensures repeat visits on metered or slow student mobile networks transfer
 * 0 bytes over the network and load straight from local persistent cache.
 * Stale revisions for the same filename are evicted automatically on write.
 */

export const ASSET_CACHE_NAME = 'medis-preview-lab-assets-v1';

export function buildAssetCacheKey(sha256: string, file: string): string {
  const safeHash = sha256.trim().toLowerCase();
  const safeFile = encodeURIComponent(file);
  return `https://medis-preview-lab.cache/v1/${safeHash}/${safeFile}`;
}

function getCacheStorage(): CacheStorage | null {
  if (typeof globalThis === 'undefined') return null;
  const c = (globalThis as { caches?: CacheStorage }).caches;
  return c && typeof c.open === 'function' ? c : null;
}

export async function readCachedBytes(
  sha256: string | undefined,
  file: string,
  expectedBytes?: number
): Promise<Uint8Array | null> {
  if (!sha256) return null;
  const storage = getCacheStorage();
  if (!storage) return null;

  try {
    const cache = await storage.open(ASSET_CACHE_NAME);
    const key = buildAssetCacheKey(sha256, file);
    const match = await cache.match(key);
    if (!match) return null;
    const buf = new Uint8Array(await match.arrayBuffer());
    if (expectedBytes && expectedBytes > 0 && buf.byteLength !== expectedBytes) {
      await cache.delete(key);
      return null;
    }
    return buf;
  } catch {
    return null;
  }
}

export async function writeCachedBytes(
  sha256: string | undefined,
  file: string,
  bytes: Uint8Array,
  contentType = 'application/octet-stream'
): Promise<boolean> {
  if (!sha256 || bytes.byteLength === 0) return false;
  const storage = getCacheStorage();
  if (!storage) return false;

  try {
    const cache = await storage.open(ASSET_CACHE_NAME);
    const key = buildAssetCacheKey(sha256, file);
    const suffix = `/${encodeURIComponent(file)}`;

    // Evict older SHA-256 revisions of the same filename so mobile storage stays lean.
    const existingKeys = await cache.keys();
    await Promise.all(
      existingKeys
        .filter((req) => req.url.endsWith(suffix) && req.url !== key)
        .map((req) => cache.delete(req))
    );

    const copy = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength) as ArrayBuffer;
    const response = new Response(copy, {
      status: 200,
      headers: {
        'Content-Type': contentType,
        'Content-Length': String(bytes.byteLength),
        'X-Medis-Sha256': sha256,
      },
    });
    await cache.put(key, response);
    return true;
  } catch {
    // Gracefully ignore QuotaExceededError / private browsing storage restrictions.
    return false;
  }
}

export async function clearAssetCache(): Promise<boolean> {
  const storage = getCacheStorage();
  if (!storage) return false;
  try {
    return await storage.delete(ASSET_CACHE_NAME);
  } catch {
    return false;
  }
}
