import type { EvidenceTier } from './registry.ts';
import type { ProjectionMode } from './scene-state.ts';

export type IpcEvidenceTier = EvidenceTier | 'unresolved';

export type IpcItemStatus = 'modeled' | 'catalog-only';

export type IpcViewStyle = 'shaded' | 'technical';

export type IpcViewType = 'individual' | 'combined';

export interface IpcSourceReference {
  section: string;
  figure: string;
  title: string;
  diagramPage: number;
  partsListPage: number;
}

export interface IpcSourceLocator {
  publication: string;
  revision: string;
  effectivity: string;
  section: string;
  figure: string;
  pages: string;
  driveArchiveId?: string;
  references?: IpcSourceReference[];
}

export interface IpcFigureScope {
  stationScale: number;
  label: string;
}

export interface IpcPrintCamera {
  projection?: ProjectionMode;
  pos: [number, number, number];
  target: [number, number, number];
  up: [number, number, number];
  zoom: number;
  notes?: string;
}

export interface IpcFigureItem {
  id: string;
  itemNumber: number;
  figureCallout: string;
  partNumber: string;
  nomenclature: string;
  indent?: number;
  qtyPerAssy: number | 'AR';
  modeledOccurrences?: number;
  /** Occurrences outside the representative station, counted once (needs `notes`). */
  offStationOccurrences?: number;
  /** Catalogued occurrences whose position no source shows, so they are not modeled (needs `notes`). */
  unlocatedQty?: number;
  /** One-assembly row whose nodes the exploded view deliberately separates (needs `notes`). */
  explodeSeparated?: boolean;
  glbNodeIds: string[];
  modeled: boolean;
  status: IpcItemStatus;
  fidelity?: 'variant' | 'substitute' | 'verify-pn';
  evidenceTier: IpcEvidenceTier;
  calloutAnchorNodeId?: string;
  notes?: string;
}

export interface IpcFigureV1 {
  schema: 'medis.ipc-figure/v1';
  v: 1;
  engineId: string;
  figureId: string;
  ataSection: string;
  viewType?: IpcViewType;
  title: string;
  subtitle?: string;
  summary?: string;
  disclaimer: string;
  sourceLocator: IpcSourceLocator;
  figureScope?: IpcFigureScope;
  printCamera: IpcPrintCamera;
  defaultExplode?: number;
  /** The surrounding engine starts shown: for a figure whose own parts mean little alone. */
  defaultContext?: boolean;
  visibleParts: string[];
  contextParts: string[];
  explodeOffsets: Record<string, [number, number, number]>;
  items: IpcFigureItem[];
}

export interface IpcQueryState {
  item?: string;
  explode?: number;
  style?: IpcViewStyle;
  callouts?: boolean;
  leaders?: boolean;
  context?: boolean;
  camera?: {
    pos: [number, number, number];
    target: [number, number, number];
    projection?: ProjectionMode;
  };
}
