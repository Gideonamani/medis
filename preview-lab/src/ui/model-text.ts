import type { DevelopmentStatus, ModelCategory, PreviewModelEntry } from '../types/registry.ts';

const KIND: Record<ModelCategory, string> = {
  'Powerplant Installation': 'Powerplant',
  'Piston Engine': 'Engine',
  Subassembly: 'Subassembly',
  'Accessory Component': 'Accessory',
};

/** The registry names carry their kind ("… Engine"); lists show the kind on its own line. */
export function shortName(model: PreviewModelEntry): string {
  return model.name.replace(/\s+(Installation|Engine|Study|Cutaway)$/, '');
}

/** "C172P (S/N …) · Lycoming O-320-D2J" → "O-320-D2J" for installations, the description for engines. */
export function shortDetail(model: PreviewModelEntry): string {
  const parts = model.designation.split('·').map((part) => part.trim());
  if (model.category === 'Accessory Component') return parts[0].replace(/^Bendix\s+/, '');
  return parts[parts.length - 1].replace(/^(Lycoming|Left)\s+/, '').replace(/\s*\([^)]*\)$/, '');
}

/** A sectioned model says so ("Bendix S-20 Magneto Cutaway"); a whole accessory reads as an accessory. */
export function kindLine(model: PreviewModelEntry): string {
  const kind = /\sCutaway$/.test(model.name) ? 'Cutaway' : KIND[model.category];
  return `${kind} · ${shortDetail(model)}`;
}

const STATUS: Record<DevelopmentStatus, { tone: string; mark: string }> = {
  Experimental: { tone: 'exp', mark: '<circle cx="8" cy="8" r="6" stroke-dasharray="2.6 2.1"/>' },
  'Under Review': { tone: 'rev', mark: '<circle cx="8" cy="8" r="6"/><path d="M8 4.5a3.5 3.5 0 0 1 0 7Z" fill="currentColor"/>' },
  Validated: { tone: 'val', mark: '<circle cx="8" cy="8" r="6"/><path d="M8 8V4.5A3.5 3.5 0 1 1 4.5 8Z" fill="currentColor"/>' },
  Released: { tone: 'rel', mark: '<circle cx="8" cy="8" r="6"/><circle cx="8" cy="8" r="3.5" fill="currentColor"/>' },
};

export function statusLine(status: DevelopmentStatus): string {
  const { tone, mark } = STATUS[status];
  return `<span class="status-line status-${tone}"><svg width="12" height="12" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">${mark}</svg>${status}</span>`;
}
