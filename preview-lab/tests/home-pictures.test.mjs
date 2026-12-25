import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { allRecipes, duePictures, figurePicture, isCurrent, madeFrom, modelPicture, RECIPES, shotFault } from '../scripts/home-picture-recipes.mjs';
import { readFigures } from '../scripts/ipc-figures.mjs';

const read = (path) => JSON.parse(fs.readFileSync(new URL(path, import.meta.url), 'utf8'));
const { models } = read('../registry/models.json');
const { pictures } = read('../registry/home-pictures.json');
const figures = readFigures();

test('every picture on Home has a recipe, and every recipe a picture', () => {
  for (const id of Object.keys(RECIPES)) assert.ok(pictures[id], id);
  // A picture of a model or figure that has left the library may stay behind; one of Home's may not.
  for (const id of Object.keys(pictures)) assert.ok(RECIPES[id] || /^(model|figure)-/.test(id), id);
});

test('every published model has a picture to take for its share card', () => {
  const recipes = allRecipes(models, figures);
  for (const { id } of models) assert.ok(recipes[modelPicture(id)]?.shots[0].model === id, id);
});

test('recipes use published models, clips and catalogue figures', () => {
  for (const [id, recipe] of Object.entries(RECIPES)) {
    for (const shot of recipe.shots) {
      const model = models.find((m) => m.id === shot.model);
      assert.ok(model, `${id}: ${shot.model}`);
      if (shot.clip) assert.ok(model.animations.some((a) => a.name === shot.clip), `${id}: ${shot.clip}`);
      if (shot.figure) assert.ok(fs.existsSync(new URL(`../../engines/lycoming_o320_d2j/ipc/figures/${shot.figure}.json`, import.meta.url)), shot.figure);
      assert.equal(Boolean(recipe.sheet), Boolean(shot.box), `${id}: a sheet needs a box for each shot`);
    }
  }
});

test('a picture is retaken when its model or its recipe changes, and only then', () => {
  const made = madeFrom(RECIPES.dissect, models);
  assert.equal(Object.keys(made.models).length, 3);
  assert.ok(isCurrent({ madeFrom: JSON.parse(JSON.stringify(made)) }, made));
  assert.ok(!isCurrent({}, made));
  const rebaked = (id) => models.map((m) => (m.id === id ? { ...m, asset: { ...m.asset, sha256: '0'.repeat(64) } } : m));
  assert.ok(!isCurrent({ madeFrom: made }, madeFrom(RECIPES.dissect, rebaked('slick-4251-magneto'))));
  assert.ok(isCurrent({ madeFrom: made }, madeFrom(RECIPES.dissect, rebaked('lycoming-io320-b1a'))));
  const [shot] = RECIPES.open.shots;
  assert.notEqual(madeFrom(RECIPES.open, models).recipe, madeFrom({ ...RECIPES.open, shots: [{ ...shot, hide: /^Prop__/ }] }, models).recipe);
});

test('a picture of an engine drawn from a family base is retaken when the base changes', () => {
  const engine = models.find((m) => m.id === 'lycoming-o320-d2j');
  const base = { file: 'family-base.glb', sha256: 'a'.repeat(64) };
  const split = (sha) => models.map((m) => (m === engine ? { ...m, familyVariant: { ...m.familyVariant, base: { ...base, sha256: sha } } } : m));
  const made = madeFrom(RECIPES.quiz, split('a'.repeat(64)));
  assert.ok(isCurrent({ madeFrom: made }, madeFrom(RECIPES.quiz, split('a'.repeat(64)))));
  assert.ok(!isCurrent({ madeFrom: made }, madeFrom(RECIPES.quiz, split('b'.repeat(64)))));
});

test('blank and cut-off shots are refused', () => {
  assert.match(shotFault({ edge: 0, cover: 0 }), /blank/);
  assert.match(shotFault({ edge: 255, cover: 0.5 }), /runs out of the frame/);
  assert.equal(shotFault({ edge: 0, cover: 0.5 }), null);
});

test('every catalogue figure has a picture to take, retaken when the figure changes', () => {
  const recipes = allRecipes(models, figures);
  for (const f of figures) assert.equal(recipes[figurePicture(f)]?.shots[0].figure, f.figureId);
  const recipe = recipes[figurePicture(figures[0])];
  const made = madeFrom(recipe, models, figures);
  const edited = figures.map((f, i) => (i ? f : { ...f, sha256: '0'.repeat(64) }));
  assert.ok(!isCurrent({ madeFrom: made }, madeFrom(recipe, models, edited)));
  const taken = Object.fromEntries(Object.entries(recipes).map(([id, r]) => [id, { madeFrom: madeFrom(r, models, figures) }]));
  assert.deepEqual(duePictures(taken, models, figures), []);
  assert.deepEqual(duePictures(taken, models, edited).map(([id]) => id), [figurePicture(figures[0])]);
});
