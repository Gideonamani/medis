/**
 * Labels and leader lines drawn over the 3D view for one part's features. Follows the part as the
 * camera moves and as a motion moves it: `update` runs after each rendered frame.
 */
import * as THREE from 'three';
import type { FeaturePlace } from '../types/features.ts';
import {
  anchorCandidates,
  layoutLabels,
  pickAnchor,
  visibleArcs,
  type AnchorCandidate,
  type LabelArea,
  type LabelRequest,
  type LabelSide,
} from './feature-layout.ts';

export interface OverlayFeature {
  id: string;
  label: string;
  colour: string;
  places: FeaturePlace[];
}

export interface OverlayState {
  /** The mesh whose coordinates the anchors are written in. */
  mesh: THREE.Mesh;
  features: OverlayFeature[];
  /** The feature being studied: every place of it is marked. */
  activeId: string | null;
}

export interface OverlayView {
  /** The camera's position and target in the world. */
  camera(): { pos: [number, number, number]; target: [number, number, number]; orthographic: boolean } | null;
  project(point: THREE.Vector3): { x: number; y: number; visible: boolean };
  isCutAway(point: THREE.Vector3): boolean;
  /** The part of the stage that labels may use. */
  area(): LabelArea;
}

/** Pixels two anchor dots want between them. */
const DOT_ROOM = 24;

