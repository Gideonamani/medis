/**
 * What the Arcade's part questions miss, on every published engine and installation:
 *
 *   npm run fetch:assets
 *   node scripts/arcade-coverage.mjs                        # prints the report
 *   node scripts/arcade-coverage.mjs --write docs/ARCADE_COVERAGE.md --changes changes.md
 *
 * Three lists for each model: questions that find no part, parts that no question covers, and parts that the
 * model's own configuration record names but the model does not show. The bake runs it after each rebuild and puts
 * what changed in its pull request. It only reports: a gap never fails a check or holds a bake back.
 * `tests/arcade-model.test.mjs` is the check that does, for the models the games are played on.
 */
import fs from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { PropertyBinding } from 'three';
import { readModelJson } from './glb-read.mjs';
import { ARCADE_HIDDEN, ARCADE_PARTS, INTERNAL_ARCADE_PARTS } from '../src/arcade/arcade-parts.ts';
import { QUICK_NAMES, quickPartOf } from '../src/arcade/quick-fire.ts';

const ROOT = new URL('../../', import.meta.url);
const MODELS = new URL('../public/assets/models/', import.meta.url);

/** Questions about the airframe's parts, which an engine on its own does not have. */
export const AIRFRAME_QUESTIONS = new Set([
  'baffles', 'oil-cooler', 'propeller', 'spinner', 'muffler', 'exhaust-pipes', 'engine-mount', 'isolators', 'firewall',
  'fuel-strainer', 'battery', 'air-filter',
]);

/** The record of what is fitted to each model, in engines/<engine>/configurations/. An engine that is not here uses
 *  its `factory-build.json`. The O-320-D2J on its own has none: its one record is the Cessna 172P's. */
const RECORDS = {
  'c172p-o320-d2j-installation': 'lycoming_o320_d2j/configurations/cessna-172p-17274010.json',
  'pa30-io320-b1a-left': 'lycoming_io320_b1a/configurations/piper-pa30-9525.json',
  'lycoming-io320-b1a': 'lycoming_io320_b1a/configurations/piper-pa30-9525.json',
  'lycoming-o320-e2d': 'lycoming_o320_e2d/configurations/cessna-172-i-m.json',
};

/** The stations a record can name, and how the part that fills one is named in a model. Other keys under
 *  `pending_stations` are notes about a part, not a place where one is fitted. */
const SMALL = '(?!.*(?:stud|gasket|cover|bolt|nut|washer|seal|bracket|gear))';
export const STATIONS = {
  magneto_left: /(?:^|_)(?:slick|bendix_s\w*)[\w-]*_left_|(?:^|_)magneto_1_\d|dual_magneto/i,
  magneto_right: /(?:^|_)(?:slick|bendix_s\w*)[\w-]*_right_|(?:^|_)magneto_2_\d|dual_magneto/i,
  oil_filter: /oil_filter|spin_on_canister/i,
  starter: /(?:^|_)(?:MZ_\d+|starter_(?:motor|housing|drive))/i,
  alternator: /(?:^|_)(?:alternator|generator|delco)_/i,
  vacuum_pump: new RegExp(`^${SMALL}.*(?:211CC|vacuum_pump)`, 'i'),
  fuel_pump: new RegExp(`^${SMALL}.*fuel_pump`, 'i'),
  governor: new RegExp(`^${SMALL}.*governor`, 'i'),
};

/** Lettering, seals and fasteners: nobody would ask a student to find these. */
const NOT_ASKED = new Set(['hardware', 'cosmetic', 'seal']);
const FITTINGS = /dowel|cotter|lockplate|helicoil|retaining_ring|expansion_plug|STD-\d+_plug|grommet|gasket/i;

const clean = (name) => PropertyBinding.sanitizeNodeName(name ?? '');
const compact = (text) => text.toLowerCase().replace(/[^a-z0-9]/g, '');

/** Every part of the model a student can tap, as its own name and then the names above it. As in the game, covers
 *  are off; the shapes of the flow views are not parts. */
export function modelParts(gltf) {
  const parts = [];
  const visit = (index, above) => {
    const node = gltf.nodes[index];
    const names = [clean(node.name), ...above];
    if (ARCADE_HIDDEN.test(names[0])) return;
    if (node.mesh !== undefined && !node.extras?.motion_helper) parts.push(names);
    for (const child of node.children ?? []) visit(child, names);
  };
  for (const root of gltf.scenes[gltf.scene ?? 0].nodes) visit(root, []);
  return parts;
}

