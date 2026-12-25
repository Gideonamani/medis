#!/usr/bin/env node
/**
 * Validates `medis.ipc-figure/v1` manifests under `engines/<engine>/ipc/figures/*.json`:
 *  1. Structural & enum compliance with `preview-lab/registry/schema/ipc-figure.v1.schema.json`.
 *  2. Cross-references `engineId` against `preview-lab/registry/models.json`.
 *  3. Verifies internal consistency (`items[].glbNodeIds` ⊆ `visibleParts`, disjoint `contextParts`,
 *     unique `itemNumber` & `id`, valid `calloutAnchorNodeId`, valid `explodeOffsets` keys).
 *  4. Reconciles `qtyPerAssy` against `modeledOccurrences * figureScope.stationScale`.
 *  5. When the staged GLB/GLB.gz is present (or `--require-glb` is passed), parses the glTF
 *     node table and verifies EVERY `visibleParts`, `contextParts`, and `items[].glbNodeIds`
 *     entry exists in the staged engine GLB.
 */
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const LAB_ROOT = path.resolve(__dirname, '..');
const REPO_ROOT = path.resolve(LAB_ROOT, '..');

const VALID_EVIDENCE_TIERS = new Set([
  'documented',
  'derived',
  'measured',
  'reconstructed',
  'illustrative',
  'unresolved',
]);
const VALID_STATUSES = new Set(['modeled', 'catalog-only']);
const VALID_PROJECTIONS = new Set(['orthographic', 'perspective']);
const SLUG_RE = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;

function isVec3(value) {
  return (
    Array.isArray(value) &&
    value.length === 3 &&
    value.every((n) => typeof n === 'number' && Number.isFinite(n))
  );
}

/**
 * Extracts all node names from a `.glb` or `.glb.gz` file by reading only the glTF JSON chunk.
 */
export function extractGlbNodeNames(glbPath) {
  const raw = fs.readFileSync(glbPath);
  const glb = raw[0] === 0x1f && raw[1] === 0x8b ? zlib.gunzipSync(raw) : raw;
  const magic = glb.subarray(0, 4).toString('ascii');
  if (magic !== 'glTF') {
    throw new Error(`Not a valid GLB file: ${glbPath}`);
  }
  const jsonLength = glb.readUInt32LE(12);
  const jsonChunk = glb.subarray(20, 20 + jsonLength).toString('utf8');
  const gltf = JSON.parse(jsonChunk);
  const names = new Set();
  for (const node of gltf.nodes ?? []) {
    if (typeof node.name === 'string' && node.name.length > 0) {
      names.add(node.name);
    }
  }
  return names;
}

/**
 * Discovers all `engines/<engine>/ipc/figures/*.json` manifest paths in the repo.
 */
export function discoverIpcFigurePaths(repoRoot = REPO_ROOT) {
  const enginesDir = path.join(repoRoot, 'engines');
  if (!fs.existsSync(enginesDir)) return [];
  const results = [];
  for (const engineDir of fs.readdirSync(enginesDir, { withFileTypes: true })) {
    if (!engineDir.isDirectory()) continue;
    const figsDir = path.join(enginesDir, engineDir.name, 'ipc', 'figures');
    if (!fs.existsSync(figsDir)) continue;
    for (const file of fs.readdirSync(figsDir)) {
      if (file.endsWith('.json')) {
        results.push(path.join(figsDir, file));
      }
    }
  }
  return results.sort();
}

