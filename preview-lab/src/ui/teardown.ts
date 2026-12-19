// The teardown stepper: how many layers are off, and what the next step takes away.

export interface TeardownStep {
  /** Layers taken off so far. */
  removed: number;
  total: number;
  canPutBack: boolean;
  canPeel: boolean;
  /** The layer the next step takes off, if there is one. The innermost layer stays in place. */
  next: number | null;
}

/** `layers` are the layer numbers in order, outermost first; `active` is the first one still on. */
export function teardownStep(layers: readonly number[], active: number | null): TeardownStep {
  const total = layers.length;
  const at = active === null ? 0 : layers.indexOf(active);
  const removed = Math.max(0, at);
  return {
    removed,
    total,
    canPutBack: removed > 0,
    canPeel: removed < total - 1,
    next: removed < total - 1 ? layers[removed] : null,
  };
}

/** The layer to hold as the first still on once `removed` layers are off; null when none are. */
export function layerAfter(layers: readonly number[], removed: number): number | null {
  const count = Math.max(0, Math.min(layers.length - 1, Math.round(removed)));
  return count === 0 ? null : layers[count];
}

export function teardownWords(step: TeardownStep, nextParts: number): { title: string; next: string } {
  return {
    title: `${step.removed} of ${step.total} layers removed`,
    next: step.next === null
      ? (step.total ? 'The innermost layer stays in place' : 'This model has no layers')
      // The model numbers its layers from 0; a person counts them from 1: after 3 are off, the next is the 4th.
      : `Next: layer ${step.removed + 1} · ${nextParts} ${nextParts === 1 ? 'part' : 'parts'}`,
  };
}
