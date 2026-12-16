/** Distance from a point to the nearest of a mesh's triangles (nine numbers each), in the mesh's units. */
export function surfaceDistance(point, triangles) {
  let best = Infinity;
  for (let i = 0; i < triangles.length; i += 9) {
    const d = triangleDistanceSq(point, triangles, i);
    if (d < best) best = d;
  }
  return Math.sqrt(best);
}

// Closest point on a triangle by its Voronoi regions (Ericson, Real-Time Collision Detection, 5.1.5).
function triangleDistanceSq(p, t, i) {
  const abx = t[i + 3] - t[i], aby = t[i + 4] - t[i + 1], abz = t[i + 5] - t[i + 2];
  const acx = t[i + 6] - t[i], acy = t[i + 7] - t[i + 1], acz = t[i + 8] - t[i + 2];
  const apx = p[0] - t[i], apy = p[1] - t[i + 1], apz = p[2] - t[i + 2];
  const d1 = abx * apx + aby * apy + abz * apz;
  const d2 = acx * apx + acy * apy + acz * apz;
  let v = 0;
  let w = 0;
  if (!(d1 <= 0 && d2 <= 0)) {
    const d3 = d1 - (abx * abx + aby * aby + abz * abz);
    const d4 = d2 - (acx * abx + acy * aby + acz * abz);
    const d5 = d1 - (abx * acx + aby * acy + abz * acz);
    const d6 = d2 - (acx * acx + acy * acy + acz * acz);
    const vc = d1 * d4 - d3 * d2;
    const vb = d5 * d2 - d1 * d6;
    const va = d3 * d6 - d5 * d4;
    if (d3 >= 0 && d4 <= d3) {
      v = 1;
    } else if (vc <= 0 && d1 >= 0 && d3 <= 0) {
      v = d1 / (d1 - d3);
    } else if (d6 >= 0 && d5 <= d6) {
      w = 1;
    } else if (vb <= 0 && d2 >= 0 && d6 <= 0) {
      w = d2 / (d2 - d6);
    } else if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) {
      w = (d4 - d3) / (d4 - d3 + (d5 - d6));
      v = 1 - w;
    } else {
      const sum = va + vb + vc;
      if (sum !== 0) {
        v = vb / sum;
        w = vc / sum;
      }
    }
  }
  const dx = apx - v * abx - w * acx;
  const dy = apy - v * aby - w * acy;
  const dz = apz - v * abz - w * acz;
  return dx * dx + dy * dy + dz * dz;
}
