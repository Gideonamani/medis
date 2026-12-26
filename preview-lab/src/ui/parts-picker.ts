// The parts panel: what its picker offers, and how its sheet makes room for a phone's keyboard.

/** What the picker says is in hand: the size of thing a tap selects, or taking the model apart in layers. */
export type PartsPick = 'part' | 'subassembly' | 'system' | 'teardown';

export const PARTS_PICKS: ReadonlyArray<{ id: PartsPick; label: string; title: string }> = [
  { id: 'part', label: 'Part', title: 'Part Selection' },
  { id: 'subassembly', label: 'Assembly', title: 'Assembly Selection' },
  { id: 'system', label: 'System', title: 'System Selection' },
  { id: 'teardown', label: 'Teardown', title: 'Teardown Interaction' },
];

/** The remembered pick, or Part where nothing is remembered or this model has no teardown layers. */
export function openingPick(saved: string | null, hasTeardown: boolean): PartsPick {
  const pick = PARTS_PICKS.find((p) => p.id === saved)?.id ?? 'part';
  return pick === 'teardown' && !hasTeardown ? 'part' : pick;
}

/** The filter's button: there only while something is hidden, as otherwise it would change nothing. */
export function visibleFilter(total: number, showing: number): { offered: boolean; label: string } {
  return { offered: showing < total, label: `Visible (${showing.toLocaleString('en-US')})` };
}

/** The shortest the sheet goes, which still leaves room for a couple of parts. */
export const PARTS_SHEET_MIN = 280;

/**
 * How much of the page a phone's keyboard covers, and the sheet height that fits above it. Null when
 * there is no keyboard: browsers' own bars come and go by less, and a pinched page is not a keyboard.
 */
export function keyboardRoom(
  pageHeight: number,
  visibleHeight: number,
  scale: number
): { covered: number; sheet: number } | null {
  const covered = Math.round(pageHeight - visibleHeight);
  if (Math.abs(scale - 1) > 0.01 || covered < 120) return null;
  return { covered, sheet: Math.round(Math.max(PARTS_SHEET_MIN, visibleHeight * 0.6)) };
}
