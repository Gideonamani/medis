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

// Hard size ceilings matching releases/web-budget.json + tight 100 MiB total GitHub Pages cap.
const MAX_TRANSFER_BYTES_PER_MODEL = 16 * 1024 * 1024; // 16 MiB
const MAX_DECODED_BYTES_PER_MODEL = 40 * 1024 * 1024; // 40 MiB
const MAX_TOTAL_STAGED_BYTES = 100 * 1024 * 1024; // 100 MiB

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

  for (const m of modelsDoc.models ?? []) {
    const pfx = `models.json[${m.id ?? '?'}]`;
    if (!m.id || typeof m.id !== 'string') errors.push(`${pfx}: missing string id`);
    if (modelIds.has(m.id)) errors.push(`${pfx}: duplicate model id`);
    modelIds.add(m.id);

    if (!m.name) errors.push(`${pfx}: missing name`);
    if (!m.designation) errors.push(`${pfx}: missing designation`);
    if (!m.revision) errors.push(`${pfx}: missing revision`);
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
    totalStagedBytes += m.asset?.transferBytes ?? 0;

    if (m.assetMobile) {
      if (!m.assetMobile.file) errors.push(`${pfx}: missing assetMobile.file`);
      if (!SHA256_RE.test(m.assetMobile.sha256 ?? '')) errors.push(`${pfx}: invalid assetMobile.sha256`);
      if (m.assetMobile.decodedSha256 && !SHA256_RE.test(m.assetMobile.decodedSha256)) {
        errors.push(`${pfx}: invalid assetMobile.decodedSha256`);
      }
      if (!(m.assetMobile.transferBytes > 0)) errors.push(`${pfx}: assetMobile.transferBytes must be > 0`);
      if (!(m.assetMobile.decodedBytes > 0)) errors.push(`${pfx}: assetMobile.decodedBytes must be > 0`);
      if (m.assetMobile.transferBytes > 4 * 1024 * 1024) {
        errors.push(`${pfx}: assetMobile.transferBytes (${m.assetMobile.transferBytes}) exceeds 4 MiB Mobile Lite ceiling`);
      }
      if (m.assetMobile.triangleCount !== undefined && m.assetMobile.triangleCount > 400_000) {
        errors.push(`${pfx}: assetMobile.triangleCount (${m.assetMobile.triangleCount}) exceeds 400k Mobile Lite ceiling`);
      }
      if (!m.assetMobile.releaseUrl && !m.assetMobile.driveId && !m.assetMobile.externalUrl) {
        errors.push(`${pfx}: assetMobile must define at least one persistent source (driveId, releaseUrl, or externalUrl)`);
      }
      totalStagedBytes += m.assetMobile.transferBytes ?? 0;
    }

    if (m.contract) {
      if (!SHA256_RE.test(m.contract.sha256 ?? '')) {
        errors.push(`${pfx}: invalid contract.sha256`);
      }
      totalStagedBytes += m.contract.bytes ?? 0;
    }

    if (m.thumbnailAsset) {
      if (!m.thumbnailAsset.file || !m.thumbnailAsset.driveId) {
        errors.push(`${pfx}: thumbnailAsset requires file and driveId`);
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
          if (!arch.revision || !arch.label || !arch.driveId || !arch.url) {
            errors.push(`${pfx}: archive entry missing required revision/label/driveId/url`);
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

  if (totalStagedBytes > MAX_TOTAL_STAGED_BYTES) {
    errors.push(
      `models.json: total staged assets (${(totalStagedBytes / 1048576).toFixed(2)} MiB) exceed 100 MiB GitHub Pages ceiling`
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
    `Registry validation PASSED (${modelCount} preview models, ${pipelineCount} pipeline records, ${(totalStagedBytes / 1048576).toFixed(2)} MiB total staged <= 100 MiB cap).`
  );
}
