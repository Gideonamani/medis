import { isCanonicalSystemId } from '../selection/system-taxonomy.ts';
import { canonicalSystemPartIds } from '../selection/hierarchy-resolver.ts';
import type { EngineeringHierarchy } from '../types/viewer.ts';
import type { PreviewModelEntry } from '../types/registry.ts';

// Only offer the opposite architecture, with the matching installation scope first.
const engines = new Map([
  ['c172p-o320-d2j-installation', { injected: false, installed: true }],
  ['lycoming-o320-d2j', { injected: false, installed: false }],
  ['lycoming-io320-b1a', { injected: true, installed: false }],
  ['pa30-io320-b1a-left', { injected: true, installed: true }],
]);

export function comparisonTargets(models: readonly PreviewModelEntry[], source: string, system: string) {
  const from = engines.get(source);
  if (!from || !isCanonicalSystemId(system)) return [];
  return models.flatMap(model => {
    const to = engines.get(model.id);
    if (!to || to.injected === from.injected) return [];
    const query = new URLSearchParams({ compare: system, from: source });
    return [{ name: model.name, hash: `#/viewer/${model.id}?${query}`, matched: to.installed === from.installed }];
  }).sort((a, b) => Number(b.matched) - Number(a.matched));
}

export function resolveComparison(target: string, params: URLSearchParams, hierarchy: EngineeringHierarchy) {
  const id = params.get('compare');
  const from = engines.get(params.get('from') ?? '');
  const to = engines.get(target);
  if (params.size !== 2 || !isCanonicalSystemId(id) || !from || !to || from.injected === to.injected) return null;
  const carb = 'O-320-D2J (carburetor)';
  const injection = 'IO-320-B1A (fuel injection)';
  const note = to.injected ? `${carb} → ${injection}` : `${injection} → ${carb}`;
  return { id, note, ids: canonicalSystemPartIds(hierarchy, id) };
}
