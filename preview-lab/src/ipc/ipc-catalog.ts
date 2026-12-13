import fig01AlternatorMounting from '../../../engines/lycoming_o320_d2j/ipc/figures/fig01-alternator-mounting.json';
import fig02CrankcaseAssembly from '../../../engines/lycoming_o320_d2j/ipc/figures/fig02-crankcase-assembly.json';
import fig03CrankcaseRelated from '../../../engines/lycoming_o320_d2j/ipc/figures/fig03-crankcase-related-parts.json';
import fig04CrankshaftAssembly from '../../../engines/lycoming_o320_d2j/ipc/figures/fig04-crankshaft-assembly.json';
import fig05IdlersTachCamshaft from '../../../engines/lycoming_o320_d2j/ipc/figures/fig05-idlers-tach-camshaft.json';
import fig06CrankcaseAttaching from '../../../engines/lycoming_o320_d2j/ipc/figures/fig06-crankcase-attaching-parts.json';
import fig07ConnectingRods from '../../../engines/lycoming_o320_d2j/ipc/figures/fig07-connecting-rods-pistons-rings.json';
import fig08CylinderAssembly from '../../../engines/lycoming_o320_d2j/ipc/figures/fig08-cylinder-assembly.json';
import fig09ValveAssembly from '../../../engines/lycoming_o320_d2j/ipc/figures/fig09-valve-assembly.json';
import fig10CylinderRelated from '../../../engines/lycoming_o320_d2j/ipc/figures/fig10-cylinder-related-parts.json';
import fig11DrainTubesBaffles from '../../../engines/lycoming_o320_d2j/ipc/figures/fig11-drain-tubes-baffles.json';
import fig12IntakePipes from '../../../engines/lycoming_o320_d2j/ipc/figures/fig12-intake-pipes.json';
import fig13OilLevelGage from '../../../engines/lycoming_o320_d2j/ipc/figures/fig13-oil-level-gage.json';
import fig14OilSump from '../../../engines/lycoming_o320_d2j/ipc/figures/fig14-oil-sump-suction-screen.json';
import fig15AccessoryHousing from '../../../engines/lycoming_o320_d2j/ipc/figures/fig15-accessory-housing.json';
import fig16OilPumpAttaching from '../../../engines/lycoming_o320_d2j/ipc/figures/fig16-oil-pump-attaching-parts.json';
import fig17FuelPumpCover from '../../../engines/lycoming_o320_d2j/ipc/figures/fig17-fuel-pump-cover.json';
import fig18GovernorVacuum from '../../../engines/lycoming_o320_d2j/ipc/figures/fig18-governor-vacuum-covers.json';
import fig19OilFilterCooler from '../../../engines/lycoming_o320_d2j/ipc/figures/fig19-oil-filter-cooler-breather.json';
import fig20Carburetor from '../../../engines/lycoming_o320_d2j/ipc/figures/fig20-carburetor-assembly.json';
import fig21MagnetosHarnesses from '../../../engines/lycoming_o320_d2j/ipc/figures/fig21-magnetos-harnesses-plugs.json';
import fig22StarterMotor from '../../../engines/lycoming_o320_d2j/ipc/figures/fig22-starter-motor.json';
import powerSectionAssembly from '../../../engines/lycoming_o320_d2j/ipc/figures/power-section-assembly.json';
import cylinderPistonValve from '../../../engines/lycoming_o320_d2j/ipc/figures/cylinder-piston-valve.json';
import oilSumpCarburetorInduction from '../../../engines/lycoming_o320_d2j/ipc/figures/oil-sump-carburetor-induction.json';
import accessorySectionAssembly from '../../../engines/lycoming_o320_d2j/ipc/figures/accessory-section-assembly.json';
import ignitionSystem from '../../../engines/lycoming_o320_d2j/ipc/figures/ignition-system.json';
import type { IpcFigureV1, IpcQueryState, IpcViewStyle } from '../types/ipc.ts';
import { deserializeSceneStateFromParams, serializeSceneStateToParams } from '../state/scene-serializer.ts';

const ALL_IPC_FIGURES: IpcFigureV1[] = [
  // Individual 1:1 PC-O-320-D2J figures (all 22/22 figures in ATA order)
  fig01AlternatorMounting as unknown as IpcFigureV1,
  fig02CrankcaseAssembly as unknown as IpcFigureV1,
  fig03CrankcaseRelated as unknown as IpcFigureV1,
  fig04CrankshaftAssembly as unknown as IpcFigureV1,
  fig05IdlersTachCamshaft as unknown as IpcFigureV1,
  fig06CrankcaseAttaching as unknown as IpcFigureV1,
  fig07ConnectingRods as unknown as IpcFigureV1,
  fig08CylinderAssembly as unknown as IpcFigureV1,
  fig09ValveAssembly as unknown as IpcFigureV1,
  fig10CylinderRelated as unknown as IpcFigureV1,
  fig11DrainTubesBaffles as unknown as IpcFigureV1,
  fig12IntakePipes as unknown as IpcFigureV1,
  fig13OilLevelGage as unknown as IpcFigureV1,
  fig14OilSump as unknown as IpcFigureV1,
  fig15AccessoryHousing as unknown as IpcFigureV1,
  fig16OilPumpAttaching as unknown as IpcFigureV1,
  fig17FuelPumpCover as unknown as IpcFigureV1,
  fig18GovernorVacuum as unknown as IpcFigureV1,
  fig19OilFilterCooler as unknown as IpcFigureV1,
  fig20Carburetor as unknown as IpcFigureV1,
  fig21MagnetosHarnesses as unknown as IpcFigureV1,
  fig22StarterMotor as unknown as IpcFigureV1,
  // Combined multi-figure system views
  powerSectionAssembly as unknown as IpcFigureV1,
  cylinderPistonValve as unknown as IpcFigureV1,
  oilSumpCarburetorInduction as unknown as IpcFigureV1,
  accessorySectionAssembly as unknown as IpcFigureV1,
  ignitionSystem as unknown as IpcFigureV1,
];

