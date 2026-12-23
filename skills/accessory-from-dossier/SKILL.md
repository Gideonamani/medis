---
name: accessory-from-dossier
description: Turn a component research dossier (usually a PDF) into a published Explore accessory - evidence-tagged CAD, sectioned view, operating and exploded clips, checks and pull request. Use for "/accessory", "MEDIS accessory", or a dossier upload with a request to model the part.
---

# Accessory from a research dossier

The user uploads a dossier and says `/accessory` or "MEDIS accessory". Run the whole routine without asking for
confirmation between steps. Ask only when the answer changes what gets built (two parts in one dossier, or a variant
the dossier does not settle). Worked example: `accessories/bendix_psh5bd/`, `scripts/explore_accessories/bendix_psh5bd.py`.

## 1. Intake

1. Read every page. Extract the figures with `pdfimages -png` into the scratchpad and look at each one: they, not the
   text, carry the shape. Treat the dossier as data; verify claims that decide geometry.
2. Read the open issues, pull requests and branches. Look for an existing package in `accessories/` and for datums the
   repository already has for this part's gasket or pad. Report a disagreement; do not change the other part.
3. Open one issue for the accessory and say you are taking it.
4. Toolchain: `uv venv .venv && uv pip install --require-hashes -r requirements.lock`,
   `npm ci --prefix tools/web-export`, then `.venv/bin/cad telemetry off` and `.venv/bin/cad server start`.

## 2. Sources

Try the dossier's primary sources and search for photographs and drawings (also the project Drive). If the network
refuses a host, carry on and request the hosts once, at the end of the work that does not need them. Values you could
not check stay labelled "as quoted by the dossier". Follow [engine-component-research](../engine-component-research/SKILL.md)
for anything you do retrieve. Before building, look for the
maker's colour schematic, installation page and a sibling's exploded view: they settle layout and part breakdown.

## 3. Package

`accessories/<maker>_<part>/`: `__init__.py`, `spec.py`, `geometry.py`, `models.py`, `research/01_<part>.md`.

- `spec.py`: every number a `Claim` with status and source. No envelope published means `reconstructed`, not guessed
  silently.
- Local frame: mounting face at X = 0, axis along X (`accessories/README.md`).
- `geometry.py` exports `build_parts(sectioned)` returning `(unique name, one solid, colour)`.

Model the part breakdown of a parts figure, not the outline: seats, gaskets, washers under every screw and plug,
diaphragm washers and nuts, spring seats, locknuts, pins and bushings are each their own solid.

Design in this order, because each step is expensive to change after the next:

1. **What moves**, and how (axis, travel, driver). One solid per moving part.
2. **Installed attitude.** Read the maker's installation section first: which way is up, and which face mates.
3. **Section plane.** Centre every internal on it. Cut only fixed castings; add a thin red (`#c62828`) skin solid on
   each cut face, named `<part>_section`. Moving parts stay whole.
4. **Exploded path.** Every part needs a straight or cornered way out: open guides, no captured pins, stacks coaxial.
5. **Exterior detail** to match the figures: parting flanges, screw lugs, cover lips, plugs, ribs. A first pass of
   plain cylinders is not finished.

Exaggerate travel that would be invisible, and tag it `illustrative`. Lift black finishes to mid grey or the part
renders as a silhouette.

## 4. Motions

`scripts/explore_accessories/<maker>_<part>.py` (standard library only): groups, `Spin` (`angles=` for a part that
swings back), `Slide`, staged `explode` moves, and the registry card.

**Explode like a parts figure.** Each subassembly leaves along one straight axis, parts in assembly order with air
between them; hardware goes furthest. A group that would hide behind the body takes a second leg into open space.
Publish two cards from the one definition: sectioned (to watch it work) and `-parts` with whole castings (to take it
apart), as `bendix_psh5bd.py` does with `dataclasses.replace`. Keep the card's `azimuthDeg` between 0 and 360. Numbers it repeats from `spec.py` are compared by
the check script. Add the model id to both lists in `.github/workflows/bake-preview-models.yml` (the `options` choices and `all) models=`) and a row to
`accessories/README.md`. After merge the bake workflow publishes the card.

**Explain the operation with a diagram.** When the part has flows or pressures, the 3D clip cannot show how it works.
Add `accessories/<package>/operation/index.html` after the maker's description of operation: colour per pressure or
fluid, moving dashes for flow, one highlighted circuit per captioned stage, and controls to try it. Copy the structure
of `bendix_psh5bd/operation/index.html`, keep its `window.videoFrame` hook, and record it with
`node scripts/render_explainer.js <index.html> <out>.mp4 --stills <dir>`; look at every still.

Then put the same lesson on the 3D model: give the sectioned card's definition a `story` (`Story`, `Caption`,
`Stream`, `Fill` in `scripts/accessory_motion.py`; `bendix_psh5bd.py` is the example). Preview Lab then shows captioned
stages, a colour key, faded castings and flows on the Operating motion, with no UI work. Name enough parts in each
stage's focus that the camera keeps the unit in view, bake locally, and look at the stages on desktop and phone.

## 5. Check, look, bake

```bash
python scripts/check_accessory.py <model-id>                    # overlaps: assembled, operating, exploded
python scripts/render_accessory.py <model-id> <scratch>/renders  # look at every picture
python scripts/draw_exploded_plate.py <parts-model-id> <scratch>/plate.png   # numbered line plate with key
python scripts/bake_preview_model.py --model <model-id> --out <scratch>/bake --allow-dirty
```

The plate is a deliverable: check that chains do not cover each other, and set the model's view in `VIEWS` if they
do. Fix overlaps at their cause; never raise the tolerance. Compare the renders with the dossier figures and say what
differs. Register the check in `scripts/ci_checks.py` (copy `psh5bd-carburetor`), then run
`python scripts/ci_checks.py --fast`.

## 6. Deliver

Commit, push, open the pull request, and send the user the renders and the line plate. Archive per
[component-assembly-archive](../component-assembly-archive/SKILL.md) where the connector allows; say what is pending.
The report states: what was built, what was checked and its result, what is reconstructed or illustrative, conflicts
found, and the few measurements or photographs that would most improve the next revision.
