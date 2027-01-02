/**
 * Where the perspective camera starts to see, in scene units. It moves out with the camera: the depth buffer's steps grow with the
 * square of the distance over this value, and with a fixed near plane they reached 1 to 3 mm on an aircraft laid out
 * on a phone. Two faces closer together than a step flicker through each other, such as a cowling's skin and the paint in it.
 */
export function nearPlane(modelRadius: number, distanceToTarget: number): number {
  return Math.max(modelRadius * 0.002, distanceToTarget * 0.02, 0.001);
}

/** The depth buffer's step at a distance, for its usual 24 bits and a far plane much further off. */
export function depthStep(distance: number, near: number): number {
  return (distance * distance) / (near * 2 ** 24);
}
