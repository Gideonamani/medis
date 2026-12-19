import * as THREE from 'three';

const forward = new THREE.Vector3(0, 0, 1);

export class SurfacePings {
  private active: Array<{
    target: THREE.Object3D;
    point: THREE.Vector3;
    normal: THREE.Vector3;
    rings: THREE.Mesh<THREE.RingGeometry, THREE.MeshBasicMaterial>[];
    start: number;
  }> = [];

  get size() { return this.active.length; }

  spawn(scene: THREE.Scene, hit: THREE.Intersection, start: number) {
    if (!hit.face) return;
    if (this.size === 3) this.remove(0);
    const rings = [0xffce46, 0xffffff, 0xffce46].map(color => {
      const ring = new THREE.Mesh(new THREE.RingGeometry(0.91, 1, 64),
        new THREE.MeshBasicMaterial({
          color, transparent: true, depthWrite: false, side: THREE.DoubleSide,
          polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1,
          toneMapped: false,
        }));
      scene.add(ring);
      return ring;
    });
    this.active.push({
      target: hit.object, point: hit.object.worldToLocal(hit.point.clone()),
      normal: hit.face.normal.clone(), rings, start,
    });
  }

  update(now: number, camera: THREE.PerspectiveCamera | THREE.OrthographicCamera) {
    for (let i = this.size - 1; i >= 0; i--) {
      const { target, point, normal, rings, start } = this.active[i];
      const age = Math.max(0, now - start);
      if (age >= 2700) {
        this.remove(i);
        continue;
      }
      const center = target.localToWorld(point.clone());
      const axis = normal.clone().applyNormalMatrix(new THREE.Matrix3().getNormalMatrix(target.matrixWorld));
      const height = ("isPerspectiveCamera" in camera)
        ? 2 * center.distanceTo(camera.position) * Math.tan(camera.getEffectiveFOV() * Math.PI / 360)
        : (camera.top - camera.bottom) / camera.zoom;
      rings.forEach((ring, index) => {
        const progress = (age - index * 300) / 2100;
        ring.visible = progress >= 0 && progress < 1;
        if (!ring.visible) return;
        ring.position.copy(center).addScaledVector(axis, height * 0.0002);
        ring.quaternion.setFromUnitVectors(forward, axis);
        ring.scale.setScalar(height * (0.008 + 0.065 * progress));
        ring.material.opacity = 1 - progress;
      });
    }
  }

  clear() {
    while (this.size) this.remove(0);
  }

  private remove(index: number) {
    for (const ring of this.active.splice(index, 1)[0].rings) {
      ring.removeFromParent();
      ring.geometry.dispose();
      ring.material.dispose();
    }
  }
}
