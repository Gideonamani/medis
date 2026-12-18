import type { VisualizationMode } from '../types/scene-state.ts';
import type { PerformanceDiagnostics, PresetViewId } from '../types/viewer.ts';
import { escapeHtml, formatMb } from './html.ts';
import { ISO_BASIS, markerMarkup, type OrientationMarker } from './orientation-marker.ts';
import { icons } from './icons.ts';
import { openSheet } from './sheet.ts';
import { showToast } from './toast.ts';

export const CAMERA_VIEWS: Array<{ id: PresetViewId; label: string }> = [
  { id: 'iso', label: 'Isometric' },
  { id: 'front', label: 'Front' },
  { id: 'rear', label: 'Rear' },
  { id: 'port', label: 'Left' },
  { id: 'starboard', label: 'Right' },
  { id: 'top', label: 'Top' },
  { id: 'bottom', label: 'Bottom' },
];

export const VIZ_MODES: Array<{ id: VisualizationMode; label: string }> = [
  { id: 'solid', label: 'Solid' },
  { id: 'xray', label: 'X-ray' },
  { id: 'lines', label: 'Lines' },
];

const row = (action: string, icon: string, title: string, note = '', value = '') => `
  <button class="menu-row" data-row="${action}">
    ${icon}
    <span class="menu-row-text">${title}${note ? `<small>${note}</small>` : ''}</span>
    ${value ? `<span class="menu-row-value">${value}</span>` : ''}
  </button>`;

export interface ViewOptions {
  viz: VisualizationMode;
  cameraLabel: string;
  sectionOn: boolean;
  isolated: boolean;
  canIsolate: boolean;
  fullscreen: boolean;
  marker: OrientationMarker;
  floor: boolean;
  focus: boolean;
  selectionDetails: boolean;
  tapToggle: boolean;
  hardwareVisible: boolean;
  canFilterHardware: boolean;
  onHardware: (on: boolean) => void;
  aboutHash: string;
  onViz: (mode: VisualizationMode) => void;
  onCamera: () => void;
  onSection: (on: boolean) => void;
  onIsolate: (on: boolean) => void;
  onReset: () => void;
  onGestures: () => void;
  onStats: () => void;
  onFullscreen: () => void;
  onMarker: (choice: OrientationMarker) => void;
  onFloor: (on: boolean) => void;
  onFocus: (on: boolean) => void;
  onSelectionDetails: (on: boolean) => void;
  onTapToggle: (on: boolean) => void;
}

/**
 * Everything the View panel offers, grouped. A phone's sheet explains each row; a computer's card
 * is one narrow column, with the explanation kept for the pointer resting on a row.
 */
/** A picture of each marker style, to choose between; the same look on any screen. */
function markerRow(current: OrientationMarker, card: boolean): string {
  const choice = (id: OrientationMarker, label: string, inside: string) => `
      <button class="v-marker-choice" data-row="marker" data-id="${id}" aria-pressed="${current === id}" aria-label="${label}" title="${label}">
        <svg viewBox="0 0 48 48" aria-hidden="true">${inside}</svg>
      </button>`;
  return `
    <div class="menu-row v-marker-row">
      <span class="menu-row-text">${card ? 'Marker' : 'Orientation marker'}${card ? '' : '<small>Off, axis dots or aircraft</small>'}</span>
      <span class="v-marker-choices" role="group" aria-label="Orientation marker">
        ${choice('off', 'Off', `<path d="M14 14l20 20M34 14L14 34" stroke="currentColor" stroke-width="3" stroke-linecap="round"/>`)}
        ${choice('axes', 'Axis dots', markerMarkup('axes', ISO_BASIS))}
        ${choice('aircraft', 'Aircraft', markerMarkup('aircraft', ISO_BASIS))}
      </span>
    </div>`;
}

