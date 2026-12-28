# Project roadmap

The owner's plan of 27 December 2026, kept here so every agent works from the same one. Dates are planning targets, not promises. The engine order was first set out in [#101](https://github.com/Gideonamani/medis/issues/101); where the two differ, this page is newer. What is actually finished is in [STATUS.md](STATUS.md).

## The idea

> Every new model should either introduce a new engineering concept, validate the reusability of our modelling architecture, or accomplish both.

Model a machine once and explain it in a hundred different ways. So we build a **family** of machines and use their differences, rather than collecting engines.

## The nine powerplants

| # | Aircraft | Engine | What it adds | Priority | State on 27 December 2026 |
|---|---|---|---|---|---|
| 1 | Cessna 172P | O-320-D2J | The conventional tractor layout | Existing | Published; refining ([#11](https://github.com/Gideonamani/medis/issues/11)) |
| 2 | Piper PA-30 Twin Comanche | IO-320-B1A | Fuel injection, a twin, feathering | Existing | Published; refining |
| 3 | Piper Archer II | O-360-A4M | Displacement: a 172P with a bigger engine | Immediate | Under way ([#589](https://github.com/Gideonamani/medis/issues/589), pull request #594) |
| 4 | EM-11C Orka | IO-320-B1A | A pusher, and how it is cooled | Immediate | Under way ([#608](https://github.com/Gideonamani/medis/issues/608), pull request #614) |
| 5 | Robinson R22 Beta | O-320-B2C | A helicopter drive, and forced-air cooling | Immediate | Started: branch `antigravity/r22-powerplant-o320-b2c` |
| 6 | Piper PA-24-250 Comanche | O-540-A1D5 | Six cylinders and dynamic counterweights | High | Engine research ([#618](https://github.com/Gideonamani/medis/issues/618)) |
| 7 | Super Decathlon | AEIO-360-H1B | Oil supply when inverted | High | Not started |
| 8 | Cessna U206G Stationair | IO-520-F | Continental's way of building an engine | Strategic | Not started |
| 9 | Beechcraft Baron G58 | IO-550-C | A high-performance twin | Strategic | Not started |

Lycoming's own application table (SSP-110-3) confirms rows 4 to 7: the engine and aircraft are listed together (it says R-22, without naming the Beta). Rows 8 and 9 are Continental's and are not checked yet. Each aircraft's serial number and modification state still has to be chosen before its installation starts.

**Build order:** 172P and PA-30 refinement, Archer II, Orka, R22, O-540-A4E5, Comanche 250, Super Decathlon, IO-520-F, Stationair, IO-550-C, Baron.

## Decisions

- **The Orka stays as the pusher.** It uses the LIO-320-B1A in one nacelle and the IO-320-B1A in the other.
- **The special 360 is the aerobatic AEIO-360**, not the AEO-360. It gets a demonstrator of the inverted oil system.
- **Two O-540s.** Finish the O-540-A4E5, which establishes the six-cylinder family. Then derive the O-540-A1D5 from it, and install the A1D5 in the Comanche.

## Settle first

Both affect four-cylinder models that installations are built on, so they come before more installations are frozen.

1. **[#602](https://github.com/Gideonamani/medis/issues/602):** the fours' case nose and propeller flange stood 20 and 22 mm too far back. Settled by [independent readings](../families/lycoming_parallel_valve/research/front_end_stations.md): the four-cylinder engines and both finished installations moved.
2. **[#575](https://github.com/Gideonamani/medis/issues/575):** the O-360's piston skirt overlaps the crankshaft at bottom dead centre.

## Five layers of reuse

Each layer is configured and checked on its own.

| Layer | Reuse expected |
|---|---|
| Standard hardware | Very high |
| Accessories | High |
| Engine architecture (case, cylinders, gears) | High within a family |
| Engine configuration (one dash number) | Moderate |
| Aircraft installation | Lower |

## Effort, novelty and reuse

The owner's estimates out of 5. They are not calibrated: correct them when a model is finished.

| Model | Effort | New ideas | Reuse of our parts |
|---|---|---|---|
| Archer II | 2 | 3 | 5 |
| Orka | 3 | 5 | 5 |
| R22 | 4 | 5 | 4 |
| Comanche 250 | 3 | 4 | 4 |
| Super Decathlon | 4 | 5 | 3 |
| Stationair | 5 | 5 | 2 |
| Baron | 4, if the IO-520 is finished | 4 | 3 |

The Comanche's effort was set before the A1D5 was compared with the A4E5. The [comparison](../engines/lycoming_o540_a1d5/research/01_differences_from_a4e5.md) shows another case, other cylinders and another governor drive, so 3 may be low.

## Phases

| Phase | Target dates | Work |
|---|---|---|
| 1. Consolidate | 27 to 29 December | #602, #575, a configuration matrix, the O-540-A4E5; collect R22, Super Decathlon and Continental references |
| 2. Immediate models | 30 December to 3 January | Archer II, Orka right nacelle, the R22's engine and datums, a standalone six |
| 3. Widen | 4 to 10 January | R22 installation, O-540-A1D5, start the Comanche, inverted-oil demonstrator, IO-520 research |
| 4. After classes resume | Later | Super Decathlon, IO-520-F, Stationair, IO-550-C, Baron |

## Four streams of work

| Stream | Work |
|---|---|
| A. Engine architecture | The O-540s and the four-cylinder corrections |
| B. Aircraft integration | Archer II |
| C. Alternative installations | Orka, then R22 |
| D. Research and verification | AEIO-360, Continental |

The owner is chief engineer and technical director. The working rules:

- One stream owns a shared family at a time. Freeze its interface sizes once they are verified.
- Installations use published interfaces; they do not change them.
- Group shared changes, then run the checks the change reaches. Keep the full run for changes that touch every model.
- Build previews separately from the engineering checks. One shared casting change (#587) cost about 474 runner-minutes.

## How finished a model is

| Level | Meaning |
|---|---|
| L1 | Engineering layout |
| L2 | Classroom ready |
| L3 | Systems ready |
| L4 | Detailed reference |

Targets: 172P L4; Twin Comanche L3; Archer II, Orka and R22 L2; Comanche L1 to L2; Super Decathlon L1 with the oil demonstrator; Stationair and Baron research only.

These levels say how much detail a model has. They do not replace [Principle 6](../AGENTS.md): at any level, a model is released only when it operates, explodes and goes back together, or has a written waiver. At every level, guessed shapes and unresolved evidence are marked as such.

## Comparisons the fleet makes possible

| Pair | What it shows |
|---|---|
| 172P and Twin Comanche | Carburetor against fuel injection |
| Twin Comanche and Orka | The same engine pulling and pushing |
| 172P and R22 | An aeroplane's and a helicopter's drive and cooling |
| 172P and Archer II | 320 against 360 |
| Archer II and Comanche | Four cylinders against six |
| Archer II and Super Decathlon | Normal against inverted oil supply |
| Comanche and Stationair | Lycoming against Continental |
| Stationair and Baron | One engine family, single against twin |

MEDIS supplies the models and the side-by-side viewer, so the [compare switcher (#141)](https://github.com/Gideonamani/medis/issues/141) moves up. The lessons and practicals themselves belong to teaching sites such as 4212PistonEngine.

## After the Archers: automate the design process

**When:** as soon as the Archer II and Archer III are listed in the Preview Lab. The owner asked on 28 December 2026 to be reminded then. **Status:** a draft to discuss, nothing decided.

**Aim:** from an engine or aircraft designation to an accurate, good-looking 3D model, with the owner deciding only what evidence cannot.

The owner's first questions: what is needed, where is it found, how is it organised, and in which ways do the parts fit together?

| Stage | What we feed it | Already here | Missing |
|---|---|---|---|
| 1. Collect | Family and accessory dossiers; engine and aircraft manuals, parts catalogues, bulletins, type certificates, accident reports; photographs of the exterior, cowling off, bare cowlings, firewall, spinner, single parts | [Research skill](../skills/engine-component-research/SKILL.md), [dossier template](component-research-dossier-template.md), [reference register](../references/README.md) | A checklist per variant that says which documents and views are still absent **before** modelling starts |
| 2. Break down | Parts catalogue figures and tables | Part roles, part names with numbers | The parts list read from the catalogue and compared with the model's parts |
| 3. Fit together | Mating faces, bolts, axes, hoses | `interfaces.py`, intended contacts, explode order | One list of which part joins which, and how, so a moved face shows everything that must follow |
| 4. Shape | Dimensions and photographs | [Photo to CAD](../skills/photo-to-cad/SKILL.md), [measured casting](../skills/measured-casting/SKILL.md), evidence tag on every number | A kept tool that solves several photographs together and lays the model over them |
| 5. Check and publish | The finished model | [Cowling-off checklist](../skills/firewall-forward-review/cowling-off-checklist.md), overlap, takedown and motion checks, visual review, release records | One command that runs the stages, stops at set points and says what it needs |

**What the Archers taught.** The Archer III's exhaust was modelled wrongly because its parts catalogue arrived after the model did (stage 1). Its shape came right only when three photographs were solved together (stage 4), and that code was never kept. A leaning firewall touches the mount, both cowlings and every firewall part (stage 3).

**Suggested order:** the checklist, the photograph tool, the catalogue comparison, the joints list, then the single command. One agent working through the stages comes before several specialised agents. Try it first on the Comanche 250 with the O-540-A1D5: close enough to reuse parts, different enough to show the gaps.

**Measure from the first run:** rounds of visual correction, times the owner had to step in, share of dimensions that are documented, and CI minutes for each release.

## Keeping this page true

Change a row in the pull request that changes its state. Record a changed decision here with its date. Put each model's tasks in its own issue.
