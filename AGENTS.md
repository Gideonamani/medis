# Engineering & Repository Standards (`medis`)

This repository holds parametric `text-to-cad` (`build123d` / OpenCASCADE) engine models, evidence-tagged specifications, research dossiers, verification scripts, and custom workflow skills. It is designed to scale across multiple reciprocating and aircraft engine families and subassemblies.

This is the home of **MEDIS**, the Mechanical Engineering Design Intelligence System: the general tools, skills, checks and release records that understand, change and create mechanical designs, with the Lycoming engines as their first project. The original MEDIS repository (`EngineReverseEngineering_MEDIS`) lived on a local machine that was lost; none of its scripts or documents survived. What it did is being recreated here, so a reference to it elsewhere describes how earlier models were made, not a tool that can be run.

This repository is public. It continues the private [lycoming-io320-ttc](https://github.com/Gideonamani/lycoming-io320-ttc) repository, now a read-only archive, with the full history carried over and personal contact details removed. Issues still open there were carried over (medis #3–#15). Links to `lycoming-io320-ttc` issues and pull requests in older documents are historical records that only the owner can open: do not rewrite them, and never open new work there. Never commit personal contact details; use the GitHub noreply address in commits.

What to build next, and in what order, is in the [roadmap](docs/ROADMAP.md). It also sets out [the four steps](docs/ROADMAP.md#from-family-to-installation-four-steps) every model follows: family, engine model, accessories, powerplant installation.

## What every model must have

MEDIS makes good models of engines, powerplants and accessories. What people do with them is up to students, enthusiasts and designers; lessons, courses and assessment belong to teaching platforms such as 4212PistonEngine. Design every model for these nine characteristics from the start:

| # | Characteristic | The model has it when |
|---|---|---|
| 1 | **Comparable** | It can be viewed next to its reference (manual figure, photo or illustration) from the same angle, with differences noted |
| 2 | **Scalable** | It is built from shared parts, roles and templates, so the next variant needs little new work |
| 3 | **2D walkthrough** | It can produce numbered, IKEA-style step drawings with parts and quantities |
| 4 | **Operates** | Its moving parts move as they do in the real thing |
| 5 | **Explodes and collapses** | It opens into a clear layout and closes again |
| 6 | **Comes apart and goes together** | Its parts come off and go back in a workable order, one step at a time |
| 7 | **Arcade-ready** | Its parts are separate, clearly named and selectable, so games can use it without custom work |
| 8 | **Functions** | Each main part says what it does, with a source |
| 9 | **Faults and condition** | It can show what wrong looks like (worn, cracked, leaking, wrongly fitted), with a source, and never as the default view |

- Only 4 and 5 block a release today (Principle 6). The rest are goals: say in the pull request which ones the model does not have yet. `docs/STATUS.md` lists what the repository can already show.
- If one does not apply, such as operating motion for a gasket, record a short reason. For 4 and 5 that is the written waiver in Principle 6.
- Manufacturer figures stay private: a public comparison uses our own or licensed images, or cites the figure.

## Core Principles

1. **Research Before Sketching**
   - Before sketching a component, use the [research protocol](skills/engine-component-research/SKILL.md) and [dossier template](docs/component-research-dossier-template.md). Record which interfaces are ready to model, which geometry is provisional, and which missing measurements block an interface or verification.
   - Use applicable manufacturer and regulator publications for dimensions, clearances, bolt patterns, and part numbers. Check the project manifest for an archived copy. If the copy is missing, inaccessible, or unsuitable, retrieve the publication online and record the revision, applicability, and exact locator. Archive verified references in the Reference library of the project's Drive and add each one to [the reference register](references/README.md) with its source, hash and the design purpose it was fetched for. Inspect the relevant figures and use identified hardware photos for features they can show.
   - For photo-based geometry, follow [the photo-to-CAD skill](skills/photo-to-cad/SKILL.md) and compare reopened exports against multiple reference views. For a casting, follow [the measured-casting skill](skills/measured-casting/SKILL.md).
   - Tag every numerical parameter in `spec.py` with an explicit evidence category: `documented`, `derived`, `measured`, `reconstructed`, `illustrative`, or `unresolved`, along with exact source locators (document, section, table, page, or figure).

2. **Single Source of Truth & Shared Interfaces**
   - World coordinate convention (all engines, millimetres):
     - `+X` = Forward (toward propeller flange)
     - `+Y` = Left / Port (pilot's left when seated behind engine looking forward; Cylinders #2 & #4 on Lycoming 4-cylinder)
     - `-Y` = Right / Starboard (Cylinders #1 & #3 on Lycoming 4-cylinder)
     - `+Z` = Up (toward crankcase top / flow divider)
     - Origin `(0, 0, 0)` = Crankshaft centerline at the forward face of the crankcase nose (or engine-specific datum declared in `interfaces.py`).
   - All subassemblies import dimensions from `spec.py` and mating datums from `interfaces.py`. Never hardcode mating coordinates in individual part files.
   - Imports go one way: `core`, then `families` and `accessories`, `components`, `engines`, `powerplants`, `scripts`. One engine never imports another; move the shared part down instead. `scripts/check_layers.py` checks it, and its exception list only gets shorter ([CONTRIBUTING](docs/CONTRIBUTING.md#which-folder-may-import-which)).

3. **text-to-cad (`cad`) Conventions**
   - Follow `earthtojake/text-to-cad` conventions: `import build123d as bd` (attribute-style), `@model` on zero-argument build entrypoints, `@memo` on heavy reusable sub-builds, descriptive `.label` and `.color` on every solid.
   - Keep `if __name__ == "__main__":` guards so assembly scripts can import child subassemblies cleanly.
   - Cutaway assemblies mark section-cut faces with cutaway red (`#c62828`).
   - **Keep web files small without changing what is seen.** Every bake goes through `scripts/export_web.py`, which stores each repeated part once and proves that no part moved; never optimize a published model another way. Read its `heaviest parts drawn` line at every bake: a small or hidden part near the top is meshed too finely, so give it the lighter mesh its kind already has (`scripts/web_finishes.py`). Put the size before and after in the pull request.

4. **Validation Ladder (Mandatory Before Release)**
   - Solid validity (`is_valid`, positive volume, non-degenerate bounding box).
   - Dimensional assertions against `spec.py` (bore, stroke, flange pitch circles, overall envelope).
   - Pairwise assembly interference checks for non-mating and clearance-fit pairs. Record the checked pairs and poses, report tolerance, intentional contacts, and geometry excluded from the check.
   - For a multi-part installation, run the [installation-integration skill](skills/installation-integration/SKILL.md) order first: static interference inventory with an intended-contact allowlist, routed lines, then the teardown plan and path sweep. A path sweep cannot see an overlap at rest.
   - Record native CAD inspection, STEP round-trip checks when STEP is delivered, and **reopened GLB** inspection separately. Use the [visual QA skill](skills/cad-visual-qa/SKILL.md) for the commands and coverage.
   - **Static Visual Freeze before motion/baking:** Complete full-context reopened-GLB static renders (assembled/cowling-on, service/cowling-off placed side-by-side against primary IPC figures and hardware photos, open-bay/close-up junctions, and a fast glTF-node static exploded preview) and resolve visual discrepancies *before* running swept-path checks or baking glTF animations.

5. **Cloud-First Storage (Git + Google Drive)**
   - **GitHub** stores: Python CAD modules, `core/` library, `skills/`, `spec.py`, `interfaces.py`, Markdown research dossiers, QA scripts, viewer code, and `drive_manifest.json` (Drive IDs + SHA-256 hashes).
   - **Google Drive** stores: manufacturer manuals (PDF), downloaded reference photographs, exported binary CAD artifacts (`.step`, `.glb`, `.stl`, `.3mf`), and **agent working artifacts** (rendered QA PNGs, visual inspection contact sheets, close-up diagnostics, and review Markdown galleries). Never commit heavy CAD binaries or raw photo archives to Git.
   - **Drive layout.** The project's Drive root is `MEDIS`; [docs/drive-layout.md](docs/drive-layout.md) gives the folders, their IDs and what goes where. Engine work goes under `Engines/<engine>/`, firewall-forward installation work under `Powerplants/<airframe> <serial> – <engine>/`.
   - **Systematic Working-File Archiving**: Because cloud containers are ephemeral, whenever an agent generates rendered images, media, diagnostic sheets, or visual review notes during a task, archive them systematically in Google Drive under a dated folder alongside the deliverable (e.g., `<YYYY-MM-DD> <Task>/Renders/` and `<YYYY-MM-DD> <Task>/Notes/`) and record the Drive folder/file IDs in the PR description and workflow docs for future reference and troubleshooting.
   - For component deliverables, use [the component assembly archive skill](skills/component-assembly-archive/SKILL.md) and record verified Drive links with the release.

6. **Definition of Complete (Mandatory for Every Model)**
   - A model made here is **complete** only when its web GLB carries baked glTF animation clips that really move parts for three roles: **operating** (it working), **exploded** (it coming apart) and **reassembly** (the collapse: it going back together). Operating and exploded must be baked clips. Reassembly is either its own baked clip or the exploded clip played in reverse by the viewer (a `reassembly` motion with `reverse: true` in the animated-study contract); reverse playback counts only when the explode path is clear in both directions. Clips are found by role from their names, in either style the 4212PistonEngine viewer uses (`operating-cycle`, `exploded`, `reassembly`, or `Operating mechanism`, `Exploded overview`, `Reassembly overview`); `releases/completeness.json` lists the patterns.
   - This is measured, not claimed. `python scripts/release_descriptor.py new` reopens the finished GLB, measures every clip (`tools/web-export/inspect_motion.mjs`) and records the result; an empty or frozen clip does not count. `verify` refuses `release_allowed: true` unless every asset is complete (`releases/completeness.json` holds the thresholds).
   - The only exception is a **written waiver** in the release plan (`"waivers": [{"requirement", "reason", "approved_by"}]`) for a part that genuinely has nothing to show, such as a gasket's operating motion. It names who approved it, and the status page keeps listing it as waived. "No time" and "later" are not reasons.
   - `docs/STATUS.md` lists every released or planned model and component variant with its three roles. A model that is not complete there is not finished, whatever its geometry checks say.
   - **Installations.** A firewall-forward installation's operating clip is the propeller and spinner turning on the crank flange (with the engine's internal cycle when it is exported). Parts that do not move when the engine runs, such as baffles and cowling, are released only inside the installation and need no clips of their own; opening a service door or removing a cowl is maintenance, not operating.
   - Plan for it from the start: a subassembly that cannot be exploded (parts without a role in `core/part_roles.py`, parts fused into one solid) or cannot show its motion (the moving parts are not separate, labelled solids) needs a new design, not a late fix. Operating motion needs the moving parts exported: an exterior-only export of an engine cannot have a piston stroke. Design for motion up front, **but freeze static geometry through side-by-side visual review (Principle 4) before running path sweeps or baking clips** so visual geometry changes do not invalidate animation work.

7. **Verify design applicability before reporting a finding**
   - Before reporting interference, declaring a regression or proposing a correction, identify the repository and tested commit, variant or serial range, assembly configuration and pose. Record any experimental overrides and the source of the mating datums in the check report or dossier.
   - Trace both sides of the interface to the installed assembly. Verify that the test fixture, cached geometry and exports represent that revision and configuration. Check recent merges for superseded definitions and compare the dedicated installed check on the same revision when available.
   - Keep historical fixtures explicitly opt-in and label their results separately. If sources disagree or applicability cannot be established, mark the finding unresolved and reconcile the evidence before changing geometry. Preserve the comparison and its disposition in the dossier.

8. **Keep every published Preview Lab model synchronized with validated geometry**
   - After engineering CI passes for a geometry change on `main`, automatically identify every affected preview, including assemblies that consume shared parts. If dependency coverage is uncertain, rebuild all potentially affected models.
   - Build each complete preview and its matching contract from the tested commit. Reopen the exported model, render its thumbnail, and validate the geometry, viewer, thumbnail and any clips under the existing QA rules. Preserve evidence classifications and release status.
   - Archive a new version in Drive, verify SHA-256 hashes, and record the source commit, Drive IDs and hashes in the manifest and Preview Lab registry. Publish the matching assets together and verify the deployed library card and viewer. Prevent older runs from overwriting newer revisions.
   - Track preview publication separately from engineering CI. If automation is unavailable, fails or awaits review, keep the last verified preview, report the stale revision and pending step, and complete the same checks before publishing. A green engineering build alone does not establish preview freshness.

## Tracking design review findings

Record the review on the pull request and track unfinished work in its parent issue. Cite the tested commit, configuration and checks from Principle 7. Give each finding a short ID that stays the same across both records and any re-review.

Only the reviewer sets or changes a finding's class. The PR author may challenge the classification but must never change it. If the reviewer and author disagree, Gideon decides.

- **Blocking** — Resolve and verify the finding before merging the current PR. Link the fix and the result of repeating the failing check in the review thread.
- **Deferred** — State why the current milestone can proceed. Before merging, add an unchecked item to the parent issue with the finding ID, target PR or milestone and a specific check that will demonstrate resolution.
- **Evidence pending** — Identify the missing drawing, measurement or photograph, the assumption it affects and the decision that must wait. Track it in the parent issue before merging and keep the assumption provisional. If the current milestone depends on that evidence, the finding also blocks this PR.

Link the review and issue to each other. At the start of each follow-up PR, check which findings are due. Update the existing checklist items in place. Mark an item complete only after linking the resolving commit or new evidence and recording the verification result.

While any parent issue items remain open, use `Part of #<issue>` in PR descriptions and commit messages. Avoid closing keywords such as `Closes #<issue>` and `Fixes #<issue>` so GitHub keeps the issue open when the PR merges.

## Working with several agents (cloud only)

Claude Code, OpenAI Codex and Google Antigravity all work on this repository, each in its own cloud container. Nothing lives on a local machine, and a container is thrown away after its session: anything left only there is lost.

- **Where things live.** Code, text, specifications and records in GitHub. Reference material (manuals, photographs, papers) and binaries (GLB, STEP, renders) in Google Drive, with their Drive IDs and SHA-256 hashes recorded in this repository.
- **Claim before you start.** One GitHub issue per task. First read the open issues, the open pull requests and the recent branches (`git fetch && git branch -r --sort=-committerdate`) for work that overlaps, then say on the issue that you are taking it.
- **One branch per task, named for its agent**: `claude/...`, `codex/...`, `antigravity/...`. Never push to another agent's branch: open your own, or describe the change on its pull request.
- **Open the pull request early**, as a draft if it is not ready, so the others see the work while it can still change.
- **Shared interfaces change in the open.** What one repository produces and the other reads (the study contract schema, clip names and roles, part catalogues, release records, Drive manifests) changes only in a pull request that says so in its title, with the matching pull request in the other repository linked.
- **Done means checked.** Run the checks below before calling work finished, quote the result, and say plainly what was not checked.
- **Secrets** go in GitHub secrets or the agent's environment settings, never in the repository, an issue or a chat.
- **Toolchain in a fresh container.** `npm ci --prefix tools/web-export` for the optimizer and the motion inspector, and the CAD toolchain from `requirements.lock` into `.venv` exactly as in [CONTRIBUTING](docs/CONTRIBUTING.md). The checks: `python scripts/ci_checks.py --fast`, and when geometry changed, the checks your change reaches (`--changed`, as in [CONTRIBUTING](docs/CONTRIBUTING.md#before-every-pull-request)) or the full run.
- **Long geometry jobs never run in the foreground.** A build, sweep, routing study or check that can take more than a few minutes is started detached (`nohup .venv/bin/python -u script.py ... > log 2>&1 &`), writes its results to disk after every stage, and can resume from them. Watch the log; never pipe the job itself through `grep`, `tail` or `head`. A foreground command that outlives the tool's time limit is moved to a tracked background task that is killed after 30 minutes, and whatever it had only in memory or in a buffered pipe is lost. [CONTRIBUTING](docs/CONTRIBUTING.md#long-running-jobs) has the pattern.
- **The other repository.** The 4212PistonEngine repository (Gideonamani/4212PistonEngine) is the teaching site that shows these models. It reads the study contracts, part catalogues and Drive files this repository produces.

## Preview Lab UI

Any change under `preview-lab/src/ui/` follows the [design system](docs/preview-lab/DESIGN_SYSTEM.md). Read it first; the rules in short:

- **Design first.** UI is drawn in FigCraft by the owner and coded after approval. Name the design screen or component you implement in the pull request. If there is none, say so on the issue and ask; do not invent a look.
- **Colours are tokens** from `preview-lab/src/ui/theme.css` (`var(--surface-elevated)`), never a hex, `rgb()` or named colour. Selected and pressed look the same everywhere: a `--text-primary` fill with `--surface-base` text. Teal is for progress, not for "on".
- **No bare browser buttons.** Use `.button-primary`, `.button-outline`, `.text-button`, `.icon-link` or `.chip`. Touch targets are at least 44 px. Radius, shadow and font come from tokens.
- **The check must pass**: `npm run check:ui` in `preview-lab` (it is part of `npm test`, so CI runs it). It fails on a new literal colour or a restyled button with no background. Never add to `preview-lab/tests/ui-style-baseline.json` to get past it; when you fix an entry, delete it. A literal with a real reason takes `/* ui-style-allow: reason */`.
- **Done means seen.** Put a screenshot of the changed screen in the pull request, next to its design export, on a 390 px phone and on a computer, in `teal-dark` and in a light theme. The check cannot see layout; say what you did not look at.

## Keyword: "MEDIS accessory"

A research dossier uploaded with `/accessory` or the words "MEDIS accessory" means: follow [the accessory routine](skills/accessory-from-dossier/SKILL.md) through to a pull request.

## Design reflection

After a research, modeling, or verification step, capture a short takeaway when a decision, failure, or finding would help the next assembly. Use the [design reflection template](docs/design-reflection-template.md) and link the evidence, check, or unresolved measurement from the component dossier or handoff. Carry the reusable practice into MEDIS and keep variant-specific evidence with the component.
