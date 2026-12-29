/**
 * How each picture on Home, and of each model and catalogue figure for its share card, is taken: which model, from where, showing what.
 * Used by capture-home-pictures.mjs. A shot without `cam` is the view a model opens with, from a little further back.
 *
 * A picture is one shot, or several laid out on a sheet. A shot opens `model` in the viewer with a link like the ones
 * the app shares (`cam`, `viz`, `anim`, `sec`), or opens a catalogue `figure`. `hide` and `only` pick parts by name.
 * `from` is the way from the target to the camera, `far` how many times that length to stand back.
 */
import crypto from 'node:crypto';

const NOSE = 'c172p-o320-d2j-installation';
const ENGINE = 'lycoming-o320-d2j';

const view = (target, from, far) =>
  `${from.map((v, i) => +(target[i] + v * far).toFixed(4)).join(',')}|${target.join(',')}`;

const FRONT = [3.007, 1.2075, 2.184];
const ENGINE_FRONT = [1.059, 0.576, 0.9537];
const wholeNose = view([0.0463, 0, 0], FRONT, 0.76);
const engineMiddle = [-0.357, -0.084, 0];

const system = (clip, at) => ({
  max: 760,
  shots: [{ model: NOSE, cam: view([-0.32, -0.06, 0], [1, 0.5, 1], 1.22), viz: 'xray', clip, at, hide: /^(Cowl|Prop)__/ }],
});

const figure = (id, box) => ({ model: ENGINE, figure: id, box });

export const RECIPES = {
  closed: { max: 1040, shots: [{ model: NOSE, height: 1000, cam: wholeNose }] },
  open: { max: 1040, shots: [{ model: NOSE, height: 1000, cam: wholeNose, hide: /^Cowl__/ }] },
  xray: { max: 1040, shots: [{ model: NOSE, height: 1000, cam: wholeNose, viz: 'xray' }] },
  cut: { max: 900, shots: [{ model: ENGINE, cam: view(engineMiddle, [1.4, 0.45, 0.55], 0.85), section: 'x:-0.1:1' }] },
  exploded: {
    max: 1040,
    shots: [{ model: NOSE, cam: view([0.0463, -0.12, 0], [2.96, 1.2075, 2.184], 1.75), clip: 'exploded', at: 18.8, height: 1100 }],
  },
  airflow: system('cooling-airflow', 4),
  fluids: system('oil-flow', 4.5),
  ignition: system('ignition-and-spark', 4),
  moving: { max: 760, shots: [{ model: NOSE, cam: view([-0.3, 0, 0], ENGINE_FRONT, 0.62), only: /^(Crankshaft__|Piston|ConRod|Rod)/i }] },
  quiz: { max: 760, shots: [{ model: ENGINE, cam: view(engineMiddle, ENGINE_FRONT, 0.95) }] },
  catalogue: {
    max: 1000,
    sheet: [1240, 880],
    paper: true,
    shots: [
      figure('fig04-crankshaft-assembly', [0, 0, 600, 420]),
      figure('fig07-connecting-rods-pistons-rings', [640, 0, 600, 420]),
      figure('fig15-accessory-housing', [640, 450, 600, 420]),
      figure('fig08-cylinder-assembly', [0, 450, 600, 420]),
    ],
  },
  dissect: {
    max: 1000,
    sheet: [1240, 880],
    shots: [
      { model: 'plane-power-10-1051-alternator', cam: view([-0.001, 0.1155, 0], [0.2, 0.0985, 0.14], 4), clip: 'exploded', at: 9, box: [20, 20, 320, 840] },
      { model: 'electro-mz-6222-starter', cam: view([0.004, 0.0295, 0], [0.263, 0.1165, 0.184], 3.4), clip: 'exploded', at: 9, box: [350, 190, 490, 500] },
      { model: 'slick-4251-magneto', height: 1100, cam: view([0.007, 0.056, 0], [0.19, 0.071, 0.11], 3), clip: 'exploded', at: 9, box: [870, 90, 350, 700] },
    ],
  },
};

/** Models whose share card uses a picture Home has anyway. */
const SAME_AS_HOME = { [NOSE]: 'closed', [ENGINE]: 'quiz' };

