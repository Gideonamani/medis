import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { validateIpcFigures } from '../scripts/validate-ipc.mjs';

test('PC-O-320-D2J IPC figure manifests pass schema, qty reconciliation, and GLB crosswalk validation', () => {
  const result = validateIpcFigures();
  assert.deepEqual(result.errors, []);
  const individual = result.summary.filter((s) =>
    s.figureKey.startsWith('lycoming-o320-d2j/') && s.viewType === 'individual'
  );
  assert.equal(individual.length, 22);
  for (let n = 1; n <= 22; n++) {
    const rows = individual.filter((s) => s.sourceFigure === 'Figure ' + n);
    assert.equal(rows.length, 1, 'missing or duplicate Figure ' + n);
    assert.ok(rows[0].figureKey.startsWith('lycoming-o320-d2j/fig' + String(n).padStart(2, '0') + '-'));
  }

  const keys = new Set(result.summary.map((s) => s.figureKey));
  assert.ok(keys.has('lycoming-o320-d2j/cylinder-piston-valve'));
  assert.ok(keys.has('lycoming-o320-d2j/oil-sump-carburetor-induction'));
  assert.ok(keys.has('lycoming-o320-d2j/fig07-connecting-rods-pistons-rings'));
  assert.ok(keys.has('lycoming-o320-d2j/fig14-oil-sump-suction-screen'));

  let totalModeled = 0;
  let totalCatalogOnly = 0;
  for (const s of result.summary) {
    assert.ok(
      s.modeledItems > 0 || (s.contextParts > 0 && s.catalogOnlyItems > 0),
      `${s.figureKey}: expected modeled items or context-backed catalog-only gap tracker`
    );
    totalModeled += s.modeledItems;
    totalCatalogOnly += s.catalogOnlyItems;
  }
  assert.ok(totalModeled > 0, 'expected modeled rows across IPC catalog');
  assert.ok(totalCatalogOnly > 0, 'expected explicit catalog-only rows across IPC catalog');
});

test('IPC crosswalk validator catches qtyPerAssy mismatch, unmapped glbNodeIds, and catalog-only violations', () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'medis-ipc-test-'));
  const badFigPath = path.join(tmpDir, 'bad-figure.json');
  const badFigure = {
    schema: 'medis.ipc-figure/v1',
    v: 1,
    engineId: 'lycoming-o320-d2j',
    figureId: 'bad-pilot',
    ataSection: '72-50',
    title: 'Broken Test Figure',
    disclaimer: 'Educational only.',
    sourceLocator: {
      publication: 'PC-O-320-D2J',
      revision: 'October 21, 2016',
      effectivity: 'O-320-D2J',
      section: '72-50',
      figure: 'Figure 14',
      pages: '26-27',
    },
    printCamera: {
      projection: 'orthographic',
      pos: [1, 1, 1],
      target: [0, 0, 0],
      up: [0, 1, 0],
      zoom: 1,
    },
    visibleParts: ['node_a'],
    contextParts: ['node_a'],
    explodeOffsets: {
      node_a: [0, 0, 0],
      not_in_visible: [0, 0.1, 0],
    },
    items: [
      {
        id: 'i1',
        itemNumber: 1,
        figureCallout: 'Fig. 14-1',
        partNumber: 'TEST-1',
        nomenclature: 'Wrong qty item',
        qtyPerAssy: 4,
        glbNodeIds: ['node_a'],
        modeled: true,
        status: 'modeled',
        evidenceTier: 'documented',
      },
      {
        id: 'i2',
        itemNumber: 2,
        figureCallout: 'Fig. 14-2',
        partNumber: 'TEST-2',
        nomenclature: 'Catalog-only with node',
        qtyPerAssy: 1,
        glbNodeIds: ['node_a'],
        modeled: false,
        status: 'catalog-only',
        evidenceTier: 'documented',
      },
    ],
  };
  fs.writeFileSync(badFigPath, JSON.stringify(badFigure, null, 2));

  try {
    const result = validateIpcFigures({ figurePaths: [badFigPath] });
    assert.ok(result.errors.length >= 4, `expected >= 4 errors, got: ${result.errors.join('; ')}`);
    assert.ok(result.errors.some((e) => e.includes('both visibleParts and contextParts')));
    assert.ok(result.errors.some((e) => e.includes('explodeOffsets["not_in_visible"]')));
    assert.ok(result.errors.some((e) => e.includes('qtyPerAssy reconciliation failed')));
    assert.ok(result.errors.some((e) => e.includes('catalog-only item must have empty glbNodeIds[]')));
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});

test('assembly items catalogued once (carburetor Fig. 20-2) have no occurrence stepper; multi-instance rows still step', async () => {
  const { getSteppableOccurrenceCount } = await import('../src/ipc/ipc-occurrence.ts');
  const root = path.resolve(import.meta.dirname, '../../engines/lycoming_o320_d2j/ipc/figures');
  const oil = JSON.parse(fs.readFileSync(path.join(root, 'oil-sump-carburetor-induction.json'), 'utf8'));
  const cyl = JSON.parse(fs.readFileSync(path.join(root, 'cylinder-piston-valve.json'), 'utf8'));
  const carb = oil.items.find((i) => i.partNumber === '61B26214');
  assert.ok(carb.glbNodeIds.length > 1, 'carburetor is drawn by several GLB nodes');
  assert.equal(getSteppableOccurrenceCount(carb), 1);
  for (const it of [...oil.items, ...cyl.items]) {
    if (it.modeledOccurrences === 1) assert.equal(getSteppableOccurrenceCount(it), 1, it.id);
  }
  const screws = cyl.items.find((i) => i.id === 'fig10-8');
  assert.equal(getSteppableOccurrenceCount(screws), 6);
  assert.equal(screws.qtyPerAssy, 24);
});

