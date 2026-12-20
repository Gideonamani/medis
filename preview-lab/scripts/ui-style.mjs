// Checks that the app's stylesheets stay on the design system.
//
// Two things drifted in the past because nothing looked for them (the Present dock shipped native
// grey buttons and a hard-coded amber, see docs/preview-lab/DESIGN_SYSTEM.md):
//
//   colour         a colour written as a literal (hex, rgb(), hsl(), a named colour) instead of a token
//                  from theme.css, so it ignores the theme and the design file.
//   native-button  a `.something button` rule that never sets a background, so the browser's own
//                  grey button shows through.
//
// Existing breaches are listed in tests/ui-style-baseline.json so the check can start strict for new
// code. The list only shrinks. A deliberate literal that has a reason (a QR code needs a white
// ground) takes a comment on its line or the line above: /* ui-style-allow: reason */
//
// Run it on its own with `npm run check:ui`; it is also part of `npm test`.

import { readdirSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
export const UI_DIR = join(HERE, '..', 'src', 'ui');
export const BASELINE_FILE = join(HERE, '..', 'tests', 'ui-style-baseline.json');
// theme.css is where tokens are defined, so it is the one place a literal belongs.
export const IGNORED_FILES = new Set(['theme.css']);

const NAMED_COLOURS = (
  'aliceblue antiquewhite aqua aquamarine azure beige bisque black blanchedalmond blue blueviolet brown burlywood ' +
  'cadetblue chartreuse chocolate coral cornflowerblue cornsilk crimson cyan darkblue darkcyan darkgoldenrod darkgray ' +
  'darkgreen darkgrey darkkhaki darkmagenta darkolivegreen darkorange darkorchid darkred darksalmon darkseagreen ' +
  'darkslateblue darkslategray darkslategrey darkturquoise darkviolet deeppink deepskyblue dimgray dimgrey dodgerblue ' +
  'firebrick floralwhite forestgreen fuchsia gainsboro ghostwhite gold goldenrod gray green greenyellow grey honeydew ' +
  'hotpink indianred indigo ivory khaki lavender lavenderblush lawngreen lemonchiffon lightblue lightcoral lightcyan ' +
  'lightgoldenrodyellow lightgray lightgreen lightgrey lightpink lightsalmon lightseagreen lightskyblue lightslategray ' +
  'lightslategrey lightsteelblue lightyellow lime limegreen linen magenta maroon mediumaquamarine mediumblue ' +
  'mediumorchid mediumpurple mediumseagreen mediumslateblue mediumspringgreen mediumturquoise mediumvioletred ' +
  'midnightblue mintcream mistyrose moccasin navajowhite navy oldlace olive olivedrab orange orangered orchid ' +
  'palegoldenrod palegreen paleturquoise palevioletred papayawhip peachpuff peru pink plum powderblue purple ' +
  'rebeccapurple red rosybrown royalblue saddlebrown salmon sandybrown seagreen seashell sienna silver skyblue ' +
  'slateblue slategray slategrey snow springgreen steelblue tan teal thistle tomato turquoise violet wheat white ' +
  'whitesmoke yellow yellowgreen'
).split(' ');

const HEX = /#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![\w-])/;
const COLOUR_FUNCTION = /(?<![\w-])(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch)\(/i;
const NAMED = new RegExp(`(?<![\\w-])(?:${NAMED_COLOURS.join('|')})(?![\\w-])`, 'i');
// A button rule that sets any of these is giving the button its own look, and must give it a background too.
const LOOK_PROPERTY = /^(?:border(?:-radius|-color|-width)?|color|font-weight|font-size|padding(?:-inline|-block)?)$/;
// Named colours are only read as colours in properties that take one.
const COLOUR_PROPERTY =
  /^(?:--|color$|background|border|outline|fill$|stroke$|caret-color$|accent-color$|scrollbar-color$|column-rule|text-decoration|text-emphasis|.*shadow$)/;

/** Blank out comments but keep the newlines, so line numbers stay right. Collect allow markers. */
function stripComments(css) {
  const allowLines = new Set();
  const out = css.replace(/\/\*[\s\S]*?\*\//g, (comment, offset) => {
    if (/ui-style-allow:\s*\S/.test(comment)) {
      const first = css.slice(0, offset).split('\n').length;
      const last = first + comment.split('\n').length - 1;
      for (let line = first; line <= last; line += 1) allowLines.add(line);
    }
    return comment.replace(/[^\n]/g, ' ');
  });
  return { css: out, allowLines };
}

/** A small CSS reader: rules (with their selector) and the declarations inside each. */
export function parseCss(source) {
  const { css, allowLines } = stripComments(source);
  const rules = [];
  const stack = [];
  let buf = '';
  let bufLine = 1;
  let line = 1;
  let parens = 0;
  let quote = null;
  const add = (ch) => {
    if (!buf.trim()) bufLine = line;
    buf += ch;
  };
  const flushDeclaration = () => {
    const text = buf.trim();
    const top = stack[stack.length - 1];
    if (text && top && text.includes(':') && !text.startsWith('@')) {
      const at = text.indexOf(':');
      top.decls.push({ prop: text.slice(0, at).trim().toLowerCase(), value: text.slice(at + 1).trim(), line: bufLine });
    }
    buf = '';
  };
  for (const ch of css) {
    if (quote) {
      buf += ch;
      if (ch === quote) quote = null;
      if (ch === '\n') line += 1;
      continue;
    }
    if (ch === '"' || ch === "'") { quote = ch; add(ch); continue; }
    if (ch === '(') parens += 1;
    if (ch === ')') parens -= 1;
    if (parens > 0) { add(ch); if (ch === '\n') line += 1; continue; }
    if (ch === '{') {
      stack.push({ selector: buf.trim().replace(/\s+/g, ' '), line: bufLine, decls: [] });
      buf = '';
    } else if (ch === ';') {
      flushDeclaration();
    } else if (ch === '}') {
      flushDeclaration();
      const done = stack.pop();
      if (done) rules.push(done);
    } else {
      add(ch);
    }
    if (ch === '\n') line += 1;
  }
  return { rules, allowLines };
}

function splitTopLevel(selector) {
  const parts = [];
  let depth = 0;
  let current = '';
  for (const ch of selector) {
    if (ch === '(' || ch === '[') depth += 1;
    if (ch === ')' || ch === ']') depth -= 1;
    if (ch === ',' && depth === 0) { parts.push(current.trim()); current = ''; } else current += ch;
  }
  if (current.trim()) parts.push(current.trim());
  return parts;
}

/** The last two compounds of a selector: `.v-tools button` for `.v-bottom .v-tools button`. */
function buttonScope(part) {
  return part.split(/\s*[\s>+~]\s*/).slice(-2).join(' ');
}

function literalColours(prop, value) {
  const bare = value.replace(/url\([^)]*\)/gi, '').replace(/"[^"]*"|'[^']*'/g, '');
  const found = [];
  const hex = bare.match(HEX);
  if (hex) found.push(hex[0]);
  const fn = bare.match(COLOUR_FUNCTION);
  if (fn) found.push(fn[0].toLowerCase());
  if (COLOUR_PROPERTY.test(prop)) {
    const named = bare.match(NAMED);
    if (named) found.push(named[0].toLowerCase());
  }
  return found;
}

