/** Which engine goes in which aircraft (registry/applications.json), as the model page lists it. */
export interface ApplicationEngine {
  name: string;
  note: string;
  /** The engine's own model, when the Lab has one. */
  model?: string;
}

export interface ApplicationAircraft {
  maker: string;
  name: string;
  /** The engine our installation has, or the one the source lists for this aircraft. */
  engine: string;
  otherEngines?: string[];
  /** The installation's model. `planned` marks one the Lab does not list yet. */
  model?: string;
  planned?: boolean;
  source: string;
}

export interface Applications {
  schema: string;
  engines: ApplicationEngine[];
  aircraft: ApplicationAircraft[];
}

export interface PageItem {
  title: string;
  note: string;
  /** Set when the Lab lists this model, so the item is a link. */
  model?: string;
}

export interface PageGroup {
  title: string;
  /** A line under the title, for lists of things the Lab does not have. */
  intro?: string;
  items: PageItem[];
}

const INSTALLATION = 'Powerplant installation';

/** The groups for one model's page, and the sources behind them. Empty for a model with no known application. */
export function applicationGroups(data: Applications, modelId: string, listed: ReadonlySet<string>): { groups: PageGroup[]; sources: string[] } {
  const shown = (model?: string): string | undefined => (model && listed.has(model) ? model : undefined);
  const engineItem = (name: string): PageItem => {
    const engine = data.engines.find((e) => e.name === name)!;
    return { title: engine.name, note: engine.note, model: shown(engine.model) };
  };
  const link = (a: ApplicationAircraft): PageItem => ({ title: `${a.maker} ${a.name}`, note: INSTALLATION, model: a.model });
  const groups: PageGroup[] = [];
  const add = (title: string, items: PageItem[], intro?: string): void => {
    if (items.length) groups.push({ title, intro, items });
  };

  const engine = data.engines.find((e) => e.model === modelId);
  if (engine) {
    const uses = data.aircraft.filter((a) => a.engine === engine.name);
    add('Installed in', uses.filter((a) => shown(a.model)).map(link));
    add(
      'Also used on',
      uses.filter((a) => !shown(a.model)).map((a) => ({ title: a.maker, note: a.name })),
      'Aircraft not in the Lab yet.'
    );
    return { groups, sources: [...new Set(uses.map((a) => a.source))] };
  }

  const aircraft = data.aircraft.find((a) => a.model === modelId);
  if (!aircraft) return { groups, sources: [] };
  const own = engineItem(aircraft.engine);
  add('Engine', own.model ? [{ ...own, note: `${own.note} · See the engine on its own` }] : [own]);
  const others = (aircraft.otherEngines ?? []).map(engineItem);
  add('Other engines for this aircraft', others.filter((e) => e.model));
  add('Other engines for this aircraft', others.filter((e) => !e.model), 'FAA-approved, not in the Lab yet.');
  add('Same engine, other aircraft', data.aircraft.filter((a) => a !== aircraft && a.engine === aircraft.engine && shown(a.model)).map(link));
  return { groups, sources: [aircraft.source] };
}
