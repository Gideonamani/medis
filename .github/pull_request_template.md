## What and why

<!-- One paragraph. Link the research dossier or the work claim in docs/wave_plan.md. -->

## Validation ladder

Tick what applies; write "n/a" with a reason for what does not. See AGENTS.md.

- [ ] Solids are valid, volumes positive, bounding boxes sane
- [ ] Dimensions asserted against `spec.py`
- [ ] Interference checked for non-mating and clearance-fit pairs. Record the method, pairs, poses, tolerance, and exclusions
- [ ] Native CAD inspected and reopened STEP validity recorded for the delivered STEP
- [ ] Final reopened GLB inspected from several angles, including applicable junctions
- [ ] Installed service access checked in the applicable panel and seal states
- [ ] New numbers in `spec.py` carry an evidence category, applicable source revision, and exact locator
- [ ] The model is **complete**: operating and exploded clips baked in, reassembly baked or declared as reverse of exploded, all measured (or a written waiver in the plan, with the approver). Say "not yet" if this PR leaves it incomplete: `docs/STATUS.md` will list it.

## Preview Lab UI

Only for a change under `preview-lab/src/ui/`; write "n/a" otherwise. See [the design system](../docs/preview-lab/DESIGN_SYSTEM.md).

- [ ] Design screen or component this implements: <!-- name it, e.g. "D5 · Arcade" or "Present dock" -->
- [ ] Colours are tokens, buttons are components, and `npm run check:ui` passes with no new baseline entry
- [ ] Screenshots beside the design export: 390 px phone and computer, `teal-dark` and a light theme
- [ ] What I did not look at:

## Project records

- [ ] `python scripts/ci_checks.py --fast` passes (and the full run, if geometry changed)
- [ ] `docs/STATUS.md` regenerated if the registry, a spec, a configuration or a Drive manifest changed
- [ ] Component releases and configurations updated if a new module is meant to be released
- [ ] No CAD or photo binaries committed (they live in Drive)

## Merge method

Integration and long-lived branches: **merge commit**. Short-lived single-purpose branches may be squashed.