export function viewMarkup(options: ViewOptions, card: boolean): string {
  const keys = window.matchMedia('(pointer: fine)').matches;
  const canToggleIsolate = options.canIsolate || options.isolated;
  const toggle = (action: string, title: string, note: string, on: boolean, disabled = false) => `
    <button class="menu-row" role="switch" aria-checked="${on}" data-row="${action}"${card ? ` title="${note}"` : ''} ${disabled ? 'disabled' : ''}>
      <span class="menu-row-text">${title}${card ? '' : `<small>${note}</small>`}</span>
      <span class="switch" aria-hidden="true"></span>
    </button>`;
  const action = (name: string, icon: string, title: string, value = icons.chevron(16)) =>
    card
      ? `<button class="menu-row" data-row="${name}"><span class="menu-row-text">${title}</span><span class="menu-row-value">${value}</span></button>`
      : row(name, icon, title, '', value);
  const group = (title: string) => `<h3 class="menu-group">${title}</h3>`;
  return `
    <div class="v-segmented" role="group" aria-label="Display">
      ${VIZ_MODES.map((m) => `<button data-row="viz" data-id="${m.id}" aria-pressed="${m.id === options.viz}">${m.label}</button>`).join('')}
    </div>
    <div class="menu-list">
      ${group('Model')}
      ${action('camera', icons.cube(22), 'Camera view', `${options.cameraLabel} ${icons.chevron(16)}`)}
      ${toggle('section', 'Section cut', 'Slice the model along one axis', options.sectionOn)}
      ${toggle('isolate', 'Isolate selection', canToggleIsolate ? 'Hide all but the selected part' : 'Select a part first', options.isolated, !canToggleIsolate)}
      ${toggle('hardware', 'Show hardware', 'Fasteners and seals', options.hardwareVisible, !options.canFilterHardware)}
      ${action('reset', icons.reset(22), 'Reset view', card ? icons.reset(18) : '')}
      ${group('On screen')}
      ${markerRow(options.marker, card)}
      ${toggle('floor', 'Floor grid', 'The squared ground under the model', options.floor)}
      ${toggle('fullscreen', 'Full screen', keys ? 'Only the model. Shortcut: F' : 'Only the model', options.fullscreen)}
      ${group(card ? 'Clicking' : 'Tapping')}
      ${toggle('focus', 'Focus mode', keys ? 'Move to list picks and isolated parts. Shortcut: C' : 'Move to list picks and isolated parts', options.focus)}
      ${toggle('details', 'Selection details', 'Show details for automatic selections. Select always opens details.', options.selectionDetails)}
      ${toggle(
        'tap-toggle',
        card ? 'Empty click hides controls' : 'Tap empty space to toggle controls',
        'Turn off during classroom presentations so stray taps leave the controls as they are',
        options.tapToggle
      )}
      ${group('More')}
      ${action('gestures', icons.help(22), 'How to move around')}
      <a class="menu-row" href="${options.aboutHash}">${card ? '' : icons.book(22)}<span class="menu-row-text">About this model</span>${card ? `<span class="menu-row-value">${icons.chevron(16)}</span>` : ''}</a>
      ${action('stats', icons.activity(22), 'Performance')}
    </div>`;
}

/** Does what a row of the View panel says. */
export function runViewAction(button: HTMLElement, options: ViewOptions): void {
  const action = button.dataset.row;
  const checked = button.getAttribute('aria-checked') === 'true';
  if (action === 'viz') options.onViz(button.dataset.id as VisualizationMode);
  else if (action === 'camera') options.onCamera();
  else if (action === 'section') options.onSection(!checked);
  else if (action === 'isolate') options.onIsolate(!checked);
  else if (action === 'reset') options.onReset();
  else if (action === 'gestures') options.onGestures();
  else if (action === 'stats') options.onStats();
  else if (action === 'fullscreen') options.onFullscreen();
  else if (action === 'marker') options.onMarker(button.dataset.id as OrientationMarker);
  else if (action === 'floor') options.onFloor(!checked);
  else if (action === 'focus') options.onFocus(!checked);
  else if (action === 'hardware') options.onHardware(!checked);
  else if (action === 'details') options.onSelectionDetails(!checked);
  else if (action === 'tap-toggle') options.onTapToggle(!checked);
}

export function openViewSheet(options: ViewOptions): void {
  const { body, close } = openSheet('View');
  body.innerHTML = viewMarkup(options, false);
  body.addEventListener('click', (event) => {
    const button = (event.target as HTMLElement).closest<HTMLButtonElement>('[data-row]');
    if (!button || button.disabled) return;
    // The display modes and the marker show their effect with the sheet still up; the rest close it.
    const choice = button.dataset.row;
    if (choice === 'viz' || choice === 'marker') {
      body
        .querySelectorAll(`[data-row="${choice}"]`)
        .forEach((b) => b.setAttribute('aria-pressed', String(b === button)));
    } else {
      close();
    }
    runViewAction(button, options);
  });
}

