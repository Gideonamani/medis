/**
 * Explore cards that were taken down, mapped to the card that replaced them,
 * so old links and bookmarks open the replacement instead of the first model.
 */
export const RETIRED_MODELS: Readonly<Record<string, string>> = {
  // Sectioned v0.2.0 study with no motions, replaced by the full magneto (issue #103).
  'bendix-s20-magneto-cutaway': 'bendix-s20-magneto',
  // The whole-parts card, merged into the carburetor now that the viewer does the sectioning (#388).
  'bendix-psh5bd-carburetor-parts': 'bendix-psh5bd-carburetor',
};

export function currentModelId(modelId: string): string {
  return Object.hasOwn(RETIRED_MODELS, modelId) ? RETIRED_MODELS[modelId] : modelId;
}
