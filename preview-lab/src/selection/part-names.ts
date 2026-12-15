/**
 * Plain names for parts whose label was made mechanically from a CAD solid name.
 *
 * A bake that has no hand-written label for a solid writes the solid's name with `__` turned into ` · ` and `_`
 * into spaces, so a student taps a part and reads "Valvetrain · tappet body 72877 7" or
 * "Mount · MS20365-624C Firewall Mount Nut LL". This module turns such a name into what a parts list says:
 * the name in plain words ("Tappet body", "Firewall mount nut, lower left"), the part numbers on their own, and
 * the trailing counter kept as an ordinal so the viewer can say "7 of 8". Hand-written labels are left alone.
 *
 * Pure string functions, no Three.js, so the rules are unit-tested on real names.
 */

export interface CleanName {
  /** The name in plain words, sentence case, with no part numbers and no counter. */
  base: string;
  /** Part numbers found in the name, in the order they appear. */
  partNumbers: string[];
  /** A trailing counter ("fastener_4"), when the name had one. */
  ordinal?: number;
}

/** The label a bake writes when it has none of its own: `A__b_c` becomes `A · b c`. */
export function mechanicalLabel(rawId: string): string {
  return rawId.replace(/__/g, ' · ').replace(/_/g, ' ');
}

/** True when `label` is missing or is only the solid name spelt out, so a plain name may replace it. */
export function isMechanicalLabel(rawId: string, label: string | undefined): boolean {
  if (!label) return true;
  const squash = (s: string) => s.replace(/[\s·_]+/g, ' ').trim().toLowerCase();
  return squash(label) === squash(mechanicalLabel(rawId));
}

// Words that are modelling notes, not part of what the thing is called.
const DROP_WORDS = new Set(['study', 'envelope', 'style']);
// Aircraft or engine model tags that start some solid names; the viewer already says which model this is.
const MODEL_TAG_RE = /^(C172P|D2J|IO320|O320)$/i;

const WORDS: Record<string, string> = {
  lh: 'left',
  rh: 'right',
  l: 'left',
  r: 'right',
  fwd: 'forward',
  ll: 'lower left',
  lr: 'lower right',
  ul: 'upper left',
  ur: 'upper right',
  bnut: 'B-nut',
  acc: 'accessory',
  conrod: 'connecting rod',
  stbd: 'starboard',
  ext: 'external',
  prop: 'propeller',
};

/** A token that is a part number: has a digit and either a hyphen or is a long number, or is a letter-digit code. */
function isPartNumber(token: string): boolean {
  if (!/\d/.test(token)) return false;
  if (MODEL_TAG_RE.test(token)) return false; // C172P, D2J: the model, not a part
  if (/^(cyl\d+|s\d{1,2})$/i.test(token)) return false; // cylinder number, label stroke number
  if (/^\d+v$/i.test(token)) return false; // 28V
  if (/^\d{1,4}$/.test(token)) return false; // counters, angles, model numbers like Slick 4251
  if (/^[A-Z0-9]+(-[A-Z0-9+]+)+$/i.test(token) && /[0-9]/.test(token)) return true; // LW-18817-S, 0555213-4, 31C-15
  if (/^\d{5,}$/.test(token)) return true; // 72081
  if (/^[A-Z]{1,4}\d[A-Z0-9]{2,}$/.test(token)) return true; // REM38E, S1853, MS20365
  if (/^\d+[A-Z][A-Z0-9]*\d$/.test(token)) return true; // 21A21533
  return false;
}

function splitCamel(token: string): string[] {
  if (!/^[A-Za-z]+$/.test(token) || !/[a-z][A-Z]/.test(token)) return [token];
  return token.replace(/([a-z])([A-Z])/g, '$1 $2').split(' ');
}

/** Lower-case a plain capitalised word; keep acronyms (MZ, V) and codes as written. */
function caseWord(word: string): string {
  if (/^[A-Z][a-z]+$/.test(word)) return word.toLowerCase();
  return word;
}

/**
 * Cleans one name. Accepts a solid name (`Mount__MS20365-624C_Firewall_Mount_Nut_LL`) or its mechanical label;
 * the part before `__` / ` · ` is the assembly and is not included (use `cleanAssemblyName` for it).
 */
export function cleanPartName(raw: string): CleanName {
  let local = raw;
  const sep = raw.includes('__') ? '__' : raw.includes(' · ') ? ' · ' : null;
  if (sep) local = raw.slice(raw.indexOf(sep) + sep.length);
  return cleanWords(local, true);
}

/** Cleans an assembly prefix such as `PistonRod_Cyl4` ("Piston rod, cylinder 4") or `AccHousing`. */
export function cleanAssemblyName(raw: string): string {
  const c = cleanWords(raw, false);
  return [c.base, ...c.partNumbers].join(' ').trim();
}

