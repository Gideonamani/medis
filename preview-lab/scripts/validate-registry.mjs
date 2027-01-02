#!/usr/bin/env node
/**
 * Validates `registry/models.json` and `registry/pipeline.json` structure,
 * SHA-256 formats, uniqueness, MEDIS per-model and total web size budgets,
 * Drive-backed thumbnail metadata, student archive links, and cross-links.
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const LAB_ROOT = path.resolve(__dirname, '..');

const VALID_STATUSES = new Set(['Experimental', 'Under Review', 'Validated', 'Released']);
const VALID_CATEGORIES = new Set([
  'Powerplant Installation',
  'Piston Engine',
  'Subassembly',
  'Accessory Component',
]);
const VALID_EVIDENCE = new Set(['documented', 'derived', 'measured', 'reconstructed', 'illustrative']);
const VALID_MILESTONE_STATES = new Set(['done', 'in_progress', 'blocked', 'remaining', 'waived']);
const SHA256_RE = /^[0-9a-f]{64}$/;
const ISO_DATE_RE = /^\d{4}-\d{2}-\d{2}$/;

// Hard size ceilings matching releases/web-budget.json + our own cap on the whole site's models: 300 MiB (GitHub Pages allows 1 GB).
const MAX_TRANSFER_BYTES_PER_MODEL = 16 * 1024 * 1024; // 16 MiB
const MAX_DECODED_BYTES_PER_MODEL = 40 * 1024 * 1024; // 40 MiB
const MAX_TOTAL_STAGED_BYTES = 300 * 1024 * 1024; // 300 MiB

// Rebakes update metrics and revision metadata without rewriting editorial copy.
export function hasBakeDetails(text = '') {
  const count = /\b\d[\d,]*(?:-|\s+)(?:labelled |labeled )?(?:parts?|solids?)\b/i;
  const revision = /(?:\b(?:cad|commit|revision|sha|main)\s*[:@#]?\s*|\(|\x60)\b[a-f0-9]{7,40}\b/i;
  return count.test(text) || revision.test(text);
}

export function validateRegistries(labRoot = LAB_ROOT) {
  const errors = [];
  const modelsPath = path.join(labRoot, 'registry', 'models.json');
  const pipelinePath = path.join(labRoot, 'registry', 'pipeline.json');

  const modelsDoc = JSON.parse(fs.readFileSync(modelsPath, 'utf8'));
  const pipelineDoc = JSON.parse(fs.readFileSync(pipelinePath, 'utf8'));

  if (modelsDoc.schema !== 'medis.preview-registry/v1') {
    errors.push(`models.json: unexpected schema "${modelsDoc.schema}"`);
  }
  if (!Array.isArray(modelsDoc.models) || modelsDoc.models.length === 0) {
    errors.push('models.json: must contain at least one model entry');
  }

  const modelIds = new Set();
  let totalStagedBytes = 0;
  // A family part library's GLB and manifest are shared by its engines and staged once (#330).
  const staged = new Map();
  const stage = (pfx, file, bytes, sha256) => {
    const seen = staged.get(file);
    if (!seen) {
      staged.set(file, { bytes, sha256 });
      totalStagedBytes += bytes ?? 0;
    } else if (seen.bytes !== bytes || seen.sha256 !== sha256) {
      errors.push(`${pfx}: ${file} is listed again with a different size or hash`);
    }
  };

  for (const m of modelsDoc.models ?? []) {
    const pfx = `models.json[${m.id ?? '?'}]`;
    if (hasBakeDetails(m.summary)) {
      errors.push(`${pfx}.summary: keep part counts and source commits in metadata`);
    }
    if (!m.id || typeof m.id !== 'string') errors.push(`${pfx}: missing string id`);
    if (modelIds.has(m.id)) errors.push(`${pfx}: duplicate model id`);
    modelIds.add(m.id);

    if (!m.name) errors.push(`${pfx}: missing name`);
    if (!m.designation) errors.push(`${pfx}: missing designation`);
    if (!m.revision) errors.push(`${pfx}: missing revision`);
    if (m.sourceCommit !== undefined && !/^[0-9a-f]{40}$/.test(m.sourceCommit)) {
      errors.push(`${pfx}: sourceCommit must be a full 40-character commit hash`);
    }
    if (!VALID_STATUSES.has(m.status)) errors.push(`${pfx}: invalid status "${m.status}"`);
    if (!VALID_CATEGORIES.has(m.category)) errors.push(`${pfx}: invalid category "${m.category}"`);
    if (!VALID_EVIDENCE.has(m.evidenceTier)) errors.push(`${pfx}: invalid evidenceTier "${m.evidenceTier}"`);
    if (!ISO_DATE_RE.test(m.lastUpdated ?? '')) errors.push(`${pfx}: lastUpdated must be YYYY-MM-DD`);
    if (!m.asset?.file) errors.push(`${pfx}: missing asset.file`);
    if (!SHA256_RE.test(m.asset?.sha256 ?? '')) errors.push(`${pfx}: invalid asset.sha256`);
    if (!(m.asset?.transferBytes > 0)) errors.push(`${pfx}: asset.transferBytes must be > 0`);
    if (!(m.asset?.decodedBytes > 0)) errors.push(`${pfx}: asset.decodedBytes must be > 0`);
    if (m.asset?.transferBytes > MAX_TRANSFER_BYTES_PER_MODEL) {
      errors.push(`${pfx}: asset.transferBytes (${m.asset.transferBytes}) exceeds 16 MiB MEDIS web budget`);
    }
    if (m.asset?.decodedBytes > MAX_DECODED_BYTES_PER_MODEL) {
      errors.push(`${pfx}: asset.decodedBytes (${m.asset.decodedBytes}) exceeds 40 MiB MEDIS web budget`);
    }
    if (!m.asset?.releaseUrl && !m.asset?.driveId && !m.asset?.externalUrl) {
      errors.push(`${pfx}: asset must define at least one persistent source (driveId, releaseUrl, or externalUrl)`);
    }
    stage(pfx, m.asset?.file, m.asset?.transferBytes, m.asset?.sha256);

    if (m.familyVariant !== undefined) {
      const man = m.familyVariant?.manifest;
      if (!m.familyVariant?.key || typeof m.familyVariant.key !== 'string') errors.push(`${pfx}: familyVariant needs a key`);
      if (!man?.file || !SHA256_RE.test(man.sha256 ?? '') || !(man.bytes > 0)) {
        errors.push(`${pfx}: familyVariant.manifest needs file, bytes and sha256`);
      } else {
        if (!man.releaseUrl && !man.driveId && !man.externalUrl) {
          errors.push(`${pfx}: familyVariant.manifest must define a source (driveId, releaseUrl, or externalUrl)`);
        }
        stage(pfx, man.file, man.bytes, man.sha256);
      }
      const base = m.familyVariant?.base;
      if (base !== undefined) {
        // A split family library: the engine's own file is drawn with the family base.
        if (!base?.file || !SHA256_RE.test(base.sha256 ?? '') || !(base.transferBytes > 0) || !(base.decodedBytes > 0)
            || !SHA256_RE.test(base.decodedSha256 ?? '') || !['gzip', 'identity'].includes(base.encoding)) {
          errors.push(`${pfx}: familyVariant.base needs file, transferBytes, decodedBytes, sha256, decodedSha256 and encoding`);
        } else {
          if (!base.releaseUrl && !base.driveId && !base.externalUrl) {
            errors.push(`${pfx}: familyVariant.base must define a source (driveId, releaseUrl, or externalUrl)`);
          }
          if (base.file === m.asset?.file) errors.push(`${pfx}: familyVariant.base is the model's own file`);
          // A student downloads the base and the engine's file together: the budget is for the two.
          if (base.transferBytes + (m.asset?.transferBytes ?? 0) > MAX_TRANSFER_BYTES_PER_MODEL) {
            errors.push(`${pfx}: the family base and the model's own file together exceed the 16 MiB MEDIS web budget`);
          }
          if (base.decodedBytes + (m.asset?.decodedBytes ?? 0) > MAX_DECODED_BYTES_PER_MODEL) {
            errors.push(`${pfx}: the family base and the model's own file together exceed the 40 MiB MEDIS web budget`);
          }
          stage(pfx, base.file, base.transferBytes, base.sha256);
        }
      }
    }

    if (m.contract) {
      if (!SHA256_RE.test(m.contract.sha256 ?? '')) {
        errors.push(`${pfx}: invalid contract.sha256`);
      }
      totalStagedBytes += m.contract.bytes ?? 0;
    }

    if (m.thumbnailAsset) {
      if (!m.thumbnailAsset.file) errors.push(`${pfx}: thumbnailAsset requires file`);
      if (!m.thumbnailAsset.driveId && !m.thumbnailAsset.releaseUrl && !m.thumbnailAsset.externalUrl) {
        errors.push(`${pfx}: thumbnailAsset must define a source (driveId, releaseUrl, or externalUrl)`);
      }
      if (!SHA256_RE.test(m.thumbnailAsset.sha256 ?? '')) {
        errors.push(`${pfx}: invalid thumbnailAsset.sha256`);
      }
      if (!(m.thumbnailAsset.bytes > 0)) {
        errors.push(`${pfx}: thumbnailAsset.bytes must be > 0`);
      }
      totalStagedBytes += m.thumbnailAsset.bytes ?? 0;
    }

    if (m.archives !== undefined) {
      if (!Array.isArray(m.archives)) {
        errors.push(`${pfx}: archives must be an array`);
      } else {
        for (const arch of m.archives) {
          if (!arch.revision || !arch.label || !arch.url) {
            errors.push(`${pfx}: archive entry missing required revision/label/url`);
          }
          if (arch.sha256 && !SHA256_RE.test(arch.sha256)) {
            errors.push(`${pfx}: invalid archive sha256 on "${arch.label}"`);
          }
        }
      }
    }

    if (!m.completeness) {
      errors.push(`${pfx}: missing completeness object`);
    } else {
      const expectedComplete =
        m.completeness.operating !== 'missing' &&
        m.completeness.exploded !== 'missing' &&
        m.completeness.reassembly !== 'missing';
      if (m.completeness.complete !== expectedComplete) {
        errors.push(`${pfx}: completeness.complete (${m.completeness.complete}) disagrees with roles`);
      }
    }
  }

  const home = JSON.parse(fs.readFileSync(path.join(labRoot, 'registry', 'home-pictures.json'), 'utf8'));
  if (home.schema !== 'medis.home-pictures/v1') errors.push(`home-pictures.json: unexpected schema "${home.schema}"`);
  for (const [id, picture] of Object.entries(home.pictures ?? {})) {
    const pfx = `home-pictures.json[${id}]`;
    if (!/^home-[\w-]+\.webp$/.test(picture.file ?? '')) errors.push(`${pfx}: invalid file "${picture.file}"`);
    if (!SHA256_RE.test(picture.sha256 ?? '')) errors.push(`${pfx}: invalid sha256`);
    if (!picture.releaseUrl && !picture.driveId) errors.push(`${pfx}: no releaseUrl or driveId to download it from`);
    for (const key of ['bytes', 'width', 'height']) {
      if (!Number.isInteger(picture[key]) || picture[key] <= 0) errors.push(`${pfx}: ${key} must be a positive integer`);
    }
    totalStagedBytes += picture.bytes ?? 0;
  }

  if (totalStagedBytes > MAX_TOTAL_STAGED_BYTES) {
    errors.push(
      `models.json: total staged assets (${(totalStagedBytes / 1048576).toFixed(2)} MiB) exceed our 300 MiB cap`
    );
  }

  if (pipelineDoc.schema !== 'medis.dev-pipeline/v1') {
    errors.push(`pipeline.json: unexpected schema "${pipelineDoc.schema}"`);
  }
  if (!Array.isArray(pipelineDoc.workflowStages) || pipelineDoc.workflowStages.length < 3) {
    errors.push('pipeline.json: workflowStages must list pipeline stages');
  }
  const stageSet = new Set(pipelineDoc.workflowStages ?? []);
  const pipeIds = new Set();

  for (const pm of pipelineDoc.models ?? []) {
    const pfx = `pipeline.json[${pm.id ?? '?'}]`;
    if (hasBakeDetails(pm.evidenceSummary)) {
      errors.push(`${pfx}.evidenceSummary: keep part counts and source commits in metadata`);
    }
    if (!pm.id) errors.push(`${pfx}: missing id`);
    if (pipeIds.has(pm.id)) errors.push(`${pfx}: duplicate id`);
    pipeIds.add(pm.id);

    if (!VALID_STATUSES.has(pm.status)) errors.push(`${pfx}: invalid status "${pm.status}"`);
    if (!stageSet.has(pm.currentStage)) errors.push(`${pfx}: unknown currentStage "${pm.currentStage}"`);
    if (typeof pm.progressPercent !== 'number' || pm.progressPercent < 0 || pm.progressPercent > 100) {
      errors.push(`${pfx}: progressPercent must be in [0, 100]`);
    }
    if (pm.previewModelId && !modelIds.has(pm.previewModelId)) {
      errors.push(`${pfx}: previewModelId "${pm.previewModelId}" not found in models.json`);
    }
    if (!Array.isArray(pm.milestones) || pm.milestones.length === 0) {
      errors.push(`${pfx}: must include milestones`);
    } else {
      for (const ms of pm.milestones) {
        if (!stageSet.has(ms.stage)) errors.push(`${pfx}: unknown milestone stage "${ms.stage}"`);
        if (!VALID_MILESTONE_STATES.has(ms.state)) errors.push(`${pfx}: invalid milestone state "${ms.state}"`);
      }
    }
  }

  return {
    errors,
    modelCount: modelIds.size,
    pipelineCount: pipeIds.size,
    totalStagedBytes,
  };
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const { errors, modelCount, pipelineCount, totalStagedBytes } = validateRegistries();
  if (errors.length > 0) {
    console.error('Registry validation FAILED:');
    for (const e of errors) console.error(`  - ${e}`);
    process.exit(1);
  }
  console.log(
    `Registry validation PASSED (${modelCount} preview models, ${pipelineCount} pipeline records, ${(totalStagedBytes / 1048576).toFixed(2)} MiB total staged <= 300 MiB cap).`
  );
}
