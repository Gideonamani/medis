import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { gzipSync } from 'node:zlib';
import { ModelAssetLoader } from '../src/assets/model-loader.ts';

const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const current = Buffer.from('version A');
const stale = Buffer.from('version B');
const archive = gzipSync(current);

async function load(t, bytes, encoding = 'gzip', decodedSha256 = sha(current)) {
  const asset = {
    file: 'model.glb.gz', transferBytes: bytes.length, encoding,
    sha256: sha(encoding === 'gzip' ? archive : current), decodedSha256,
  };
  const calls = [];
  t.mock.method(globalThis, 'fetch', async (url, options) => {
    calls.push(options.cache);
    return new Response(bytes);
  });
  const loader = new ModelAssetLoader();
  // Stop at the parser boundary so these fixtures need no CAD assets.
  t.mock.method(loader.loader, 'parse', () => { throw new Error('entered parser'); });
  const result = loader.loadModel({ asset, name: 'fixture' }, { assetBaseUrl: './assets/' });
  return { result, calls };
}

for (const [name, bytes, encoding] of [
  ['identity', stale, 'identity'],
  ['gzip', gzipSync(stale), 'gzip'],
  ['server-decoded gzip', stale, 'gzip'],
]) {
  test('rejects stale same-size ' + name + ' before parsing', async t => {
    assert.equal(bytes.length, bytes[0] === 31 ? archive.length : current.length);
    const { result, calls } = await load(t, bytes, encoding);
    await assert.rejects(result, /SHA-256 mismatch/);
    assert.deepEqual(calls, ['no-cache']);
  });
}
for (const bytes of [archive, current]) {
  test('accepts matching gzip asset with ' + bytes.length + ' received bytes', async t => {
    const { result } = await load(t, bytes);
    await assert.rejects(result, /entered parser/);
  });
}
