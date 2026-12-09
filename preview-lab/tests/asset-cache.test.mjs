import test from 'node:test';
import assert from 'node:assert/strict';
import {
  ASSET_CACHE_NAME,
  buildAssetCacheKey,
  clearAssetCache,
  readCachedBytes,
  writeCachedBytes,
} from '../src/assets/asset-cache.ts';

function installMockCacheStorage() {
  const buckets = new Map();
  const prev = globalThis.caches;

  globalThis.caches = {
    async open(name) {
      let store = buckets.get(name);
      if (!store) {
        store = new Map();
        buckets.set(name, store);
      }
      return {
        async match(key) {
          const url = typeof key === 'string' ? key : key.url;
          const res = store.get(url);
          return res ? res.clone() : undefined;
        },
        async put(key, response) {
          const url = typeof key === 'string' ? key : key.url;
          store.set(url, response.clone());
        },
        async delete(key) {
          const url = typeof key === 'string' ? key : key.url;
          return store.delete(url);
        },
        async keys() {
          return Array.from(store.keys()).map((url) => ({ url }));
        },
      };
    },
    async delete(name) {
      return buckets.delete(name);
    },
  };

  return {
    buckets,
    restore() {
      globalThis.caches = prev;
    },
  };
}

test('caches model payloads by SHA-256 and evicts stale revisions of the same filename', async () => {
  const mock = installMockCacheStorage();
  try {
    const shaOld = 'a'.repeat(64);
    const shaNew = 'b'.repeat(64);
    const file = 'c172p-mobile-lite.glb.gz';

    const payloadOld = new Uint8Array([1, 2, 3, 4]);
    const payloadNew = new Uint8Array([5, 6, 7, 8, 9]);

    assert.equal(await writeCachedBytes(shaOld, file, payloadOld), true);
    const hitOld = await readCachedBytes(shaOld, file, payloadOld.byteLength);
    assert.deepEqual(Array.from(hitOld ?? []), [1, 2, 3, 4]);

    // Writing a new SHA for the same filename evicts the old SHA entry automatically.
    assert.equal(await writeCachedBytes(shaNew, file, payloadNew), true);
    assert.equal(await readCachedBytes(shaOld, file, payloadOld.byteLength), null);

    const hitNew = await readCachedBytes(shaNew, file, payloadNew.byteLength);
    assert.deepEqual(Array.from(hitNew ?? []), [5, 6, 7, 8, 9]);

    // Size mismatch invalidates and deletes the corrupt cached entry.
    assert.equal(await readCachedBytes(shaNew, file, 999), null);
    assert.equal(mock.buckets.get(ASSET_CACHE_NAME).size, 0);

    await writeCachedBytes(shaNew, file, payloadNew);
    assert.equal(await clearAssetCache(), true);
    assert.equal(mock.buckets.has(ASSET_CACHE_NAME), false);
  } finally {
    mock.restore();
  }
});

test('buildAssetCacheKey normalizes hash case and encodes filenames', () => {
  const key = buildAssetCacheKey('ABCDEF', 'my model.glb.gz');
  assert.equal(key, 'https://medis-preview-lab.cache/v1/abcdef/my%20model.glb.gz');
});