/** The question a part answers, found as the game does it: the nearest name that matches. */
function questionOf(names, questions) {
  for (const name of names) {
    const question = questions.find(({ match }) => match.test(name));
    if (question) return question.id;
  }
  return undefined;
}

/** The part of a node name that says what the thing is: not its group, its cylinder or its copy number. */
const wordsOf = (name) => name.replace(/^.*(?:__|_·_)/, '').replace(/^cyl-?_?\d[-_]/, '').replace(/-(?=[a-z]{3})/g, '_')
  .split('_').filter((word) => !/^(?:\d|cyl|Cyl\d)$/.test(word));
const isWord = (word) => /^[A-Za-z]{3,}$/.test(word);
/** Says where a part belongs, not what it is: an exhaust valve and an exhaust seat are two things. */
const PLACE = /^(?:intake|exhaust|rocker|oil|pushrod|upper|lower)$/i;

/** Parts as a reader would list them. `LW-15472_Fuel_pump_upper_body` and the rest of the pump become one line,
 *  `LW-15472 Fuel pump`; parts that share no more than a number are listed by what they are, whatever their number. */
export function groupParts(names) {
  const byNumber = new Map();
  for (const words of names.map(wordsOf)) {
    const key = words.slice(0, PLACE.test(words[0]) ? 2 : 1).join(' ').toLowerCase();
    byNumber.set(key, [...(byNumber.get(key) ?? []), words]);
  }
  const groups = new Map();
  const add = (label, count) => {
    const key = label.toLowerCase();
    groups.set(key, { label: groups.get(key)?.label ?? label, count: (groups.get(key)?.count ?? 0) + count });
  };
  for (const members of byNumber.values()) {
    const differs = members[0].findIndex((word, i) => members.some((other) => other[i] !== word));
    const shared = differs < 0 ? members[0] : members[0].slice(0, differs);
    if (members.length > 1 && shared.some(isWord)) add(shared.join(' '), members.length);
    else {
      for (const words of members) {
        const plain = words.filter((word) => !/\d/.test(word)).join(' ');
        add(plain || words.join(' '), 1);
      }
    }
  }
  return [...groups.values()].sort((x, y) => y.count - x.count || x.label.localeCompare(y.label, 'en'));
}

/** What a configuration record names that no part of the model answers to. */
export function missingFromRecord(record, names) {
  const missing = [];
  const stations = { ...record.pending_stations, ...record.stations };
  for (const [station, looksLike] of Object.entries(STATIONS)) {
    if (station in stations && !names.some((name) => looksLike.test(name))) missing.push(station.replaceAll('_', ' '));
  }
  const all = names.map(compact);
  for (const { part_number: number, name } of record.installation_parts ?? []) {
    if (!all.some((text) => text.includes(compact(number)))) missing.push(`${name.replace(/ \(.*\)$/, '')} (${number})`);
  }
  return missing;
}

export function coverage(gltf, { installation = false, roles = new Map(), record = null } = {}) {
  const parts = modelParts(gltf);
  // A bare engine is asked about the engine only.
  const outside = ARCADE_PARTS.filter(({ id }) => installation || !AIRFRAME_QUESTIONS.has(id));
  const found = new Set();
  const uncovered = [];
  const quickOnly = new Map();
  for (const names of parts) {
    // The two sets belong to different games, so each is looked up on its own.
    const ids = [questionOf(names, outside), questionOf(names, INTERNAL_ARCADE_PARTS)].filter(Boolean);
    ids.forEach((id) => found.add(id));
    if (ids.length || NOT_ASKED.has(roles.get(names[0])) || FITTINGS.test(names[0])) continue;
    const quick = quickPartOf(names[0]);
    if (quick) quickOnly.set(quick.id, [...(quickOnly.get(quick.id) ?? []), names[0]]);
    else uncovered.push(names[0]);
  }
  const questions = [...outside, ...INTERNAL_ARCADE_PARTS];
  return {
    asked: questions.length,
    noPart: questions.filter(({ id }) => !found.has(id)).map(({ name }) => name),
    uncovered: groupParts(uncovered),
    // What Quick Fire takes each one for, so that a wrong match shows.
    quickOnly: [...quickOnly].flatMap(([id, names]) => groupParts(names).map((group) => ({ ...group, as: QUICK_NAMES[id] }))),
    notOnModel: record ? missingFromRecord(record, parts.map(([name]) => name)) : null,
  };
}

const pieces = ({ label, count }) => `${label}${count > 1 ? ` (${count} pieces)` : ''}`;
const bullets = (items) => (items.length ? items.map((item) => `- ${item}`) : ['- None']);

