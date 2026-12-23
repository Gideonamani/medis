/** Seconds in playback order. Reversed actions have a descending window. */
export type StageLoop = readonly [number, number];

export function advanceStage(time: number, delta: number, [start, end]: StageLoop): number {
  const direction = Math.sign(end - start);
  const length = Math.abs(end - start);
  if (!length) return start;
  const elapsed = (time - start) * direction + Math.abs(delta);
  const offset = Math.max(0, elapsed) % length;
  // Decimal stage times can round an exact wrap to either side of the seam.
  // Keep the end exclusive without discarding genuine frame overshoot.
  const tolerance = 4 * Number.EPSILON * Math.max(Math.abs(start), Math.abs(end), elapsed);
  if (offset <= tolerance || length - offset <= tolerance) return start;
  return start + direction * offset;
}
