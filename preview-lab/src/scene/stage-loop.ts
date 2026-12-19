/** Seconds in playback order. Reversed actions have a descending window. */
export type StageLoop = readonly [number, number];

export function advanceStage(time: number, delta: number, [start, end]: StageLoop): number {
  const direction = Math.sign(end - start);
  const length = Math.abs(end - start);
  if (!length) return start;
  const elapsed = (time - start) * direction + Math.abs(delta);
  return start + direction * (Math.max(0, elapsed) % length);
}