/** The picture of a whole model, for its share card (issue #501). */
export const modelPicture = (id) => SAME_AS_HOME[id] ?? `model-${id}`;

/** The picture of a catalogue figure, for its share card. */
export const figurePicture = ({ engineId, figureId }) => `figure-${engineId}-${figureId}`;

/** Every picture to take: Home's, one of each published model as the viewer first shows it, and one of each figure. */
export function allRecipes(models, figures) {
  const whole = models.filter(({ id }) => !SAME_AS_HOME[id]).map(({ id }) => [modelPicture(id), { max: 760, shots: [{ model: id }] }]);
  const drawn = figures.filter(({ engineId }) => models.some(({ id }) => id === engineId)).map((f) =>
    [figurePicture(f), { max: 900, paper: true, shots: [{ model: f.engineId, figure: f.figureId, size: [720, 720] }] }]);
  return { ...RECIPES, ...Object.fromEntries([...whole, ...drawn]) };
}

const sha256 = (text) => crypto.createHash('sha256').update(text).digest('hex');

const brief = (key) => key.replace(/([0-9a-f]{12})[0-9a-f]{52}/g, '$1');

/** The files a model is drawn from, as a short key: its own and, for an engine of a split family library, the family base. */
export function modelKey({ asset, familyVariant }) {
  return brief([asset.sha256, familyVariant?.base?.sha256].filter(Boolean).join('+'));
}

/**
 * What a model looks like, as keys that stay the same while its look does (carry-looks.mjs, issue #658): of the whole
 * model, and of the clips and catalogue figures that last changed at another time. A model whose look was not
 * compared, or was compared for other files than it has now, looks like nothing seen before.
 */
export function lookOf(model) {
  const files = modelKey(model);
  return model.look?.files === files ? model.look : { files, model: files };
}

/** The keys one shot depends on: a figure draws only its own parts, and a clip moves the whole model. */
function shotLook(model, shot) {
  const look = lookOf(model);
  if (shot.figure) return look.figures?.[shot.figure] ?? look.model;
  const clip = shot.clip && look.clips?.[shot.clip];
  return clip ? `${look.model}/${shot.clip}:${clip}` : look.model;
}

/** What a picture was made from: its recipe, the look of its models and its figures. It is retaken when this changes. */
export function madeFrom(recipe, models, figures) {
  const text = JSON.stringify(recipe, (_, v) => (v instanceof RegExp ? String(v) : v));
  const ids = [...new Set(recipe.shots.map((shot) => shot.model))].sort();
  return {
    recipe: sha256(text).slice(0, 12),
    models: Object.fromEntries(ids.map((id) => {
      const model = models.find((m) => m.id === id);
      if (!model) throw new Error(`${id} is not in the registry`);
      const looks = recipe.shots.filter((shot) => shot.model === id).map((shot) => shotLook(model, shot));
      return [id, [...new Set(looks)].sort().join(' ')];
    })),
    ...(recipe.paper && {
      figures: Object.fromEntries(recipe.shots.map((shot) => {
        const found = figures.find((f) => f.engineId === shot.model && f.figureId === shot.figure);
        if (!found) throw new Error(`${shot.model} has no figure ${shot.figure}`);
        return [`${shot.model}/${shot.figure}`, found.sha256.slice(0, 12)];
      })),
    }),
  };
}

export function isCurrent(picture, made) {
  return brief(JSON.stringify(picture?.madeFrom ?? null)) === JSON.stringify(made);
}

/** The recipes, by picture, whose picture is missing or was made from something older. */
export const duePictures = (pictures, models, figures) => Object.entries(allRecipes(models, figures))
  .filter(([id, recipe]) => !isCurrent(pictures[id], madeFrom(recipe, models, figures)));

/** Why a shot cannot be used, or null. `edge` is the strongest coverage (0-255) on the frame's border; `cover` is the
 * share of the frame the subject's box fills. */
export function shotFault({ edge, cover }) {
  if (!(cover > 0.02)) return 'the picture is blank';
  if (edge > 24) return 'the model runs out of the frame';
  return null;
}