const escapeAttribute = (text: string) => text.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;');
const xy = (p: { x: number; y: number }) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`;

export class FeatureOverlay {
  private readonly view: OverlayView;
  private readonly root: HTMLElement;
  private readonly lines: SVGSVGElement;
  private readonly chips = new Map<string, HTMLButtonElement>();
  private readonly sides = new Map<string, LabelSide>();
  private readonly spots = new Map<string, string>();
  private state: OverlayState | null = null;
  /** The drawing now in the layer. `null` means unknown: the next `update` must draw, even if it draws nothing. */
  private drawn: string | null = '';

  /** Puts its layer into `stage`, above the canvas and below the floating controls. */
  constructor(stage: HTMLElement, before: Element | null, view: OverlayView) {
    this.view = view;
    this.root = document.createElement('div');
    this.root.className = 'v-features';
    this.root.hidden = true;
    this.lines = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    this.lines.setAttribute('class', 'v-leaders');
    this.lines.setAttribute('aria-hidden', 'true');
    this.root.append(this.lines);
    stage.insertBefore(this.root, before);
  }

  /** `null` takes the labels away. Returns whether anything on screen may need redrawing. */
  setState(state: OverlayState | null): boolean {
    if (!state && !this.state) return false;
    if (state?.mesh !== this.state?.mesh) {
      this.sides.clear();
      this.spots.clear();
    }
    this.state = state;
    const wanted = new Set(state?.features.map((f) => f.id));
    for (const [id, chip] of this.chips) {
      if (!wanted.has(id)) {
        chip.remove();
        this.chips.delete(id);
      }
    }
    for (const feature of state?.features ?? []) {
      let chip = this.chips.get(feature.id);
      if (!chip) {
        chip = document.createElement('button');
        chip.type = 'button';
        chip.className = 'v-chip';
        chip.dataset.act = 'feature-label';
        chip.dataset.id = feature.id;
        this.chips.set(feature.id, chip);
        this.root.append(chip);
      }
      chip.textContent = feature.label;
      chip.style.setProperty('--chip-colour', feature.colour);
      chip.classList.toggle('is-active', feature.id === state!.activeId);
      chip.classList.toggle('is-dim', state!.activeId !== null && feature.id !== state!.activeId);
      chip.setAttribute('aria-pressed', String(feature.id === state!.activeId));
    }
    this.root.hidden = !state;
    this.drawn = null;
    return true;
  }

  /** Where each label points, for checks in the browser. */
  describe(): Array<{ id: string; label: string; shown: boolean }> {
    return (this.state?.features ?? []).map((f) => ({
      id: f.id,
      label: f.label,
      shown: this.chips.get(f.id)?.hidden === false,
    }));
  }

  update(): void {
    const state = this.state;
    const camera = state && this.view.camera();
    if (!state || !camera) return;

    const { mesh } = state;
    mesh.updateWorldMatrix(true, false);
    const target = new THREE.Vector3(...camera.target);
    const eyeWorld = new THREE.Vector3(...camera.pos);
    // A parallel projection looks the same way at every point: put the eye a long way back.
    if (camera.orthographic) eyeWorld.sub(target).multiplyScalar(1000).add(target);
    const eye = mesh.worldToLocal(eyeWorld);

    const toScreen = (local: THREE.Vector3) => {
      const world = local.clone().applyMatrix4(mesh.matrixWorld);
      const screen = this.view.project(world);
      return { ...screen, visible: screen.visible && !this.view.isCutAway(world) };
    };

    const requests: LabelRequest[] = [];
    const anchors = new Map<string, { candidate: AnchorCandidate; all: AnchorCandidate[] }>();
    // Earlier features choose first; later ones look for a spot whose dot is not on top of theirs.
    const crowding = (c: AnchorCandidate) => {
      const at = toScreen(c.point);
      const nearest = Math.min(...requests.map((r) => Math.hypot(r.x - at.x, r.y - at.y)));
      return Math.max(0, 1 - nearest / DOT_ROOM);
    };
    for (const feature of state.features) {
      const all = anchorCandidates(feature.places, eye).filter((c) => toScreen(c.point).visible);
      const candidate = pickAnchor(all, eye, this.spots.get(feature.id), crowding);
      const chip = this.chips.get(feature.id)!;
      chip.hidden = !candidate;
      if (!candidate) continue;
      this.spots.set(feature.id, candidate.key);
      anchors.set(feature.id, { candidate, all });
      const screen = toScreen(candidate.point);
      requests.push({
        id: feature.id,
        x: screen.x,
        y: screen.y,
        width: chip.offsetWidth || 110,
        height: chip.offsetHeight || 28,
      });
    }

    const labels = layoutLabels(requests, this.view.area(), this.span(mesh), this.sides);
    const under: string[] = [];
    const over: string[] = [];
    for (const label of labels) {
      this.sides.set(label.id, label.side);
      const feature = state.features.find((f) => f.id === label.id)!;
      const chip = this.chips.get(label.id)!;
      chip.style.transform = `translate(${label.left.toFixed(1)}px, ${label.top.toFixed(1)}px)`;

      const active = state.activeId === label.id;
      const dim = state.activeId !== null && !active;
      const colour = escapeAttribute(feature.colour);
      const { candidate, all } = anchors.get(label.id)!;
      const from = {
        x: label.side === 'left' ? label.left + label.width : label.left,
        y: label.top + label.height / 2,
      };
      const elbow = { x: from.x + (label.side === 'left' ? 8 : -8), y: from.y };
      const path = `M${xy(from)} L${xy(elbow)} L${xy(label)}`;
      const group = dim ? ' opacity="0.35"' : '';
      under.push(`<g${group}><path class="v-leader-halo" d="${path}"/></g>`);
      over.push(
        `<g${group}><path class="v-leader-line" d="${path}" stroke="${colour}"${active ? ' stroke-width="2.5"' : ''}/></g>`
      );

      // A hollow dot: the spot is on a side that is turned away.
      const dot = (p: { x: number; y: number }, front: boolean, radius: number) =>
        front
          ? `<circle class="v-leader-dot" cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="${radius}" fill="${colour}"/>`
          : `<circle class="v-leader-dot is-behind" cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="${radius}" stroke="${colour}"/>`;
      over.push(`<g${group}>${dot(label, candidate.facing > 0, 4.5)}</g>`);

      if (!active) continue;
      for (const spot of all) {
        if (spot.facing > 0.05 && spot.key !== candidate.key) over.push(dot(toScreen(spot.point), true, 3.5));
      }
      for (const place of feature.places) {
        if (!place.ring) continue;
        for (const arc of visibleArcs(place.ring, eye)) {
          const points = arc.map(toScreen).filter((p) => p.visible);
          if (points.length > 1) {
            under.push(`<polyline class="v-ring" stroke="${colour}" points="${points.map(xy).join(' ')}"/>`);
          }
        }
      }
    }

    const markup = under.join('') + over.join('');
    if (markup !== this.drawn) {
      this.drawn = markup;
      this.lines.innerHTML = markup;
    }
  }

  dispose(): void {
    this.state = null;
    this.chips.clear();
    this.root.remove();
  }

  /** How far the part reaches across the stage, from the corners of its box. */
  private span(mesh: THREE.Mesh): { minX: number; maxX: number } {
    mesh.geometry.boundingBox ?? mesh.geometry.computeBoundingBox();
    const box = mesh.geometry.boundingBox!;
    let minX = Infinity;
    let maxX = -Infinity;
    const corner = new THREE.Vector3();
    for (let i = 0; i < 8; i += 1) {
      corner.set(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z);
      const { x } = this.view.project(corner.applyMatrix4(mesh.matrixWorld));
      minX = Math.min(minX, x);
      maxX = Math.max(maxX, x);
    }
    return { minX, maxX };
  }
}