export function reportOf(results) {
  const lines = [
    '# What the Arcade does not cover',
    '',
    '> Generated by `node preview-lab/scripts/arcade-coverage.mjs` from the published models. The bake rewrites it, so',
    '> do not edit it by hand. It is a list of gaps, not a check: nothing here holds a change back.',
    '',
    'The questions are those of Find the part, What does this? and the internals round. A question counts as found when',
    'at least one part answers to it, so it can still miss another piece of the same thing, such as a second magneto of',
    'another type; that piece is then under "Parts with no question". Fasteners, seals and lettering are left out. A part',
    'that only Quick Fire has says what the game takes it for: when that is not what it is, the match is wrong.',
    '',
    '| Model | Questions with a part | Parts with no question | On record, not on the model |',
    '|---|---|---|---|',
    ...results.map(({ name, asked, noPart, uncovered, quickOnly, notOnModel }) => `| ${name} | ${asked - noPart.length} of ${asked} `
      + `| ${uncovered.length + quickOnly.length} | ${notOnModel ? notOnModel.length : 'no record'} |`),
  ];
  for (const { name, noPart, uncovered, quickOnly, notOnModel } of results) {
    lines.push('', `## ${name}`, '', '### Questions with no part', '', ...bullets(noPart));
    lines.push('', '### Parts with no question', '',
      ...bullets([...uncovered.map(pieces), ...quickOnly.map((group) => `${pieces(group)}: only in Quick Fire, as ${group.as}`)]));
    lines.push('', '### On record, not on the model', '',
      ...(notOnModel ? bullets(notOnModel) : ['- No configuration record to compare with']));
  }
  return `${lines.join('\n')}\n`;
}

/** Each gap of a report, keyed by its model and list. A piece count may change without the gap changing. */
function gapsOf(report) {
  const gaps = new Set();
  let model = '';
  let list = '';
  for (const line of report.split('\n')) {
    if (line.startsWith('## ')) model = line.slice(3);
    else if (line.startsWith('### ')) list = line.slice(4).toLowerCase();
    else if (line.startsWith('- ') && line !== '- None') {
      gaps.add(`${model}, ${list}: ${line.slice(2).replace(/ \(\d+ pieces\)/, '')}`);
    }
  }
  return gaps;
}

/** What to read in the bake's pull request: the gaps that this bake opened or closed. */
export function changesBetween(before, after) {
  const [old, now] = [gapsOf(before), gapsOf(after)];
  const opened = [...now].filter((gap) => !old.has(gap));
  const closed = [...old].filter((gap) => !now.has(gap));
  const lines = ['### Arcade questions', ''];
  if (!opened.length && !closed.length) lines.push('No new gap between the questions and the models.');
  if (opened.length) lines.push(`${opened.length} new:`, '', ...bullets(opened));
  if (opened.length && closed.length) lines.push('');
  if (closed.length) lines.push(`${closed.length} closed:`, '', ...bullets(closed));
  return `${lines.join('\n')}\n\nThis only reports. The full list is in \`docs/ARCADE_COVERAGE.md\`.\n`;
}

const json = (url) => JSON.parse(fs.readFileSync(url, 'utf8'));

function measure(entry) {
  const contract = json(new URL(entry.contract.file, MODELS));
  const own = RECORDS[entry.id] ?? `${entry.id.replaceAll('-', '_')}/configurations/factory-build.json`;
  const recordFile = new URL(`engines/${own}`, ROOT);
  return {
    name: entry.name,
    ...coverage(readModelJson(MODELS, entry), {
      installation: entry.category === 'Powerplant Installation',
      roles: new Map(contract.parts.map(({ id, role }) => [clean(id), role])),
      record: fs.existsSync(recordFile) ? json(recordFile) : null,
    }),
  };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const option = (name) => {
    const at = process.argv.indexOf(name);
    return at < 0 ? null : process.argv[at + 1];
  };
  const registry = json(new URL('../registry/models.json', import.meta.url));
  const report = reportOf(registry.models.filter(({ category }) => category !== 'Accessory Component').map(measure));
  const file = option('--write');
  const changes = option('--changes');
  if (!file) process.stdout.write(report);
  else {
    const target = new URL(file, ROOT);
    const before = fs.existsSync(target) ? fs.readFileSync(target, 'utf8') : '';
    fs.writeFileSync(target, report);
    if (changes) fs.writeFileSync(new URL(changes, ROOT), changesBetween(before, report));
    console.log(`Wrote ${fileURLToPath(target)}`);
  }
}
