#!/usr/bin/env node
/**
 * Reproducible asset & media fetcher for MEDIS Interactive 3D Model Preview Lab.
 *
 * Downloads only the latest active model GLB/GLB.gz files, optional study contracts,
 * and model-card thumbnails declared in `registry/models.json`, plus the Home page's
 * pictures in `registry/home-pictures.json`, into gitignored
 * `public/assets/models/` and `public/thumbnails/`, verifies exact byte sizes and
 * SHA-256 hashes, enforces tight size budgets, and fails loudly on missing/corrupt files.
 *
 * Google Drive is the permanent archive of record; Git stores zero GLBs or media files.
 *
 * Resolution order per asset:
 *  1. Already present locally with matching byte size + SHA-256 -> reuse cache.
 *  2. Custom override base URL via `MEDIS_ASSET_MIRROR_URL` (e.g., future Cloudflare R2).
 *  3. Per-asset `externalUrl` override.
 *  4. Public Google Drive archive (`drive.usercontent.google.com`) using `driveId`.
 *  5. Optional rolling `preview-latest` GitHub Release URL fallback.
 *
 * Usage:
 *   node scripts/fetch-assets.mjs [--force] [--max-total-mb 100]
 */
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const LAB_ROOT = path.resolve(__dirname, '..');
const REGISTRY_PATH = path.join(LAB_ROOT, 'registry', 'models.json');
const HOME_PICTURES_PATH = path.join(LAB_ROOT, 'registry', 'home-pictures.json');
const MODELS_DIR = path.join(LAB_ROOT, 'public', 'assets', 'models');
const THUMBS_DIR = path.join(LAB_ROOT, 'public', 'thumbnails');

const args = process.argv.slice(2);
const FORCE = args.includes('--force');
const maxMbIdx = args.indexOf('--max-total-mb');
const MAX_TOTAL_BYTES =
  (maxMbIdx !== -1 && Number(args[maxMbIdx + 1]) > 0 ? Number(args[maxMbIdx + 1]) : 100) *
  1024 *
  1024;
const MIRROR_BASE = process.env.MEDIS_ASSET_MIRROR_URL?.replace(/\/$/, '') || null;

function sha256File(filePath) {
  const hash = crypto.createHash('sha256');
  hash.update(fs.readFileSync(filePath));
  return hash.digest('hex');
}

function sha256Buffer(buf) {
  return crypto.createHash('sha256').update(buf).digest('hex');
}

async function downloadBuffer(url) {
  const headers = {
    'User-Agent': 'medis-preview-lab-fetcher/1.1',
    Accept: 'application/octet-stream, image/*, application/json, */*',
  };
  if (process.env.GITHUB_TOKEN && url.startsWith('https://github.com/')) {
    headers.Authorization = `Bearer ${process.env.GITHUB_TOKEN}`;
  }
  const res = await fetch(url, { redirect: 'follow', headers });
  if (!res.ok) {
    throw new Error(`HTTP ${res.status} ${res.statusText}`);
  }
  const arrayBuf = await res.arrayBuffer();
  const buf = Buffer.from(arrayBuf);
  // Guard against Google Drive HTML virus-scan interstitials or HTML 404 pages.
  const head = buf.subarray(0, 64).toString('utf8').trimStart();
  if (head.startsWith('<!DOCTYPE html') || head.startsWith('<html')) {
    throw new Error('Received HTML page instead of verified binary/media asset');
  }
  return buf;
}

function candidateUrls(item) {
  const urls = [];
  if (MIRROR_BASE) {
    urls.push({ label: 'mirror', url: `${MIRROR_BASE}/${encodeURIComponent(item.file)}` });
  }
  if (item.externalUrl) {
    urls.push({ label: 'external', url: item.externalUrl });
  }
  if (item.driveId) {
    urls.push({
      label: 'google-drive',
      url: `https://drive.usercontent.google.com/download?id=${encodeURIComponent(item.driveId)}&export=download&confirm=t`,
    });
  }
  if (item.releaseUrl) {
    urls.push({ label: 'github-release', url: item.releaseUrl });
  }
  return urls;
}

async function ensureAsset(item) {
  const dest = path.join(item.targetDir, item.file);
  if (!FORCE && fs.existsSync(dest)) {
    const stat = fs.statSync(dest);
    const actualHash = sha256File(dest);
    if (stat.size === item.expectedBytes && actualHash === item.expectedSha256) {
      console.log(`  [ok]    ${item.kind.padEnd(9)} ${item.file} (${(stat.size / 1048576).toFixed(2)} MB, cached & verified)`);
      return stat.size;
    }
    console.warn(`  [stale] ${item.kind.padEnd(9)} ${item.file}: local copy hash/size mismatch; re-fetching.`);
  }

  const sources = candidateUrls(item);
  if (sources.length === 0) {
    throw new Error(`No download source configured for ${item.file}`);
  }

  const errors = [];
  for (const src of sources) {
    try {
      process.stdout.write(`  [fetch] ${item.kind.padEnd(9)} ${item.file} from ${src.label}... `);
      const buf = await downloadBuffer(src.url);
      const actualHash = sha256Buffer(buf);
      if (buf.length !== item.expectedBytes) {
        throw new Error(`size mismatch: expected ${item.expectedBytes} B, got ${buf.length} B`);
      }
      if (actualHash !== item.expectedSha256) {
        throw new Error(`sha256 mismatch: expected ${item.expectedSha256}, got ${actualHash}`);
      }
      const tmp = `${dest}.tmp-${process.pid}`;
      fs.writeFileSync(tmp, buf);
      fs.renameSync(tmp, dest);
      console.log(`ok (${(buf.length / 1048576).toFixed(2)} MB)`);
      return buf.length;
    } catch (err) {
      console.log(`failed (${err.message})`);
      errors.push(`${src.label}: ${err.message}`);
    }
  }

  throw new Error(`Unable to fetch verified asset ${item.file}:\n  - ${errors.join('\n  - ')}`);
}