/** Everything wrong in one stylesheet. Each finding has a stable `key` for the baseline. */
export function scanCss(source, file) {
  const { rules, allowLines } = parseCss(source);
  const findings = [];

  for (const rule of rules) {
    for (const { prop, value, line } of rule.decls) {
      if (allowLines.has(line) || allowLines.has(line - 1)) continue;
      const literals = literalColours(prop, value);
      if (literals.length) {
        findings.push({
          kind: 'colour', file, line, selector: rule.selector,
          key: `${file} | ${rule.selector} | ${prop}: ${value.replace(/\s+/g, ' ')}`,
          detail: `${prop}: ${value} uses the literal ${literals.join(', ')}`,
        });
      }
    }
  }

  // A `button` inside some container that is given its own look needs a background from somewhere in the file. Rules that only
  // adjust it in a narrower context (a media query, a side panel) count with the plain rule they adjust.
  const bare = new Map();
  for (const rule of rules) {
    if (rule.selector.startsWith('@')) continue;
    for (const part of splitTopLevel(rule.selector)) {
      if (part === 'button' || !/(?:^|[\s>+~])button$/.test(part)) continue;
      const entry = bare.get(buttonScope(part)) ?? { line: rule.line, styled: false, restyled: false, part };
      if (rule.decls.some(({ prop }) => /^(?:background(?:-color)?|all|appearance)$/.test(prop))) entry.styled = true;
      if (rule.decls.some(({ prop }) => LOOK_PROPERTY.test(prop))) entry.restyled = true;
      if (allowLines.has(rule.line) || allowLines.has(rule.line - 1)) entry.styled = true;
      bare.set(buttonScope(part), entry);
    }
  }
  for (const [, { line, styled, restyled, part }] of bare) {
    if (styled || !restyled) continue;
    findings.push({
      kind: 'native-button', file, line, selector: part,
      key: `${file} | ${part}`,
      detail: `"${part}" never sets a background, so the browser's grey button shows. Give it a class from the design system.`,
    });
  }
  return findings;
}

export function scanUi(dir = UI_DIR) {
  const findings = [];
  for (const name of readdirSync(dir).filter((f) => f.endsWith('.css') && !IGNORED_FILES.has(f)).sort()) {
    findings.push(...scanCss(readFileSync(join(dir, name), 'utf8'), name));
  }
  return findings;
}

export function readBaseline(file = BASELINE_FILE) {
  return JSON.parse(readFileSync(file, 'utf8'));
}

/** Compare findings with the baseline: what is new, and what the baseline lists that is now fixed. */
export function compareWithBaseline(findings, baseline) {
  const allowed = new Map();
  for (const key of baseline) allowed.set(key, (allowed.get(key) ?? 0) + 1);
  const fresh = [];
  for (const finding of findings) {
    const left = allowed.get(finding.key) ?? 0;
    if (left > 0) allowed.set(finding.key, left - 1);
    else fresh.push(finding);
  }
  const fixed = [];
  for (const [key, count] of allowed) for (let i = 0; i < count; i += 1) fixed.push(key);
  return { fresh, fixed };
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const findings = scanUi();
  const { fresh, fixed } = compareWithBaseline(findings, readBaseline());
  for (const f of fresh) console.log(`NEW    ${f.file}:${f.line}  ${f.selector}\n       ${f.detail}`);
  for (const key of fixed) console.log(`FIXED  ${key}  (delete it from tests/ui-style-baseline.json)`);
  console.log(`${findings.length} findings, ${findings.length - fresh.length} on the baseline, ${fresh.length} new, ${fixed.length} fixed.`);
  process.exitCode = fresh.length || fixed.length ? 1 : 0;
}
