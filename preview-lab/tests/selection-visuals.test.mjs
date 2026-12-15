import { test } from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import {
  DARK_LINES_PALETTE,
  LIGHT_LINES_PALETTE,
  SelectionVisualManager,
} from '../src/selection/selection-manager.ts';

/** Two parts that share one loaded material, as most parts of a model do. */
function model() {
  const paint = new THREE.MeshStandardMaterial({ color: 0x808080 });
  const meshes = [new THREE.Mesh(new THREE.BoxGeometry(), paint), new THREE.Mesh(new THREE.BoxGeometry(), paint)];
  const parts = new Map(meshes.map((mesh, i) => [`p${i}`, { id: `p${i}`, meshes: [mesh] }]));
  const visuals = new SelectionVisualManager();
  visuals.attachHierarchy({ parts });
  return { paint, meshes, visuals };
}

test('a look is made once and reused, not copied again on each change', () => {
  const { paint, meshes, visuals } = model();
  visuals.setVisualizationMode('xray');
  const dimmed = meshes[0].material;
  assert.notEqual(dimmed, paint);
  assert.equal(meshes[1].material, dimmed);
  visuals.setSelection(['p0']);
  const picked = meshes[0].material;
  assert.notEqual(picked, dimmed);
  visuals.setSelection(['p1']);
  assert.equal(meshes[0].material, dimmed);
  assert.equal(meshes[1].material, picked);
  visuals.setSelection([]);
  visuals.setVisualizationMode('solid');
  assert.equal(meshes[0].material, paint);
  visuals.setVisualizationMode('xray');
  assert.equal(meshes[0].material, dimmed);
});

test('moving a section cut keeps the materials; ending it restores them', () => {
  const { paint, meshes, visuals } = model();
  const plane = new THREE.Plane(new THREE.Vector3(1, 0, 0), 0);
  visuals.setClippingPlanes([plane]);
  const cut = meshes[0].material;
  assert.deepEqual(cut.clippingPlanes, [plane]);
  plane.constant = 2;
  visuals.setClippingPlanes([plane]);
  assert.equal(meshes[0].material, cut);
  visuals.setClippingPlanes([]);
  assert.equal(meshes[0].material, paint);
});

test('lines mode renders opaque matte fill with polygonOffset and raycast-free edge overlays', () => {
  const { paint, meshes, visuals } = model();
  visuals.setLinesPalette(LIGHT_LINES_PALETTE);
  visuals.setVisualizationMode('lines');

  const fillMat = meshes[0].material;
  assert.notEqual(fillMat, paint);
  assert.equal(fillMat.polygonOffset, true);
  assert.equal(fillMat.wireframe, false);
  assert.equal(fillMat.color.getHex(), LIGHT_LINES_PALETTE.fill);

  const line0 = meshes[0].children.find((c) => c instanceof THREE.LineSegments);
  const line1 = meshes[1].children.find((c) => c instanceof THREE.LineSegments);
  assert.ok(line0 && line1);
  assert.equal(line0.visible, true);
  assert.equal(line0.material.color.getHex(), LIGHT_LINES_PALETTE.edge);

  // Edge overlays must never intercept pointer raycasts.
  const hits = [];
  line0.raycast(new THREE.Raycaster(), hits);
  assert.equal(hits.length, 0);

  // Selection highlights with accent edge color.
  visuals.setSelection(['p0']);
  assert.equal(line0.material.color.getHex(), LIGHT_LINES_PALETTE.selectedEdge);
  assert.equal(line1.material.color.getHex(), LIGHT_LINES_PALETTE.edge);

  // Section planes propagate to edge overlay materials as well as fills.
  const plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
  visuals.setClippingPlanes([plane]);
  assert.deepEqual(line0.material.clippingPlanes, [plane]);
  assert.deepEqual(line1.material.clippingPlanes, [plane]);

  // Theme palette updates both fill and edge ink colors.
  visuals.setLinesPalette(DARK_LINES_PALETTE);
  assert.equal(meshes[1].material.color.getHex(), DARK_LINES_PALETTE.fill);
  assert.equal(line1.material.color.getHex(), DARK_LINES_PALETTE.edge);
  assert.equal(line0.material.color.getHex(), DARK_LINES_PALETTE.selectedEdge);

  // Hiding a part hides its edge overlay; returning to solid hides all overlays.
  visuals.setVisibilityState({ hidden: new Set(['p1']), translucent: new Set(), isolated: null });
  assert.equal(line1.visible, false);
  visuals.setVisualizationMode('solid');
  assert.equal(line0.visible, false);
  visuals.dispose();
  assert.equal(meshes[0].children.length, 0);
});

test('setLinesPalette while in solid or xray mode preserves active non-line-art materials without disposing them', () => {
  const { meshes, visuals } = model();
  visuals.setLinesPalette(LIGHT_LINES_PALETTE);
  visuals.setVisualizationMode('xray');
  visuals.setSelection(['p0']);

  const selectedXrayMat = meshes[0].material;
  const dimmedXrayMat = meshes[1].material;
  let disposedCount = 0;
  const origDispose0 = selectedXrayMat.dispose.bind(selectedXrayMat);
  const origDispose1 = dimmedXrayMat.dispose.bind(dimmedXrayMat);
  selectedXrayMat.dispose = () => {
    disposedCount += 1;
    origDispose0();
  };
  dimmedXrayMat.dispose = () => {
    disposedCount += 1;
    origDispose1();
  };

  visuals.setLinesPalette(DARK_LINES_PALETTE);

  assert.equal(disposedCount, 0);
  assert.equal(meshes[0].material, selectedXrayMat);
  assert.equal(meshes[1].material, dimmedXrayMat);

  // Switching to lines mode afterwards still picks up the new dark palette.
  visuals.setVisualizationMode('lines');
  assert.equal(meshes[1].material.color.getHex(), DARK_LINES_PALETTE.fill);
});