async function main() {
  const registry = JSON.parse(fs.readFileSync(REGISTRY_PATH, 'utf8'));
  fs.mkdirSync(MODELS_DIR, { recursive: true });
  fs.mkdirSync(THUMBS_DIR, { recursive: true });

  const queue = [];
  for (const model of registry.models) {
    queue.push({
      kind: 'model',
      targetDir: MODELS_DIR,
      file: model.asset.file,
      expectedBytes: model.asset.transferBytes,
      expectedSha256: model.asset.sha256,
      releaseUrl: model.asset.releaseUrl,
      driveId: model.asset.driveId,
      externalUrl: model.asset.externalUrl,
    });
    if (model.contract) {
      queue.push({
        kind: 'contract',
        targetDir: MODELS_DIR,
        file: model.contract.file,
        expectedBytes: model.contract.bytes,
        expectedSha256: model.contract.sha256,
        releaseUrl: model.contract.releaseUrl,
        driveId: model.contract.driveId,
        externalUrl: model.contract.externalUrl,
      });
    }
    const base = model.familyVariant?.base;
    if (base) {
      queue.push({
        kind: 'model',
        targetDir: MODELS_DIR,
        file: base.file,
        expectedBytes: base.transferBytes,
        expectedSha256: base.sha256,
        releaseUrl: base.releaseUrl,
        driveId: base.driveId,
        externalUrl: base.externalUrl,
      });
    }
    if (model.familyVariant) {
      const manifest = model.familyVariant.manifest;
      queue.push({
        kind: 'manifest',
        targetDir: MODELS_DIR,
        file: manifest.file,
        expectedBytes: manifest.bytes,
        expectedSha256: manifest.sha256,
        releaseUrl: manifest.releaseUrl,
        driveId: manifest.driveId,
        externalUrl: manifest.externalUrl,
      });
    }
    if (model.thumbnailAsset) {
      queue.push({
        kind: 'thumbnail',
        targetDir: THUMBS_DIR,
        file: model.thumbnailAsset.file,
        expectedBytes: model.thumbnailAsset.bytes,
        expectedSha256: model.thumbnailAsset.sha256,
        releaseUrl: model.thumbnailAsset.releaseUrl,
        driveId: model.thumbnailAsset.driveId,
        externalUrl: model.thumbnailAsset.externalUrl,
      });
    }
  }

  for (const picture of Object.values(JSON.parse(fs.readFileSync(HOME_PICTURES_PATH, 'utf8')).pictures)) {
    queue.push({
      kind: 'picture',
      targetDir: THUMBS_DIR,
      file: picture.file,
      expectedBytes: picture.bytes,
      expectedSha256: picture.sha256,
      releaseUrl: picture.releaseUrl,
      driveId: picture.driveId,
    });
  }

  // The engines of a family part library share one GLB and one manifest: fetch and count each file once.
  const unique = new Map();
  for (const item of queue) {
    const key = path.join(item.targetDir, item.file);
    const seen = unique.get(key);
    if (!seen) {
      unique.set(key, { ...item });
      continue;
    }
    if (seen.expectedSha256 !== item.expectedSha256 || seen.expectedBytes !== item.expectedBytes) {
      throw new Error(`${item.file} is listed twice with different sizes or hashes`);
    }
    for (const source of ['driveId', 'releaseUrl', 'externalUrl']) seen[source] ??= item[source];
  }
  queue.length = 0;
  queue.push(...unique.values());

  console.log(`Fetching & verifying ${queue.length} Preview Lab asset(s) (budget <= ${(MAX_TOTAL_BYTES / 1048576).toFixed(0)} MB):`);
  let totalBytes = 0;
  for (const item of queue) {
    totalBytes += await ensureAsset(item);
  }

  if (totalBytes > MAX_TOTAL_BYTES) {
    throw new Error(
      `Total staged assets (${(totalBytes / 1048576).toFixed(2)} MB) exceed cap (${(MAX_TOTAL_BYTES / 1048576).toFixed(0)} MB).`
    );
  }
  console.log(`All ${queue.length} asset(s) verified. Total size: ${(totalBytes / 1048576).toFixed(2)} MB.`);
}

main().catch((err) => {
  console.error(`\nERROR: ${err.message}`);
  process.exit(1);
});