export function openCameraSheet(options: {
  current: PresetViewId | null;
  orthographic: boolean;
  renderThumbnails: (views: PresetViewId[]) => string[];
  onView: (view: PresetViewId) => void;
  onProjection: (orthographic: boolean) => void;
  onFit: () => void;
}): void {
  const { body, close } = openSheet('Camera view');
  body.innerHTML = `
    <div class="view-tiles">
      ${CAMERA_VIEWS.map(
        (v) => `
        <button class="view-tile" data-view="${v.id}" aria-pressed="${v.id === options.current}">
          <img alt="" /><span>${v.label}</span>
        </button>`
      ).join('')}
    </div>
    <div class="v-segmented" role="group" aria-label="Projection">
      <button data-ortho="0" aria-pressed="${!options.orthographic}">Perspective</button>
      <button data-ortho="1" aria-pressed="${options.orthographic}">Orthographic</button>
    </div>
    <p class="fine-print">Left and right are as seen from the pilot's seat.</p>
    <button class="text-button sheet-center" data-fit="1">Fit to screen</button>
  `;
  // Draw the pictures after the sheet is on screen, so opening it never feels slow.
  window.setTimeout(() => {
    if (!body.isConnected) return;
    const urls = options.renderThumbnails(CAMERA_VIEWS.map((v) => v.id));
    body.querySelectorAll('img').forEach((img, i) => {
      if (urls[i]) img.src = urls[i];
    });
  }, 60);
  body.addEventListener('click', (event) => {
    const target = event.target as HTMLElement;
    const tile = target.closest<HTMLButtonElement>('[data-view]');
    const projection = target.closest<HTMLButtonElement>('[data-ortho]');
    if (tile) {
      close();
      options.onView(tile.dataset.view as PresetViewId);
    } else if (projection) {
      options.onProjection(projection.dataset.ortho === '1');
      body
        .querySelectorAll('[data-ortho]')
        .forEach((b) => b.setAttribute('aria-pressed', String(b === projection)));
    } else if (target.closest('[data-fit]')) {
      close();
      options.onFit();
    }
  });
}

export function openShareSheet(options: {
  url: string;
  onSavePicture: () => void;
  onSaveScene: () => void;
}): void {
  const { body, close } = openSheet('Share this view');
  body.innerHTML = `
    <div class="menu-list">
      ${row('copy', icons.share(22), 'Copy link', 'Keeps the camera angle and selected part')}
      ${row('picture', icons.download(22), 'Save a picture', 'PNG of what you see')}
      ${row('scene', icons.layers(22), 'Save the scene file', 'JSON, for bug reports')}
    </div>
    <input class="share-url" type="text" readonly value="${escapeHtml(options.url)}" aria-label="Link to this view" hidden />
  `;
  body.addEventListener('click', async (event) => {
    const action = (event.target as HTMLElement).closest<HTMLElement>('[data-row]')?.dataset.row;
    if (action === 'copy') {
      try {
        await navigator.clipboard.writeText(options.url);
        close();
        showToast('Link copied');
      } catch {
        const input = body.querySelector<HTMLInputElement>('.share-url')!;
        input.hidden = false;
        input.select();
        showToast('Copy the link below');
      }
    } else if (action === 'picture') {
      close();
      options.onSavePicture();
    } else if (action === 'scene') {
      close();
      options.onSaveScene();
    }
  });
}

export function openPerformanceSheet(d: PerformanceDiagnostics, parts: number): void {
  const rows: Array<[string, string]> = [
    ['Download size', formatMb(d.fileTransferBytes)],
    ['Unpacked size', formatMb(d.fileDecodedBytes)],
    ['Load time', `${(d.loadTimeMs / 1000).toFixed(2)} s`],
    ['Parts', parts.toLocaleString()],
    ['Meshes', d.meshCount.toLocaleString()],
    ['Triangles', d.triangleCount.toLocaleString()],
    ['Draw calls', d.drawCalls.toLocaleString()],
    ['Frames per second', d.fps > 0 ? `${d.fps}` : 'Idle'],
    ['Textures / geometries', `${d.textureCount} / ${d.geometryCount}`],
    ['Graphics memory', `about ${d.estimatedGpuMb.toFixed(1)} MB`],
    ['Pixel ratio', `${d.pixelRatio.toFixed(2)}×`],
    ['Quality', escapeHtml(d.qualityTier)],
  ];
  openSheet('Performance').body.innerHTML = `
    <dl class="record">
      ${rows.map(([k, v]) => `<div class="record-row"><dt>${k}</dt><dd>${v}</dd></div>`).join('')}
    </dl>`;
}
