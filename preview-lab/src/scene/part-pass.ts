import * as THREE from 'three';
import { BATCH_SOURCE_LAYER } from './draw-batcher.ts';

/** Off-screen renders of single parts, for Missing Parts: its tray pictures and "can this be seen from here?". */

/** The part being dragged is drawn on this layer, after everything else. The batcher uses layer 1. */
export const HELD_LAYER = 2;

const PROBE_SIZE = 160;

/** Runs `draw` with batches, lines and the background out of the way, and puts everything back. */
function withSourceMeshes(renderer: THREE.WebGLRenderer, scene: THREE.Scene, draw: (meshes: THREE.Mesh[]) => void): void {
  const visible = new Map<THREE.Object3D, boolean>();
  const meshes: THREE.Mesh[] = [];
  scene.traverse((object) => {
    const kind = object as THREE.Object3D & { isMesh?: boolean; isLine?: boolean; isBatchedMesh?: boolean };
    if (!kind.isMesh && !kind.isLine) return;
    visible.set(object, object.visible);
    if (kind.isMesh && !kind.isBatchedMesh) meshes.push(object as THREE.Mesh);
    else object.visible = false;
  });
  const { background, onBeforeRender, overrideMaterial } = scene;
  const clear = renderer.getClearColor(new THREE.Color());
  const alpha = renderer.getClearAlpha();
  const { autoClear } = renderer;
  scene.background = null;
  scene.onBeforeRender = () => {};
  renderer.autoClear = false;
  try {
    draw(meshes);
  } finally {
    for (const [object, was] of visible) object.visible = was;
    scene.background = background;
    scene.onBeforeRender = onBeforeRender;
    scene.overrideMaterial = overrideMaterial;
    renderer.autoClear = autoClear;
    renderer.setRenderTarget(null);
    renderer.setClearColor(clear, alpha);
  }
}

function sphereOf(meshes: readonly THREE.Mesh[]): THREE.Sphere {
  const box = new THREE.Box3();
  for (const mesh of meshes) box.expandByObject(mesh);
  return box.getBoundingSphere(new THREE.Sphere());
}

function seeSources(camera: THREE.Camera): void {
  camera.layers.set(0);
  camera.layers.enable(BATCH_SOURCE_LAYER);
}

/**
 * The share of a part, at its mount, that nothing covers from the camera. The part is drawn white
 * against everything else in black, then on its own, and the white pixels are compared.
 */
export function visibleShare(
  renderer: THREE.WebGLRenderer,
  scene: THREE.Scene,
  camera: THREE.Camera,
  part: readonly THREE.Mesh[],
  ignore: ReadonlySet<THREE.Mesh>
): number {
  const sphere = sphereOf(part);
  const distance = camera.position.distanceTo(sphere.center);
  // Right up against the part there is nothing left to be in the way.
  if (distance <= sphere.radius) return 1;
  const fov = Math.min(120, 2.2 * THREE.MathUtils.radToDeg(Math.asin(sphere.radius / distance)));
  const eye = new THREE.PerspectiveCamera(fov, 1, distance * 0.005, distance + sphere.radius * 4);
  eye.position.copy(camera.position);
  eye.up.copy(camera.up);
  eye.lookAt(sphere.center);
  eye.updateMatrixWorld();
  seeSources(eye);

  const target = new THREE.WebGLRenderTarget(PROBE_SIZE, PROBE_SIZE);
  const white = new THREE.MeshBasicMaterial({ color: 0xffffff, side: THREE.DoubleSide, toneMapped: false });
  const black = new THREE.MeshBasicMaterial({ color: 0x000000, side: THREE.DoubleSide, toneMapped: false });
  const pixels = new Uint8Array(PROBE_SIZE * PROBE_SIZE * 4);
  const chosen = new Set(part);
  let share = 0;
  withSourceMeshes(renderer, scene, (meshes) => {
    const count = () => {
      renderer.readRenderTargetPixels(target, 0, 0, PROBE_SIZE, PROBE_SIZE, pixels);
      let white = 0;
      for (let i = 0; i < pixels.length; i += 4) if (pixels[i] > 128) white += 1;
      return white;
    };
    renderer.setRenderTarget(target);
    renderer.setClearColor(0x000000, 1);
    renderer.clear();
    const inTheWay = meshes.filter((mesh) => mesh.visible && !chosen.has(mesh) && !ignore.has(mesh));
    for (const mesh of meshes) mesh.visible = false;
    for (const mesh of inTheWay) mesh.visible = true;
    scene.overrideMaterial = black;
    renderer.render(scene, eye);
    for (const mesh of inTheWay) mesh.visible = false;
    for (const mesh of part) mesh.visible = true;
    scene.overrideMaterial = white;
    renderer.render(scene, eye);
    const showing = count();
    renderer.clear();
    renderer.render(scene, eye);
    share = showing / Math.max(1, count());
  });
  target.dispose();
  white.dispose();
  black.dispose();
  return share;
}

const decode = (v: number) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
const encode = (v: number) => (v <= 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055);

/** A PNG of one part alone on a clear ground, in the colours and light of the scene. */
export function partPicture(
  renderer: THREE.WebGLRenderer,
  scene: THREE.Scene,
  part: readonly THREE.Mesh[],
  direction: THREE.Vector3,
  size: number
): string {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const context = canvas.getContext('2d');
  if (!context) return '';
  const sphere = sphereOf(part);
  const camera = new THREE.PerspectiveCamera(28, 1, sphere.radius * 0.05, sphere.radius * 20);
  camera.position
    .copy(sphere.center)
    .addScaledVector(direction.clone().normalize(), (sphere.radius / Math.sin(THREE.MathUtils.degToRad(14))) * 0.9);
  camera.lookAt(sphere.center);
  camera.updateMatrixWorld();
  seeSources(camera);

  const target = new THREE.WebGLRenderTarget(size, size, { colorSpace: THREE.SRGBColorSpace, samples: 4 });
  const pixels = new Uint8Array(size * size * 4);
  withSourceMeshes(renderer, scene, (meshes) => {
    for (const mesh of meshes) mesh.visible = false;
    for (const mesh of part) mesh.visible = true;
    renderer.setRenderTarget(target);
    renderer.setClearColor(0x000000, 0);
    renderer.clear();
    renderer.render(scene, camera);
    renderer.readRenderTargetPixels(target, 0, 0, size, size, pixels);
  });
  target.dispose();

  const image = context.createImageData(size, size);
  for (let y = 0; y < size; y += 1) {
    for (let x = 0; x < size; x += 1) {
      const from = ((size - 1 - y) * size + x) * 4;
      const to = (y * size + x) * 4;
      const alpha = pixels[from + 3] / 255;
      if (alpha <= 0) continue;
      // Edge pixels were averaged with the clear ground; take that back out of the colour.
      for (let c = 0; c < 3; c += 1) {
        image.data[to + c] = 255 * encode(Math.min(1, decode(pixels[from + c] / 255) / alpha));
      }
      image.data[to + 3] = pixels[from + 3];
    }
  }
  context.putImageData(image, 0, 0);
  return canvas.toDataURL('image/png');
}