export function validateIpcFigures(options = {}) {
  const labRoot = options.labRoot ?? LAB_ROOT;
  const repoRoot = options.repoRoot ?? REPO_ROOT;
  const requireGlb = Boolean(options.requireGlb);

  const errors = [];
  const summary = [];

  const schemaPath = path.join(labRoot, 'registry', 'schema', 'ipc-figure.v1.schema.json');
  if (!fs.existsSync(schemaPath)) {
    errors.push(`Missing schema file: ${schemaPath}`);
  } else {
    try {
      const schemaDoc = JSON.parse(fs.readFileSync(schemaPath, 'utf8'));
      if (schemaDoc.properties?.schema?.const !== 'medis.ipc-figure/v1') {
        errors.push('ipc-figure.v1.schema.json: schema const mismatch');
      }
    } catch (err) {
      errors.push(`ipc-figure.v1.schema.json: invalid JSON (${err.message})`);
    }
  }

  const modelsDoc = JSON.parse(
    fs.readFileSync(path.join(labRoot, 'registry', 'models.json'), 'utf8')
  );
  const modelsById = new Map((modelsDoc.models ?? []).map((m) => [m.id, m]));
  const glbNodeCache = new Map();

  const figurePaths = options.figurePaths ?? discoverIpcFigurePaths(repoRoot);
  if (figurePaths.length === 0) {
    errors.push('No IPC figure manifests found under engines/*/ipc/figures/*.json');
  }

  const seenFigureKeys = new Set();

  for (const figPath of figurePaths) {
    const relPath = path.relative(repoRoot, figPath);
    let fig;
    try {
      fig = JSON.parse(fs.readFileSync(figPath, 'utf8'));
    } catch (err) {
      errors.push(`${relPath}: invalid JSON (${err.message})`);
      continue;
    }

    const pfx = `${relPath}`;
    if (fig.schema !== 'medis.ipc-figure/v1') {
      errors.push(`${pfx}: schema must be "medis.ipc-figure/v1"`);
    }
    if (fig.v !== 1) errors.push(`${pfx}: v must be 1`);
    if (typeof fig.engineId !== 'string' || !modelsById.has(fig.engineId)) {
      errors.push(`${pfx}: engineId "${fig.engineId}" not found in preview-lab/registry/models.json`);
    }
    if (typeof fig.figureId !== 'string' || !SLUG_RE.test(fig.figureId)) {
      errors.push(`${pfx}: figureId "${fig.figureId}" must be a lowercase kebab-case slug`);
    }

    const figKey = `${fig.engineId}/${fig.figureId}`;
    if (seenFigureKeys.has(figKey)) {
      errors.push(`${pfx}: duplicate engineId/figureId "${figKey}"`);
    }
    seenFigureKeys.add(figKey);

    if (!fig.ataSection || typeof fig.ataSection !== 'string') {
      errors.push(`${pfx}: missing ataSection`);
    }
    if (
      fig.viewType !== undefined &&
      fig.viewType !== 'individual' &&
      fig.viewType !== 'combined'
    ) {
      errors.push(`${pfx}: invalid viewType "${fig.viewType}"`);
    }
    if (!fig.title || typeof fig.title !== 'string') {
      errors.push(`${pfx}: missing title`);
    }
    if (!fig.disclaimer || typeof fig.disclaimer !== 'string') {
      errors.push(`${pfx}: missing non-airworthiness disclaimer`);
    }

    // sourceLocator
    const sl = fig.sourceLocator;
    if (!sl || typeof sl !== 'object') {
      errors.push(`${pfx}: missing sourceLocator`);
    } else {
      for (const req of ['publication', 'revision', 'effectivity', 'section', 'figure', 'pages']) {
        if (typeof sl[req] !== 'string' || sl[req].length === 0) {
          errors.push(`${pfx}: sourceLocator.${req} must be a non-empty string`);
        }
      }
    }

    // printCamera
    const cam = fig.printCamera;
    if (!cam || typeof cam !== 'object') {
      errors.push(`${pfx}: missing printCamera`);
    } else {
      if (cam.projection !== undefined && !VALID_PROJECTIONS.has(cam.projection)) {
        errors.push(`${pfx}: invalid printCamera.projection "${cam.projection}"`);
      }
      if (!isVec3(cam.pos)) errors.push(`${pfx}: printCamera.pos must be [x,y,z]`);
      if (!isVec3(cam.target)) errors.push(`${pfx}: printCamera.target must be [x,y,z]`);
      if (!isVec3(cam.up)) errors.push(`${pfx}: printCamera.up must be [x,y,z]`);
      if (typeof cam.zoom !== 'number' || !Number.isFinite(cam.zoom) || cam.zoom <= 0) {
        errors.push(`${pfx}: printCamera.zoom must be a positive number`);
      }
    }

    if (
      fig.defaultExplode !== undefined &&
      (typeof fig.defaultExplode !== 'number' || fig.defaultExplode < 0 || fig.defaultExplode > 1)
    ) {
      errors.push(`${pfx}: defaultExplode must be in [0, 1]`);
    }
    if (fig.defaultContext !== undefined && typeof fig.defaultContext !== 'boolean') {
      errors.push(`${pfx}: defaultContext must be true or false`);
    }

    // visibleParts & contextParts
    const visibleSet = new Set();
    if (!Array.isArray(fig.visibleParts)) {
      errors.push(`${pfx}: visibleParts must be a string array`);
    } else {
      for (const id of fig.visibleParts) {
        if (typeof id !== 'string' || !id) {
          errors.push(`${pfx}: visibleParts contains invalid node ID`);
        } else if (visibleSet.has(id)) {
          errors.push(`${pfx}: duplicate visibleParts entry "${id}"`);
        } else {
          visibleSet.add(id);
        }
      }
    }

    const contextSet = new Set();
    if (!Array.isArray(fig.contextParts)) {
      errors.push(`${pfx}: contextParts must be an array`);
    } else {
      for (const id of fig.contextParts) {
        if (typeof id !== 'string' || !id) {
          errors.push(`${pfx}: contextParts contains invalid node ID`);
        } else if (contextSet.has(id)) {
          errors.push(`${pfx}: duplicate contextParts entry "${id}"`);
        } else if (visibleSet.has(id)) {
          errors.push(`${pfx}: node "${id}" appears in both visibleParts and contextParts`);
        } else {
          contextSet.add(id);
        }
      }
    }

    if (visibleSet.size === 0 && contextSet.size === 0) {
      errors.push(`${pfx}: figure must list at least one visiblePart or contextPart`);
    }

    // explodeOffsets
    if (!fig.explodeOffsets || typeof fig.explodeOffsets !== 'object' || Array.isArray(fig.explodeOffsets)) {
      errors.push(`${pfx}: explodeOffsets must be a nodeId -> [dx,dy,dz] map`);
    } else {
      for (const [nodeId, vec] of Object.entries(fig.explodeOffsets)) {
        if (!visibleSet.has(nodeId)) {
          errors.push(`${pfx}: explodeOffsets["${nodeId}"] is not in visibleParts`);
        }
        if (!isVec3(vec)) {
          errors.push(`${pfx}: explodeOffsets["${nodeId}"] must be a numeric [dx,dy,dz] triple`);
        }
      }
    }

    // A row catalogued once (modeledOccurrences: 1) is one assembly: its nodes explode as one unit.
    if (Array.isArray(fig.items) && fig.explodeOffsets && typeof fig.explodeOffsets === 'object') {
      for (const item of fig.items) {
        if (item?.modeledOccurrences !== 1 || !Array.isArray(item.glbNodeIds)) continue;
        if (item.explodeSeparated === true) {
          if (!item.notes) errors.push(`${pfx}: item ${item.id} sets explodeSeparated but has no notes explaining why`);
          continue;
        }
        const keys = new Set(item.glbNodeIds.map((id) => JSON.stringify(fig.explodeOffsets[id] ?? null)));
        if (keys.size > 1) {
          errors.push(`${pfx}: item ${item.id} is one assembly (modeledOccurrences: 1) but its glbNodeIds have different explodeOffsets`);
        }
      }
    }

    // figureScope
    const stationScale = fig.figureScope === undefined ? 1 : fig.figureScope?.stationScale;
    const validScale = Number.isInteger(stationScale) && stationScale >= 1;
    if (!validScale) {
      errors.push(`${pfx}: figureScope.stationScale must be a positive integer`);
    }

    // items[]
    const itemIds = new Set();
    const itemNumbers = new Set();
    let modeledCount = 0;
    let catalogOnlyCount = 0;

    if (!Array.isArray(fig.items) || fig.items.length === 0) {
      errors.push(`${pfx}: items must be a non-empty array`);
    } else {
      for (const item of fig.items) {
        const ipfx = `${pfx}[item ${item.itemNumber ?? item.id ?? '?'}]`;
        if (!item.id || typeof item.id !== 'string') errors.push(`${ipfx}: missing id`);
        if (itemIds.has(item.id)) errors.push(`${ipfx}: duplicate item id "${item.id}"`);
        itemIds.add(item.id);

        if (!Number.isInteger(item.itemNumber) || item.itemNumber < 1) {
          errors.push(`${ipfx}: itemNumber must be a positive integer`);
        } else if (itemNumbers.has(item.itemNumber)) {
          errors.push(`${ipfx}: duplicate itemNumber ${item.itemNumber}`);
        } else {
          itemNumbers.add(item.itemNumber);
        }

        if (!item.figureCallout || typeof item.figureCallout !== 'string') {
          errors.push(`${ipfx}: missing figureCallout`);
        }
        if (!item.partNumber || typeof item.partNumber !== 'string') {
          errors.push(`${ipfx}: missing partNumber`);
        }
        if (!item.nomenclature || typeof item.nomenclature !== 'string') {
          errors.push(`${ipfx}: missing nomenclature`);
        }
        if (!VALID_EVIDENCE_TIERS.has(item.evidenceTier)) {
          errors.push(`${ipfx}: invalid evidenceTier "${item.evidenceTier}"`);
        }
        if (item.fidelity !== undefined &&
            (!item.modeled || !['variant', 'substitute', 'verify-pn'].includes(item.fidelity))) {
          errors.push((ipfx + ': invalid fidelity for modeled status'));
        }
        if (!VALID_STATUSES.has(item.status)) {
          errors.push(`${ipfx}: invalid status "${item.status}"`);
        }
        if (typeof item.modeled !== 'boolean') {
          errors.push(`${ipfx}: modeled must be boolean`);
        } else {
          const expectedStatus = item.modeled ? 'modeled' : 'catalog-only';
          if (item.status !== expectedStatus) {
            errors.push(`${ipfx}: modeled=${item.modeled} conflicts with status="${item.status}"`);
          }
        }

        const validQty =
          item.qtyPerAssy === 'AR' ||
          (Number.isInteger(item.qtyPerAssy) && item.qtyPerAssy >= 1);
        if (!validQty) {
          errors.push(`${ipfx}: qtyPerAssy must be a positive integer or "AR"`);
        }

        if (!Array.isArray(item.glbNodeIds)) {
          errors.push(`${ipfx}: glbNodeIds must be an array`);
          continue;
        }

        if (item.modeled) {
          modeledCount += 1;
          if (item.glbNodeIds.length === 0) {
            errors.push(`${ipfx}: modeled item must map at least one glbNodeId`);
          }
          const seenNode = new Set();
          for (const nodeId of item.glbNodeIds) {
            if (seenNode.has(nodeId)) {
              errors.push(`${ipfx}: duplicate glbNodeId "${nodeId}"`);
            }
            seenNode.add(nodeId);
            if (!visibleSet.has(nodeId)) {
              errors.push(`${ipfx}: glbNodeId "${nodeId}" is not listed in visibleParts`);
            }
          }
          if (
            item.calloutAnchorNodeId !== undefined &&
            !seenNode.has(item.calloutAnchorNodeId)
          ) {
            errors.push(
              `${ipfx}: calloutAnchorNodeId "${item.calloutAnchorNodeId}" must be one of item.glbNodeIds`
            );
          }

          // "AR" skips the quantity comparison, but still describes modeled parts.
          const occ = item.modeledOccurrences === undefined ? item.glbNodeIds.length : item.modeledOccurrences;
          // Occurrences outside the representative station count once, not per station; unlocated ones are
          // catalogued but have no known position, and the row's notes must say so.
          const offStation = item.offStationOccurrences ?? 0;
          const unlocated = item.unlocatedQty ?? 0;
          for (const [field, value] of [['offStationOccurrences', offStation], ['unlocatedQty', unlocated]]) {
            if (!Number.isInteger(value) || value < 0) errors.push(`${ipfx}: ${field} must be a non-negative integer`);
          }
          if ((offStation || unlocated) && !item.notes) {
            errors.push(`${ipfx}: offStationOccurrences and unlocatedQty need notes explaining them`);
          }
          const total = occ * stationScale + offStation + unlocated;
          if (!Number.isInteger(occ) || occ < (offStation ? 0 : 1)) {
            errors.push(`${ipfx}: modeledOccurrences must be a positive integer`);
          } else if (validScale && typeof item.qtyPerAssy === 'number' && total !== item.qtyPerAssy) {
            errors.push(
              `${ipfx}: qtyPerAssy reconciliation failed: modeledOccurrences (${occ}) * stationScale (${stationScale})`
              + ` + off station (${offStation}) + unlocated (${unlocated}) = ${total}, expected qtyPerAssy=${item.qtyPerAssy}`
            );
          }
        } else {
          catalogOnlyCount += 1;
          if (item.modeledOccurrences !== undefined && item.modeledOccurrences !== 0) {
            errors.push(`${ipfx}: catalog-only item must omit modeledOccurrences or set it to zero`);
          }
          if (item.glbNodeIds.length !== 0) {
            errors.push(`${ipfx}: catalog-only item must have empty glbNodeIds[]`);
          }
        }
      }
    }

    // Optional / required live GLB node existence verification
    const modelEntry = modelsById.get(fig.engineId);
    let glbVerified = false;
    if (modelEntry?.asset?.file) {
      // An engine of a split family library is drawn from its own file and the family base together.
      const glbPaths = [modelEntry.familyVariant?.base?.file, modelEntry.asset.file].filter(Boolean)
        .map((file) => path.join(labRoot, 'public', 'assets', 'models', file));
      const glbPath = glbPaths.find((p) => !fs.existsSync(p)) ?? glbPaths[glbPaths.length - 1];
      if (glbPaths.every((p) => fs.existsSync(p))) {
        for (const p of glbPaths) {
          if (!glbNodeCache.has(p)) glbNodeCache.set(p, extractGlbNodeNames(p));
        }
        const glbNodes = new Set(glbPaths.flatMap((p) => [...glbNodeCache.get(p)]));
        glbVerified = true;
        for (const id of visibleSet) {
          if (!glbNodes.has(id)) {
            errors.push(`${pfx}: visibleParts node "${id}" does NOT exist in ${modelEntry.asset.file}`);
          }
        }
        for (const id of contextSet) {
          if (!glbNodes.has(id)) {
            errors.push(`${pfx}: contextParts node "${id}" does NOT exist in ${modelEntry.asset.file}`);
          }
        }
      } else if (requireGlb) {
        errors.push(
          `${pfx}: --require-glb specified, but staged GLB is missing at ${glbPath}`
        );
      }
    }

    summary.push({
      figureKey: figKey,
      viewType: fig.viewType ?? 'individual',
      sourceFigure: fig.sourceLocator?.figure,
      title: fig.title,
      visibleParts: visibleSet.size,
      contextParts: contextSet.size,
      items: fig.items?.length ?? 0,
      modeledItems: modeledCount,
      catalogOnlyItems: catalogOnlyCount,
      glbVerified,
    });
  }

  return { errors, summary };
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const requireGlb = process.argv.includes('--require-glb');
  const { errors, summary } = validateIpcFigures({ requireGlb });
  if (errors.length > 0) {
    console.error('IPC figure crosswalk validation FAILED:');
    for (const e of errors) console.error(`  - ${e}`);
    process.exit(1);
  }
  console.log(`IPC figure crosswalk validation PASSED (${summary.length} figures):`);
  for (const s of summary) {
    console.log(
      `  - ${s.figureKey}: ${s.visibleParts} visible + ${s.contextParts} context nodes, ${s.items} items (${s.modeledItems} modeled, ${s.catalogOnlyItems} catalog-only), GLB verified=${s.glbVerified}`
    );
  }
}
