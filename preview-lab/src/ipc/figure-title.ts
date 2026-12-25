/** "Figure 4 — Crankshaft Assembly" is Figure 4, the crankshaft assembly; a combined view, "Power Section — Crankcase,
 * Crankshaft & Camshaft", has no number and goes by its first words. */
export function figureTitle(title: string): { name: string; figure: string | null } {
  const [first, rest] = title.split(/\s*—\s*/);
  return rest && /^Figure\b/.test(first) ? { name: rest, figure: first } : { name: first, figure: null };
}