test('"N shown in this view" is separate from Qty/Assy; one-assembly rows explode as one unit', async () => {
  const { describeShownInView } = await import('../src/ipc/ipc-occurrence.ts');
  const root = path.resolve(import.meta.dirname, '../../engines/lycoming_o320_d2j/ipc/figures');
  const cyl = JSON.parse(fs.readFileSync(path.join(root, 'cylinder-piston-valve.json'), 'utf8'));
  const oil = JSON.parse(fs.readFileSync(path.join(root, 'oil-sump-carburetor-induction.json'), 'utf8'));
  assert.equal(describeShownInView(cyl.items.find((i) => i.id === 'fig10-8')), '6 shown in this view');
  assert.equal(describeShownInView(oil.items.find((i) => i.partNumber === '61B26214')), null);
  for (const fig of [cyl, oil]) {
    for (const it of fig.items.filter((i) => i.modeledOccurrences === 1 && !i.explodeSeparated)) {
      const offs = new Set(it.glbNodeIds.map((n) => JSON.stringify(fig.explodeOffsets[n])));
      assert.equal(offs.size, 1, `${it.id} nodes explode together`);
    }
  }
  const bad = structuredClone(oil);
  const carb = bad.items.find((i) => i.partNumber === '61B26214');
  bad.explodeOffsets[carb.glbNodeIds[0]] = [0, -0.3, 0];
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'medis-ipc-asm-'));
  fs.writeFileSync(path.join(dir, 'f.json'), JSON.stringify(bad));
  const res = validateIpcFigures({ figurePaths: [path.join(dir, "f.json")] });
  assert.ok(res.errors.some((e) => /one assembly/.test(e)), JSON.stringify(res.errors).slice(0, 300));
});

test('IPC quantities distinguish an omitted scope, As Required, and catalog-only rows', (t) => {
  const file = 'fig12-intake-pipes.json';
  const source = path.resolve(import.meta.dirname, '../../engines/lycoming_o320_d2j/ipc/figures', file);
  const fig = JSON.parse(fs.readFileSync(source, 'utf8'));
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'medis-ipc-qty-'));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  const fixture = path.join(dir, file);
  const validate = () => {
    fs.writeFileSync(fixture, JSON.stringify(fig));
    return validateIpcFigures({ figurePaths: [fixture] }).errors;
  };

  delete fig.figureScope;
  const modeled = fig.items.find((item) => item.modeled);
  const catalog = fig.items.find((item) => !item.modeled);
  modeled.qtyPerAssy = 'AR';
  catalog.modeledOccurrences = 0;
  assert.deepEqual(validate(), []);
  for (const count of [0, -1, 1.5, '2', null]) {
    modeled.modeledOccurrences = count;
    assert.match(validate().join(), /modeledOccurrences must be a positive integer/);
  }
  delete modeled.modeledOccurrences;
  catalog.modeledOccurrences = 1;
  assert.match(validate().join(), /catalog-only.*modeledOccurrences/);
  delete catalog.modeledOccurrences;
  for (const scope of [null, { label: 'Full engine' }, { stationScale: null }]) {
    fig.figureScope = scope;
    assert.match(validate().join(), /stationScale must be a positive integer/);
  }
});

test('required GLB verification fails closed for missing assets and incomplete node tables', (t) => {
  const labRoot = fs.mkdtempSync(path.join(os.tmpdir(), 'medis-ipc-glb-'));
  t.after(() => fs.rmSync(labRoot, { recursive: true, force: true }));
  const registry = path.join(labRoot, 'registry');
  fs.mkdirSync(path.join(registry, 'schema'), { recursive: true });
  const schema = 'schema/ipc-figure.v1.schema.json';
  fs.copyFileSync(path.resolve(import.meta.dirname, '../registry', schema), path.join(registry, schema));
  const source = path.resolve(import.meta.dirname, '../../engines/lycoming_o320_d2j/ipc/figures/fig12-intake-pipes.json');
  const fig = JSON.parse(fs.readFileSync(source, 'utf8'));
  const check = (file, requireGlb = true) => {
    const models = [{ id: fig.engineId, asset: { file } }];
    fs.writeFileSync(path.join(registry, 'models.json'), JSON.stringify({ models }));
    return validateIpcFigures({ labRoot, figurePaths: [source], requireGlb });
  };
  assert.deepEqual(check(undefined, false).errors, []);
  for (const file of [undefined, '', '  ', 42]) {
    assert.match(check(file).errors.join(), /--require-glb.*asset.file/);
  }
  const dir = path.join(labRoot, 'public/assets/models');
  fs.mkdirSync(dir, { recursive: true });
  const writeNodes = (ids) => {
    const json = JSON.stringify({ asset: { version: '2.0' }, nodes: ids.map(name => ({ name })) });
    const chunk = Buffer.from(json.padEnd(Math.ceil(json.length / 4) * 4));
    const header = Buffer.alloc(20);
    header.write('glTF');
    header.writeUInt32LE(2, 4);
    header.writeUInt32LE(20 + chunk.length, 8);
    header.writeUInt32LE(chunk.length, 12);
    header.write('JSON', 16);
    fs.writeFileSync(path.join(dir, 'fixture.glb'), Buffer.concat([header, chunk]));
  };
  const ids = [...fig.visibleParts, ...fig.contextParts];
  writeNodes(ids.slice(1));
  const missing = check('fixture.glb');
  assert.match(missing.errors.join(), /does NOT exist/);
  assert.equal(missing.summary[0].glbVerified, false);
  writeNodes(ids);
  const complete = check('fixture.glb');
  assert.deepEqual(complete.errors, []);
  assert.equal(complete.summary[0].glbVerified, true);
});
