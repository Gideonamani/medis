/** Every feature anchor must lie on the surface of the part in the published model it is written for. */
import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { findNode, modelFiles, nodeTriangles, readGlb } from '../scripts/glb-read.mjs';
import { surfaceDistance } from '../scripts/surface-distance.mjs';
import { meshBounds, placeFits } from '../scripts/feature-bounds.mjs';
import { placesInMesh } from '../src/features/feature-layout.ts';
import { readFeatureSheets } from '../scripts/validate-features.mjs';

const registry = JSON.parse(readFileSync(new URL('../registry/models.json', import.meta.url), 'utf8'));
// Where the models have just been fetched (CI), a missing file is a failure, never a skip.
const required = process.env.MEDIS_REQUIRE_MODELS === '1';
/** Metres. The rim of a slanted oil hole is up to 0.4 mm from the point written for it. */
const TOLERANCE = 0.0006;

/** The points a place says are on the surface: its spots, or eight round its ring. */
function samples(place) {
  if (!place.ring) return place.points.map((spot) => spot.at);
  const { center, axis, radius } = place.ring;
  const unit = (v) => v.map((c) => c / Math.hypot(...v));
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const n = unit(axis);
  const u = unit(cross(n, Math.abs(n[0]) < 0.9 ? [1, 0, 0] : [0, 1, 0]));
  const v = cross(n, u);
  return Array.from({ length: 8 }, (_, i) => {
    const a = (i / 8) * Math.PI * 2 + 0.13;
    return center.map((c, k) => c + radius * (u[k] * Math.cos(a) + v[k] * Math.sin(a)));
  });
}

for (const { name, sheet } of readFeatureSheets()) {
  for (const { model, partId } of sheet.appliesTo) {
    const entry = registry.models.find((m) => m.id === model);
    // the model's own file and, for an engine of a split family library, the base it is drawn with
    const files = modelFiles(entry).map((name) => fileURLToPath(new URL(`../public/assets/models/${name}`, import.meta.url)));
    const file = files[files.length - 1];
    test(
      `${name}: anchors lie on ${partId} in ${model}`,
      { skip: !required && !files.every(existsSync) && 'model not downloaded: npm run fetch:assets' },
      async () => {
        assert.ok(files.length && files.every(existsSync), `${modelFiles(entry).join(' or ')} is missing: the asset fetch did not bring it`);
        const [glb, node] = files.map((f) => readGlb(f)).map((g) => [g, findNode(g, partId)]).find(([, n]) => n) ?? [];
        assert.ok(node, `no node "${partId}" in ${model}`);
        const triangles = await nodeTriangles(glb, node);
        const bounds = meshBounds(triangles);
        const off = [];
        for (const feature of sheet.features) {
          for (const place of placesInMesh(feature, bounds.max[0])) {
            assert.ok(placeFits(place, bounds, TOLERANCE), `${feature.id} exceeds ${partId} bounds in ${model}`);
            for (const point of samples(place)) {
              const distance = surfaceDistance(point, triangles);
              if (distance > TOLERANCE) off.push(`${feature.id} ${point} is ${(distance * 1000).toFixed(2)} mm off`);
            }
          }
        }
        assert.deepEqual(off.slice(0, 5), [], `${off.length} anchors are off the surface`);
      }
    );
  }
}