function cleanWords(text: string, takeCounter: boolean): CleanName {
  let tokens = text
    .split(/[\s_]+/)
    .filter(Boolean)
    .flatMap(splitCamel);

  // "Cyl2" and "cyl 2" are both a cylinder number.
  tokens = tokens.flatMap((t) => {
    const m = /^cyl(\d)$/i.exec(t);
    return m ? ['cyl', m[1]] : [t];
  });

  while (tokens.length > 1 && MODEL_TAG_RE.test(tokens[0])) tokens.shift();

  // Part numbers come out first, wherever they stand; a "_00" right after one is its dash number.
  const partNumbers: string[] = [];
  const rest: string[] = [];
  let afterPartNumber = false;
  for (const [i, t] of tokens.entries()) {
    if (isPartNumber(t)) {
      partNumbers.push(t);
      afterPartNumber = true;
      continue;
    }
    // "S1053K24T27_00_Cabin..." carries a dash number; a zero-padded token at the very end is a counter
    // ("..._Cell_Cap_01", "AN960-416_01").
    const last = i === tokens.length - 1;
    if (afterPartNumber && !last && /^0\d?$/.test(t)) partNumbers[partNumbers.length - 1] += `-${t}`;
    else rest.push(t);
    afterPartNumber = false;
  }
  // Section or stroke numbers ("_s1") at the end say nothing to a reader.
  while (rest.length > 1 && /^s\d{1,2}$/i.test(rest[rest.length - 1])) rest.pop();

  let ordinal: number | undefined;
  // A name that is only a part number and a counter ("AN960-416_01") still has a counter.
  if (takeCounter && (rest.length > 1 || (rest.length === 1 && partNumbers.length > 0))) {
    const last = rest[rest.length - 1];
    const prev = rest[rest.length - 2] ?? '';
    // A small trailing integer is a counter, unless it is the cylinder's own number ("cyl 2").
    if (/^\d{1,2}$/.test(last) && Number(last) > 0 && Number(last) <= 24 && !/^cyl$/i.test(prev)) {
      ordinal = Number(last);
      rest.pop();
    }
  }

  const words: string[] = [];
  for (let i = 0; i < rest.length; i += 1) {
    const t = rest[i];
    if (DROP_WORDS.has(t.toLowerCase())) continue;
    if (/^cyl$/i.test(t) && /^\d$/.test(rest[i + 1] ?? '')) {
      // Cylinder number reads as its own clause: "Exhaust riser, cylinder 2 left forward".
      words.push(words.length ? ',cylinder' : 'cylinder');
      continue;
    }
    const mapped = WORDS[t.toLowerCase()];
    words.push(mapped ?? caseWord(t));
  }

  let base = words.join(' ').replace(/ ,/g, ', ').replace(/\s+/g, ' ').trim();
  if (!base) base = partNumbers.join(' ');
  base = base.charAt(0).toUpperCase() + base.slice(1);
  return { base, partNumbers, ordinal };
}

/**
 * Names for a whole model: each part's plain name, with "n of m" where several parts in the same assembly share a
 * name and carry counters. `parts` maps a part id to its assembly key and the label it has now.
 */
export function plainNames(
  parts: Iterable<{ id: string; assembly: string; label?: string }>
): Map<string, { label: string; partNumber?: string }> {
  const cleaned = new Map<string, { assembly: string; name: CleanName }>();
  const out = new Map<string, { label: string; partNumber?: string }>();
  for (const p of parts) {
    if (!isMechanicalLabel(p.id, p.label)) continue;
    cleaned.set(p.id, { assembly: p.assembly, name: cleanPartName(p.id) });
  }
  // How many share a name in one assembly: the larger of the distinct counters and the highest one, so a missing
  // one does not make "8 of 7" and two solids of one bolt do not count twice.
  const totals = new Map<string, { seen: Set<number>; top: number }>();
  for (const { assembly, name } of cleaned.values()) {
    if (name.ordinal === undefined) continue;
    const key = `${assembly}\u0000${name.base}`;
    const t = totals.get(key) ?? { seen: new Set<number>(), top: 0 };
    t.seen.add(name.ordinal);
    t.top = Math.max(t.top, name.ordinal);
    totals.set(key, t);
  }
  for (const [id, { assembly, name }] of cleaned) {
    const t = totals.get(`${assembly}\u0000${name.base}`);
    let label = name.base;
    if (name.ordinal !== undefined && t) {
      label = t.seen.size > 1 ? `${label} (${name.ordinal} of ${Math.max(t.seen.size, t.top)})` : `${label} (no. ${name.ordinal})`;
    }
    out.set(id, { label, partNumber: name.partNumbers.length ? name.partNumbers.join(', ') : undefined });
  }
  return out;
}

/** The part a decoration belongs to: `..._spin_on_canister_label_print_s4` belongs to `..._spin_on_canister`. */
export function decorationOwner(partId: string, exists: (id: string) => boolean): string | null {
  const m = /^(.+?)_label(?:_[A-Za-z0-9_]+)?$/.exec(partId);
  if (!m) return null;
  return exists(m[1]) ? m[1] : null;
}
