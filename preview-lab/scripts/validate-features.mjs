#!/usr/bin/env node
/** Checks the feature sheets in registry/features/ (shape: registry/schema/part-features.v1.schema.json). */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const LAB_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const KINDS = new Set(['bearing-surface', 'structure', 'oil-passage', 'mounting', 'sealing']);

const text = (v) => typeof v === 'string' && v.trim().length > 0;
const vector = (v) => Array.isArray(v) && v.length === 3 && v.every(Number.isFinite);
const direction = (v) => vector(v) && Math.hypot(...v) > 0;

function checkPlace(place, where, errors) {
  if (!place || Object.keys(place).length !== 1) {
    errors.push(`${where}: needs a ring or points as its only property`);
    return;
  }
  if (place.ring) {
    const { center, axis, radius, normal } = place.ring;
    if (!vector(center)) errors.push(`${where}: ring.center must be three numbers`);
    if (!direction(axis)) errors.push(`${where}: ring.axis must be a direction`);
    if (!Number.isFinite(radius) || radius <= 0) errors.push(`${where}: ring.radius must be a positive finite number`);
    if (normal !== undefined && !direction(normal)) errors.push(`${where}: ring.normal must be a direction`);
  } else if (Array.isArray(place.points) && place.points.length) {
    for (const [index, spot] of place.points.entries()) {
      const point = `${where}.points[${index}]`;
      if (!vector(spot?.at)) errors.push(`${point}: at must be three numbers`);
      if (!direction(spot?.normal)) errors.push(`${point}: normal must be a direction`);
    }
  } else {
    errors.push(`${where}: needs a ring or points`);
  }
}

export function validateFeatureSheet(sheet, name, modelIds) {
  const errors = [];
  const pfx = `features/${name}.json`;
  if (sheet.schema !== 'medis.part-features/v1' || sheet.v !== 1) errors.push(`${pfx}: unknown schema`);
  if (sheet.id !== name) errors.push(`${pfx}: id "${sheet.id}" does not match the file name`);
  if (!text(sheet.title)) errors.push(`${pfx}: missing title`);
  if (!Array.isArray(sheet.appliesTo) || !sheet.appliesTo.length) errors.push(`${pfx}: appliesTo is empty`);
  for (const target of sheet.appliesTo ?? []) {
    if (!modelIds.has(target.model)) errors.push(`${pfx}: no model "${target.model}" in models.json`);
    if (!text(target.partId)) errors.push(`${pfx}: appliesTo needs a partId`);
  }

  const features = Array.isArray(sheet.features) ? sheet.features : [];
  if (!features.length) errors.push(`${pfx}: no features`);
  if (features.length && !features.some((f) => f.defaultVisible)) errors.push(`${pfx}: no feature is on by default`);
  const ids = new Set();
  for (const feature of features) {
    const where = `${pfx}[${feature.id ?? '?'}]`;
    if (!text(feature.id) || ids.has(feature.id)) errors.push(`${where}: id is missing or repeated`);
    ids.add(feature.id);
    for (const key of ['name', 'description', 'howItWorks']) {
      if (!text(feature[key])) errors.push(`${where}: missing ${key}`);
    }
    if (!KINDS.has(feature.kind)) errors.push(`${where}: unknown kind "${feature.kind}"`);
    if (!/^#[0-9a-f]{6}$/.test(feature.colour ?? '')) errors.push(`${where}: colour must be #rrggbb`);
    if (typeof feature.defaultVisible !== 'boolean') errors.push(`${where}: defaultVisible must be true or false`);
    if (feature.source !== null && !text(feature.source)) errors.push(`${where}: source must be text or null`);
    if (feature.measuredFrom !== undefined && feature.measuredFrom !== 'front') {
      errors.push(`${where}: measuredFrom can only be "front"`);
    }
    const places = Array.isArray(feature.places) ? feature.places : [];
    if (!places.length) errors.push(`${where}: no places`);
    if (feature.count !== undefined && feature.count !== places.length) {
      errors.push(`${where}: count ${feature.count} but ${places.length} places`);
    }
    places.forEach((place, index) => checkPlace(place, `${where}.places[${index}]`, errors));
  }
  return errors;
}

export function readFeatureSheets(labRoot = LAB_ROOT) {
  const dir = path.join(labRoot, 'registry', 'features');
  return fs
    .readdirSync(dir)
    .filter((file) => file.endsWith('.json'))
    .map((file) => ({
      name: file.replace(/\.json$/, ''),
      sheet: JSON.parse(fs.readFileSync(path.join(dir, file), 'utf8')),
    }));
}

export function validateFeatures(labRoot = LAB_ROOT) {
  const registry = JSON.parse(fs.readFileSync(path.join(labRoot, 'registry', 'models.json'), 'utf8'));
  const modelIds = new Set(registry.models.map((m) => m.id));
  const errors = [];
  const taken = new Set();
  const sheets = readFeatureSheets(labRoot);
  for (const { name, sheet } of sheets) {
    errors.push(...validateFeatureSheet(sheet, name, modelIds));
    for (const target of sheet.appliesTo ?? []) {
      const key = `${target.model} ${target.partId}`;
      if (taken.has(key)) errors.push(`features/${name}.json: ${key} already has a sheet`);
      taken.add(key);
    }
  }
  return { errors, sheets: sheets.length };
}

if (process.argv[1] && fileURLToPath(import.meta.url) === path.resolve(process.argv[1])) {
  const { errors, sheets } = validateFeatures();
  if (errors.length) {
    console.error('Feature sheet validation FAILED:');
    for (const error of errors) console.error(`  - ${error}`);
    process.exit(1);
  }
  console.log(`Feature sheet validation PASSED (${sheets} sheet${sheets === 1 ? '' : 's'}).`);
}
