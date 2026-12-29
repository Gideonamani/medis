# Working in this repository

Short rules that keep parallel work from colliding. They come from what went wrong in the first four days: three
branches rebuilt crankcase and cylinder work that other branches then landed, one integration branch carried 58 commits
for three days, and the CAD builds depended on whichever `cad` happened to be installed.

Students and first-time contributors: [`docs/STUDENT_GUIDE.md`](STUDENT_GUIDE.md) explains the ways to help, with or
without code, and the issue forms to use.

## Before you start

1. **Claim the work.** Add a row to *Work claims* in [`docs/wave_plan.md`](wave_plan.md): component, branch, owner,
   status. One owner per component. If a row already exists, talk to its owner or pick something else.
2. **Name the branch yourself.** Do not leave a session on an auto-generated `ccr-…` name.

<!-- docs-fresh: ignore-start -->
| Kind of work | Branch name | Example |
|---|---|---|
| A wave task | `wave<N><letter>/<component>` | `wave2b/cylinder-assembly` |
| Promoting finished work to `main` | `integrate/<slice>` | `integrate/78528-oil-pump` |
| A fix | `fix/<what>` | `fix/cowl-intersect` |
| A release | `release/<release-id>` | `release/io320-web-0.1.0` |
| Docs and housekeeping | `chore/<what>` | `chore/status-page` |
<!-- docs-fresh: ignore-end -->


## Toolchain

Install exactly what CI installs. Never `pip install cad` unpinned.

The quickest route is a GitHub Codespace (**Code**, then **Codespaces**): [`.devcontainer/setup.sh`](../.devcontainer/setup.sh)
installs the steps below, starts the cad server and runs the fast checks. On your own computer:

```bash
uv venv && source .venv/bin/activate          # Python 3.13, see .python-version
uv pip install --require-hashes -r requirements.lock
cad server start
```

To change a version, edit `requirements.in`, regenerate the lock (the command is in that file), and run the full checks.

## Which folder may import which

Imports go one way, so that a change reaches only what is built on it and a new engine family starts from shared code
rather than from another engine:

| Folder | May import |
|---|---|
| `core` | nothing of ours |
| `families` | `core` |
| `accessories` | `core` |
| `components` | `core`, `families`, `accessories` |
| `engines` | the four above |
| `powerplants` | the five above |
| `scripts`, `tools` | anything; nothing above may import them |

One family, one engine or one installation never imports another. When an engine needs a part another engine has, move
the part down: to the family, or to `core` when it knows nothing of any engine (`core/shape_ops.py`).

`scripts/check_layers.py` checks this in the fast checks. `scripts/layer_exceptions.json` lists the imports that still
break the rule, each with its reason. Never add one to get past the check: CI compares the list with `main` and refuses
more entries of any kind. When you remove such an import, delete its entry. Imports are all the check sees; a file read
by path or a number copied by hand still has to be kept out by you.

## Before every pull request

```bash
python scripts/ci_checks.py --fast      # registry, spec invariants, unit tests, compile, status page; needs no CAD runtime
python scripts/ci_checks.py             # also builds the models and runs the geometry checks; run it if you touched geometry
python scripts/generate_status.py       # if you changed the registry, a spec.py, a configuration, a drive manifest, a Preview Lab model or an Arcade activity
```

