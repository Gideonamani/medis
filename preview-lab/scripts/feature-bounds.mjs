/** Bounds of the referenced mesh triangles in part-local metres. */
export function meshBounds(triangles) {
  if (!triangles.length || triangles.length % 9) throw new Error('Expected complete feature mesh triangles');
  const min = [Infinity, Infinity, Infinity];
  const max = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < triangles.length; i++) {
    const value = triangles[i];
    if (!Number.isFinite(value)) throw new Error('Non-finite feature mesh coordinate');
    const k = i % 3;
    min[k] = Math.min(min[k], value);
    max[k] = Math.max(max[k], value);
  }
  return { min, max };
}

/** Check the entire ring, including extrema between the surface samples. */
export function placeFits(place, bounds, tolerance) {
  const inside = (value, k, extent = 0) =>
    value - extent >= bounds.min[k] - tolerance && value + extent <= bounds.max[k] + tolerance;
  if (!place.ring) return place.points.every(({ at }) => at.every((value, k) => inside(value, k)));
  const { center, axis, radius } = place.ring;
  const length = Math.hypot(...axis);
  return center.every((value, k) => {
    // Project the coordinate direction into the ring plane.
    const extent = radius * (Math.hypot(axis[(k + 1) % 3], axis[(k + 2) % 3]) / length);
    return inside(value, k, extent);
  });
}
