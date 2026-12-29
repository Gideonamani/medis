#!/usr/bin/env node
/**
 * Decides which rebuilt models look different from the ones published before, so that their pictures are taken again
 * and the others' are not (issue #658).
 *
 *   node scripts/fetch-assets.mjs            # the new models, first
 *   node scripts/carry-looks.mjs --before ../build/registry/main.json [--out ../build/registry/looks.json]
 *
 * `--before` is the registry of the published models. Each model whose file changed is compared with the old one,
 * downloaded from the release, and gets a `look` in registry/models.json: the keys of the whole model, of its clips
 * and of its catalogue figures. What looks the same keeps its old key, so the pictures made from it stay current. An
 * old file that cannot be read makes the look new. `--out` keeps the looks for update_preview_registry.py --looks.
 */
import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { modelFiles, readGlb } from './glb-read.mjs';
import { lookOf, modelKey } from './home-picture-recipes.mjs';
import { readFigures } from './ipc-figures.mjs';
import { changedClips, changedParts, readClips, readParts } from './model-look.mjs';

/** The look of `after`, given what changed since `before`: the old key for what did not, the new files' key for what did. */
export function carriedLook(before, after, figures, { parts, clips }) {
  const old = lookOf(before);
  const files = modelKey(after);
  const changed = new Set(parts);
  const model = changed.size ? files : old.model;
  const others = (entries) => {
    const kept = Object.fromEntries(entries.filter(([, key]) => key !== model));
    return Object.keys(kept).length ? kept : undefined;
  };
  const moved = new Set(clips);
  return {
    files,
    model,
    clips: others(after.animations.map(({ name }) => [name, moved.has(name) ? files : old.clips?.[name] ?? old.model])),
    figures: others(figures.filter((f) => f.engineId === after.id).map((f) =>
      [f.figureId, f.parts.some((part) => changed.has(part)) ? files : old.figures?.[f.figureId] ?? old.model])),
  };
}

/** One of a model's files as it was published: from `dir`, else from the release, with its hash checked. */
async function published(file, dir, keep) {
  for (const local of [path.join(dir, file.file), path.join(keep, file.file)]) {
    if (fs.existsSync(local) && sha256(fs.readFileSync(local)) === file.sha256) return local;
  }
  const response = await fetch(file.releaseUrl);
  if (!response.ok) throw new Error(`${file.file}: HTTP ${response.status}`);
  const bytes = Buffer.from(await response.arrayBuffer());
  if (sha256(bytes) !== file.sha256) throw new Error(`${file.file} is not the file that was published`);
  const local = path.join(keep, file.file);
  fs.writeFileSync(local, bytes);
  return local;
}

const sha256 = (bytes) => crypto.createHash('sha256').update(bytes).digest('hex');

async function main(args) {
  const LAB = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
  const REGISTRY = path.join(LAB, 'registry', 'models.json');
  const MODELS = path.join(LAB, 'public', 'assets', 'models');
  const option = (name) => (args.includes(name) ? args[args.indexOf(name) + 1] : undefined);
  const registry = JSON.parse(fs.readFileSync(REGISTRY, 'utf8'));
  const before = new Map(JSON.parse(fs.readFileSync(option('--before'), 'utf8')).models.map((m) => [m.id, m]));
  const figures = readFigures();
  const keep = fs.mkdtempSync(path.join(os.tmpdir(), 'looks-'));
  const looks = {};
  for (const model of registry.models) {
    const old = before.get(model.id);
    if (!old || modelKey(old) === modelKey(model)) continue;
    try {
      const files = [old.familyVariant?.base, old.asset].filter(Boolean);
      const was = [];
      for (const file of files) was.push(readGlb(await published(file, MODELS, keep)));
      const is = modelFiles(model).map((file) => readGlb(path.join(MODELS, file)));
      const parts = changedParts(await readParts(was), await readParts(is));
      const clips = changedClips(await readClips(was.at(-1)), await readClips(is.at(-1)));
      looks[model.id] = JSON.parse(JSON.stringify(carriedLook(old, model, figures, { parts, clips })));
      const some = parts.length ? `: ${parts.slice(0, 3).join(', ')}${parts.length > 3 ? ', ...' : ''}` : '';
      console.log(`- \`${model.id}\`: ${parts.length} parts look different${some}; ${clips.length} clips move differently`);
    } catch (error) {
      console.log(`- \`${model.id}\`: not compared, so its pictures are taken again (${error.message.split('\n')[0]})`);
    }
  }
  for (const model of registry.models) if (looks[model.id]) model.look = looks[model.id];
  fs.writeFileSync(REGISTRY, `${JSON.stringify(registry, null, 2)}\n`);
  if (option('--out')) fs.writeFileSync(option('--out'), `${JSON.stringify(looks, null, 2)}\n`);
  fs.rmSync(keep, { recursive: true });
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) await main(process.argv.slice(2));