export const DEFAULT_IPC_ENGINE_ID = 'lycoming-o320-d2j';

export function getAllIpcFigures(): IpcFigureV1[] {
  return ALL_IPC_FIGURES;
}

export function getIpcFiguresForEngine(engineId: string): IpcFigureV1[] {
  return ALL_IPC_FIGURES.filter((f) => f.engineId === engineId);
}

export function findIpcFigure(engineId: string, figureId?: string): IpcFigureV1 | null {
  const figs = getIpcFiguresForEngine(engineId);
  if (figs.length === 0) return null;
  if (!figureId) return figs[0];
  return figs.find((f) => f.figureId === figureId) ?? figs[0];
}

export function hasIpcForEngine(engineId: string): boolean {
  return ALL_IPC_FIGURES.some((f) => f.engineId === engineId);
}

/**
 * Parses deep-link IPC query parameters (`?item=4&explode=0.85&style=technical&callouts=1&leaders=1&context=0`)
 * alongside optional `medis.scene-state/v1` camera parameters (`cam`, `proj`).
 */
export function parseIpcQueryParams(engineId: string, params: URLSearchParams): IpcQueryState {
  const result: IpcQueryState = {};

  const itemRaw = params.get('item');
  if (itemRaw && itemRaw.trim().length > 0) {
    result.item = itemRaw.trim();
  }

  const explodeRaw = params.get('explode');
  if (explodeRaw !== null) {
    const val = Number(explodeRaw);
    if (Number.isFinite(val)) {
      result.explode = Math.max(0, Math.min(1, val));
    }
  }

  const styleRaw = params.get('style');
  if (styleRaw === 'shaded' || styleRaw === 'technical') {
    result.style = styleRaw as IpcViewStyle;
  }

  const calloutsRaw = params.get('callouts');
  if (calloutsRaw === '0' || calloutsRaw === 'false') {
    result.callouts = false;
  } else if (calloutsRaw === '1' || calloutsRaw === 'true') {
    result.callouts = true;
  }

  const leadersRaw = params.get('leaders');
  if (leadersRaw === '0' || leadersRaw === 'false') {
    result.leaders = false;
  } else if (leadersRaw === '1' || leadersRaw === 'true') {
    result.leaders = true;
  }

  const contextRaw = params.get('context');
  if (contextRaw === '1' || contextRaw === 'true') {
    result.context = true;
  } else if (contextRaw === '0' || contextRaw === 'false') {
    result.context = false;
  }

  const sceneState = deserializeSceneStateFromParams(engineId, params);
  if (sceneState?.camera) {
    result.camera = sceneState.camera;
  }

  return result;
}

/**
 * Builds a shareable deep-link URL `#/ipc/<engineId>/<figureId>?...` compatible with
 * `medis.scene-state/v1` camera parameters.
 */
export function buildIpcShareUrl(options: {
  baseHref: string;
  figure: IpcFigureV1;
  selectedItemNumber?: number | null;
  explode: number;
  style: IpcViewStyle;
  callouts: boolean;
  leaders?: boolean;
  context: boolean;
  camera?: {
    pos: [number, number, number];
    target: [number, number, number];
    projection?: 'perspective' | 'orthographic';
  };
}): string {
  const url = new URL(options.baseHref);
  const params = options.camera
    ? serializeSceneStateToParams({
        schema: 'medis.scene-state/v1',
        v: 1,
        model: options.figure.engineId,
        camera: options.camera,
      })
    : new URLSearchParams();

  if (options.selectedItemNumber !== null && options.selectedItemNumber !== undefined) {
    params.set('item', String(options.selectedItemNumber));
  }
  params.set('explode', String(Math.round(options.explode * 100) / 100));
  if (options.style !== 'shaded') params.set('style', options.style);
  if (!options.callouts) params.set('callouts', '0');
  if (options.leaders === false) params.set('leaders', '0');
  if (options.context) params.set('context', '1');

  url.search = '';
  url.hash = `#/ipc/${encodeURIComponent(options.figure.engineId)}/${encodeURIComponent(
    options.figure.figureId
  )}?${params.toString()}`;
  return url.toString();
}
