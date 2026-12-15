import * as THREE from 'three';

/** Slow at both ends. */
export function easeInOut(t: number): number {
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
}

const from = new THREE.Spherical();
const to = new THREE.Spherical();
const offset = new THREE.Vector3();

/**
 * Writes the view `t` of the way from one to another, going round the model as a drag would (turn
 * and tilt about the point looked at, the short way) rather than cutting straight across.
 */
export function orbitBetween(
  start: { position: THREE.Vector3; target: THREE.Vector3 },
  end: { position: THREE.Vector3; target: THREE.Vector3 },
  t: number,
  position: THREE.Vector3,
  target: THREE.Vector3
): void {
  from.setFromVector3(offset.copy(start.position).sub(start.target));
  to.setFromVector3(offset.copy(end.position).sub(end.target));
  const turn = THREE.MathUtils.euclideanModulo(to.theta - from.theta + Math.PI, Math.PI * 2) - Math.PI;
  offset.setFromSphericalCoords(
    THREE.MathUtils.lerp(from.radius, to.radius, t),
    THREE.MathUtils.lerp(from.phi, to.phi, t),
    from.theta + turn * t
  );
  target.lerpVectors(start.target, end.target, t);
  position.copy(target).add(offset);
}