The fast checks include `scripts/check_coordinates.py`. In files that place parts on an engine (`powerplants/` and the
engines' route files) it counts typed XYZ coordinates such as `(212.0, -48.5, 96.0)`, because a typed point stays put
when the part it hangs on is redesigned. Today's are grandfathered per file in `scripts/coordinate_allowance.py`, and a
file may not go over its count. Take a new point from a datum or a skeleton frame instead (or a port, once parts publish
them), or end the line with `# xyz-ok: <source>` when the number is a fixed fact from a manual. When you remove some,
lower the count with `python scripts/check_coordinates.py --write-allowance`.

**Unit tests that need CAD.** The fast job has no CAD, so such a test may skip there
(`@unittest.skipUnless(importlib.util.find_spec("build123d"), "needs CAD")`). `scripts/ci_checks.py` finds every test
module that can skip and runs it again in a CAD shard, where a skip is a failure. There is nothing to register, and a
skipped test that no other job runs fails the check.

CI runs the same commands. A check marked `known_fail` in `scripts/ci_checks.py` is a build that fails under the pinned
toolchain for a written reason; it does not block you, but if you fix it, CI will tell you to promote it to `pass`.

In CI the CAD checks run as parallel shards (`python scripts/ci_checks.py --list` shows each check's shard). A check that
takes more than a few minutes should get a shard of its own (`shard=` in `CHECKS`); the matrix picks it up by itself.
The `verify` job merges the shards into the single `ci-results` artifact a release descriptor cites, and fails if a check
is missing or ran twice. To run one shard locally: `python scripts/ci_checks.py --shard pa30-propeller`.

On a pull request CI runs only the CAD checks your change can reach: the static import closure of each check, worked out
by `scripts/ci_checks.py` with the standard library alone. The rest are recorded as `unaffected`. When in doubt it runs
more, never less: the lock file, workflows, `tools/`, a deleted module, or a data file in a folder with no Python runs
everything. An engine's spec and interfaces are imported by name through the engine registry, which the scan follows from
`variants.LOADED_BY_NAME`: a check that names no engine is taken to load them all, unless its `engines` in
`scripts/ci_checks.py` says which, and it fails if it then loads another. A push to `main` is scoped the same way against the commit `main` was at before the push, but only when
CI's `verify` passed on that commit, so every check skipped there passed on the same inputs one commit earlier (#328).
When that commit has no passing `verify` (still running, failed, or a force push), the push runs everything. Manual runs
and the weekly schedule always run everything. To run what CI will run for your branch:

```bash
git diff --name-only origin/main...HEAD > changed.txt
python scripts/ci_checks.py --changed changed.txt --plan    # which shards, which checks are unaffected
python scripts/ci_checks.py --changed changed.txt           # run them
```

The toolchain (`.venv`) and the web-export optimizer (`node_modules`) are cached whole in CI, keyed on `requirements.lock`,
the Python version and `package-lock.json`, so a shard starts on its checks without reinstalling.

A check that needs geometry it does not test, such as the engine a propeller bolts to, should build it through
`scripts/geometry_cache.py` (`cached_parts`). It reuses the solids while everything the builder can reach is unchanged:
the builder's own source and the helpers and constants of its file it uses, the full import closure of every module it
imports, `requirements.lock` and the Python version. Anything else rebuilds them; CI keeps the cache between runs. A
check script should also run inside `scripts/check_memo.py`'s `run_memo()`: `cad` memoises `@memo` builders only inside
a model build, so without it a check rebuilds the same part every time it is asked for.

The Preview Lab bake shares the eleven D2J engine groups between the standalone and C172P
builds. Pass `--engine-cache build/preview-bake/engine` to reuse them across sequential bakes.
The workflow restores only `groups-v1`. A builder keeps the versions the run used and the three
most recently used others; the key includes the active build123d and OCP versions. A builder reading non-Python files must
declare those repository-relative paths with `data_files`. The legacy unkeyed index is ignored.
Use `MEDIS_BREP_CACHE=0` for a cold bake or omit `--engine-cache`. Do not share a writable
cache between concurrent processes building the same group. Run
`python -m scripts.check_preview_cache` with the CAD environment for an isolated full engine
comparison of uncached, populated, warm and one-evicted-group runs. These timings exclude
meshing, animation and packaging. Installation-only hardware is still rebuilt.

Engines are made of many of the same parts, so a part is stored by what it is, not by the engine it was built for. A
builder marks such a part with `core.shared_parts.shared(build, *values)`, where the values are plain and are all that
the part depends on: the O-320-D2G's crankcase halves have the O-320-D2J's datums, so they are the D2J's. When you add
a builder that several engines use:

- Work out the engine's values first and pass those, never the engine's name. A group that takes no engine at all, such
  as the valve train, needs nothing more.
- A builder that reads many datums takes a `Datums` holding only the names it declares (`crankcase.half_inputs`). It
  fails on a name that was not declared, so a new datum cannot be left out of the key.
- `shared` returns copies you may move and relabel. Do that outside the shared builder, so that a cylinder's number or
  an engine's label is not part of what is stored.

A check over a whole engine should also split its build into groups and its meshing into parts, so that a run after a
small change pays only for what changed. `scripts/check_o320_full_assembly.py` is the pattern. It builds the groups
`standalone_engine.standalone_groups` lists, each through `geometry_cache.cached_list`. It then reads each solid back
through `scripts/audit_mesh_cache.py`, keyed on the SHA-256 of the solid's BREP, and re-meshes a part only when
that hash, the deflections, the loader or the toolchain changed. A change to one subassembly module rebuilds that
module's groups and re-meshes only the parts whose geometry moved. The reopened meshes are identical to what a full GLB
gives (`scripts/test_audit_mesh_cache.py`). `--prune-cache` removes the mesh entries the run did not use.

Every pull request that can reach the O-320-D2J also gets a change report (`scripts/change_report.py`, its own CI
shard). It builds the engine through the same caches, fingerprints each of its parts (`core/fingerprint.py`: volume,
area, centroid, bounding box) and compares them with `engines/lycoming_o320_d2j/fingerprints.json`. The job summary
lists the parts whose shape changed, the parts that moved or turned, and the parts added or removed. It never fails the
run. When your change is meant to move parts, run `python scripts/change_report.py --update` and commit the new
baseline with it, so the baseline's diff shows the same parts and the next pull request starts from your geometry.

Before adding a check, profile it: build only what it tests, and do not repeat an OCCT call (a bounding box, a boolean,
a rebuild) whose result is already known. OCCT's booleans already use every CPU, so a process pool does not make them
faster. `CAD_GEOMETRY_CACHE=0` and `CAD_RUN_MEMO=0` turn the two off.

Also tick the validation ladder in the pull request template: solid validity, dimensions against `spec.py`, interference
checks, and the reopened GLB views. Tag every new number in `spec.py` with an evidence category and a source locator.

## Merging

- **Integration and long-lived branches: merge commit, not squash.** Squashing leaves the branch behind `main` and forces
  the next sync to untangle it.
- **Short-lived single-purpose branches** may be squashed.
- **Merge `main` into any branch that lives longer than a few days**, at least every few days.
- **Delete the branch after merging.**

## Abandoned or superseded work

Do not leave the branch around. Tag the tip, then delete the branch, so the commits stay reachable and the branch list
stays readable:

```bash
git tag -a archive/<branch> <tip-sha> -m "What this held, and what replaced it"
git push origin archive/<branch>
git push origin --delete <branch>
```

## Releases

A release is a record, not a folder of files. See [`releases/README.md`](../releases/README.md). In short: export the GLB
with `cad`, shrink it with `scripts/export_web.py` (the size budget is in `releases/web-budget.json`), write the descriptor
with `scripts/release_descriptor.py`, upload the files to Drive and record their IDs. Binaries never go in Git.
`release_allowed` stays `false` until a person has checked the upload and the model; `verify` refuses `true` unless the
record proves it.

**No model is complete without motion.** The record must also show, for every asset, the three clip roles
(operating and exploded baked, reassembly baked or the exploded clip in reverse; found by name), each measured from the finished GLB to really move parts,
or a written waiver with a reason and who approved it (AGENTS.md, principle 6; thresholds in `releases/completeness.json`).
`docs/STATUS.md` has a Completeness table for every model and component variant: a **no** there means unfinished.

## Settings that only the repository owner can switch on

These are GitHub settings, so no file in the repository can turn them on:

1. **Settings, General, Pull Requests: "Automatically delete head branches".**
2. **Settings, Branches: protect `main` and require the `verify` check** (the last job of the CI workflow).

## A check that is slow

Find out where the time goes before you give it a bigger timeout: `py-spy dump --pid <pid>` a few times shows the line it sits on. The usual causes:

- **Moving a part that is still in its assembly.** build123d's `moved` copies the parent, and so every part beside it. Take parts out with `core/leaves.py`. It cost the O-320-H2AD crankcase check three minutes and most of its 10 GB.
- **A distance test before an overlap.** Between two large castings the distance took 63 s and the overlap 1 s. Compare bounding boxes, then measure the overlap. Measure a distance only when the check reports it.
- **Building a part again.** `with sharing(once)` (`scripts/part_store.py`) builds a `shared` part once and keeps it between runs.
- **Measuring what another engine already measured.** `scripts/proofs.py` keeps measurements of parts and pairs of parts; see [Engine checks that scale](#engine-checks-that-scale).
- **Independent work one after another.** CI has four cores. Use a process pool with `spawn`: a process forked after the CAD kernel has started hangs.

When you make a check faster, compare its `--json` with the old version's.

## Engine checks that scale

A family has dozens of engines made of mostly the same parts. A check that costs minutes per engine cannot be kept, so an engine check measures each part and each pair of parts once, for all engines:

- **Parts are not opened.** `scripts/stored_parts.py` reads label, box, role, motion, volume and fingerprint from the geometry store's manifest. The BREP is loaded when a check asks for `.solid`. The fingerprint is the hash of the BREP: the geometry and where it stands.
- **Measurements are kept, verdicts are not.** `scripts/proofs.py` stores a gap, an overlap or a swept path under the fingerprints, the motion, and the source of the module that measures. Limits and rules are applied on every run.
- **Measuring code stands alone.** `core/glb_meshes.py`, `core/mesh_contact.py`, `core/explode_paths.py` and `core/routing/measure.py` hold no rule or limit, because an edit to one of them measures everything again.
- **The engines of a family share a CI job**, and so a store. A new engine joins it with the `audit` of its registry entry (`engine.json`).
- **The weekly run trusts nothing** (`CAD_PROOFS=0`): it measures everything again and fails if a stored measurement differs. Use it locally when you doubt one.

- **One pair in any other check**: `measured("overlap", function, a, b)` in `scripts/proofs.py`. The key holds the whole file the function is written in, so its helpers and constants belong in that file. `interferences()` does this already.
- **`@memo` builders are kept between runs** when the check calls them inside `run_memo()` (`scripts/check_memo.py`).
- **A check that passed on the same inputs is not run again.** `verify` records the hash of what each check read when it passed, and `scope` skips it while nothing in that hash changes. The weekly and manual runs skip nothing.

A new gate over parts or pairs takes a `remember` argument and does the same. Test it as `scripts/test_proofs.py` does: a planted fault must be found with a warm store.


## A part that fails only now and then

The CAD versions are the same here and on GitHub (`requirements.lock`), and the runners' system is pinned in the workflows. A part that is a valid solid in one run
and not in the next is drawn too close to the edge: faces that lie on one another, or miss by a tenth of a millimetre, leave the result to the rounding. Do not just
run it again. Nudge its sizes by 1e-6 to 1e-3 mm a few dozen times, and if some builds break, redraw it so that parts overlap clearly: turn stacked rings as one
profile, and end a boss well inside a face or well outside it. `scripts/test_plane_power_frames.py` is an example; the old drawing broke 7 times in 60 (#658).

## Long-running jobs

Geometry work here is slow: the C172P installation takes about 8 minutes to build and a routing study can take an hour. An agent's foreground command that outlives the tool's time limit is moved to a tracked background task, and that task is killed after 30 minutes. A job killed that way loses everything it held in memory, and a pipe such as `| grep` holds back all its output until the job ends. The #71 muffler study lost a 40-minute run like this.

1. **Start it detached, unbuffered, into a log** in your scratch directory:
   ```bash
   nohup .venv/bin/python -u scripts/study_c172p_muffler_position.py --parts-cache "$S/inst.pkl" --final --json "$S/final.json" > "$S/final.log" 2>&1 &
   ```
2. **Checkpoint.** A long script writes its results file after each stage, not only at the end (`--json` in the study and the story-path sweep), and can pick up from it (`--reuse-risers`, `--parts-cache`). Build expensive inputs once and reuse them (`--parts-cache`, `scripts/geometry_cache.py`).
3. **Watch the log, not the job.** Wait on a condition that matches the finish and every failure, e.g. `until grep -qE "^exit|Traceback" log || ! pgrep -f script >/dev/null; do sleep 5; done`, and filter only the log (`grep --line-buffered`).
4. **One geometry job at a time.** The container has about 15 GB, and two installation-sized jobs can run out of memory, which also kills a job without a message.

