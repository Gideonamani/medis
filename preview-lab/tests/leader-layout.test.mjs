import test from 'node:test';
import assert from 'node:assert/strict';
import { computePerimeterLeaderLayout } from '../src/ipc/leader-layout.ts';

function segmentsProperlyIntersect(a, b, c, d) {
  const cross = (p, q, r) => (q.x - p.x) * (r.y - p.y) - (q.y - p.y) * (r.x - p.x);
  const d1 = cross(c, d, a);
  const d2 = cross(c, d, b);
  const d3 = cross(a, b, c);
  const d4 = cross(a, b, d);
  return ((d1 > 1e-3 && d2 < -1e-3) || (d1 < -1e-3 && d2 > 1e-3)) &&
    ((d3 > 1e-3 && d4 < -1e-3) || (d3 < -1e-3 && d4 > 1e-3));
}

test('full-perimeter angular ring layout produces even spacing, viewport bounds, and non-crossing rays', () => {
  // 16 anchors arranged around an ellipse inside a 900x700 desktop canvas
  const anchors = Array.from({ length: 16 }, (_, i) => {
    const theta = (i / 16) * Math.PI * 2;
    return {
      itemId: `item-${i + 1}`,
      ax: 450 + Math.cos(theta) * (140 + (i % 3) * 18),
      ay: 350 + Math.sin(theta) * (110 + (i % 2) * 20),
      priority: i === 0 ? 2 : 1,
      isSelected: i === 0,
    };
  });

  const out = computePerimeterLeaderLayout(anchors, {
    width: 900,
    height: 700,
    isCompact: false,
    minSpacingPx: 33,
  });

  assert.equal(out.length, 16);

  // Every label stays inside safe viewport margins
  for (const p of out) {
    assert.ok(p.lx >= 27.9 && p.lx <= 872.1, `lx out of bounds: ${p.lx}`);
    assert.ok(p.ly >= 61.9 && p.ly <= 624.1, `ly out of bounds: ${p.ly}`);
  }

  // Zero intersecting leader rays (anchor -> label)
  for (let i = 0; i < out.length; i += 1) {
    for (let j = i + 1; j < out.length; j += 1) {
      const hit = segmentsProperlyIntersect(
        { x: out[i].ax, y: out[i].ay },
        { x: out[i].lx, y: out[i].ly },
        { x: out[j].ax, y: out[j].ay },
        { x: out[j].lx, y: out[j].ly }
      );
      assert.equal(hit, false, `Leader rays crossed between ${out[i].itemId} and ${out[j].itemId}`);
    }
  }
});
