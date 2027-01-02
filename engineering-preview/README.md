# Engineering previews for the Comanche 250

Part of [#722](https://github.com/Gideonamani/medis/issues/722). A preview answers “what did this revision build?”.
It gives no clearance approval and makes no change to the Preview Lab catalogue or Pages deployment.

## Request a review

Once the workflow is on main, choose **Actions → Engineering preview → Run workflow**, select main,
enter the open PR number and its full 40-character head SHA, and choose a target.

| Target | Content | Modes |
| --- | --- | --- |
| pa24-cowling | Standalone WIP cowling, no engine build or catalogue card | static |
| pa24 | PA-24-250 installation with the O-540-A1D5 | static, motion |

Use static first. Review shape, fit, labels, materials and interfaces and record the visual freeze
on the PR against this SHA. Only then may a maintainer manually select motion on that revision.
This selection is the operator's attestation. The workflow does not infer sign-off from a green test.
Motion uses the existing operating and exploded clips with reverse reassembly. A push resets the review.

For opt-in refresh, add the `engineering-preview` label before the next PR update. When GitHub requests
CI and identifies one PR, the preview workflow checks the label and builds **pa24 static**.
Removing the label stops future automatic builds. A label change alone does not dispatch a build.
Forks and PRs targeting other branches are excluded. A maintainer can review a fork separately
before bringing its work into a same-repository branch.

Open the link from the successful workflow summary. Expand the status strip for the model,
expiry and run. Drag to orbit, scroll or pinch to zoom and use Parts to inspect or isolate a part.
Share links retain the attempt and scene. Save lasting evidence separately under [#12](https://github.com/Gideonamani/medis/issues/12).

## Trust and lifetime

- Main supplies the exporter, dependency locks, validation and viewer. Candidate code runs with
  no network or credentials, read-only inputs and a disposable work area. Only the installation
  restores engine geometry. There is no cache save step.
- One compressed GLB passes out of the container. The viewer host accepts the named artifact of
  a successful main workflow run and attempt, checks GitHub's archive digest, and reopens the model.
  The limits are 16 MiB compressed and 40 MiB decoded. External resources and extra files are rejected.
  The file checks cover structure, labels, referenced materials, triangle counts and expected clips.
  Engineering verification and visual review remain separate.
- The path includes PR, SHA, target, mode, run and attempt. A closed PR, changed head, rerun,
  failed run, missing artifact or expiry blocks fetches. Open pages recheck every minute.
  Retention is three days at most. Already downloaded copies cannot be recalled.
- Treat links and Actions artifacts in this public repository as public. Keep private references
  and restricted designs out of the build. Never put a GitHub token in a URL or viewer bundle.

## Dedicated host

### Render pilot

Use **one** web service for all PRs. The [Blueprint](../render.yaml) builds only the trusted
viewer from main and starts Gunicorn. Each new review uses the same service with its own URL.

1. Land the reviewed workflow and host on main. The dispatch workflow must be on the default
   branch. Never deploy a candidate branch with the host token.
2. [Create a fine-grained GitHub token](https://github.com/settings/personal-access-tokens/new)
   for Gideonamani/medis only. Give it read access to Actions and Pull requests. Set an expiry
   and rotate the credential in Render before then.
3. [Deploy the Render Blueprint](https://render.com/deploy?repo=https://github.com/Gideonamani/medis).
   Confirm a single **Free** web service, Frankfurt, main, automatic deploys off. Enter
   `REVIEW_TOKEN` in Render's secret prompt only. Never put it in a PR, a repository
   variable, a workflow log or a browser URL. Keep Render's per-PR environments disabled.
4. Open `/healthz` on the assigned HTTPS origin. A 200 response confirms the build is present
   and a token is configured. Only the first artifact request verifies GitHub permissions.
   Set [Actions → Variables](https://github.com/Gideonamani/medis/settings/variables/actions)
   → `MEDIS_REVIEW_ORIGIN` to the assigned HTTPS origin only, without a path.
5. Use a separate, open PR for the first `pa24-cowling` static review. Open the link in the
   [successful run summary](https://github.com/Gideonamani/medis/actions/workflows/engineering-preview.yml).
   Push a new revision and verify the old link becomes unavailable. Repeat on the new SHA.

The [free service](https://render.com/docs/free) can take about a minute to wake after
15 minutes idle. Record wake time separately. A host redeploy is necessary only for
trusted viewer or server updates. To stop serving, suspend the service and revoke the token.
Remove the repository variable to stop adding public links to new summaries.

### Local or alternative host

Use a clean, trusted checkout on a separate origin. Build with Node 22. Use Python 3.11 or newer
for the standard-library application. Set REVIEW_TOKEN through the host secret manager with
read-only Actions and pull request access scoped to Gideonamani/medis. For a local smoke test run

```sh
(cd preview-lab && npm ci && node scripts/build-review.mjs)
python3 engineering-preview/serve.py --port 8765
```

For shared use, serve `serve:application` with a production WSGI server from the engineering-preview
directory behind HTTPS with rate limiting and no proxy caching. Keep the built assets at
`build/review-site`. Set the repository variable MEDIS_REVIEW_ORIGIN to the dedicated HTTPS
origin without a path. Until configured, the summary shows the local path only. The WSGI service
does not need CAD, a writable checkout or permission to deploy to Pages.

## Verification

```sh
python3 -m unittest discover -s engineering-preview -v
(cd preview-lab && npm run lint && npm test && node scripts/build-review.mjs)
CHROME_PATH=/usr/bin/chromium node preview-lab/scripts/smoke-review.mjs "$REVIEW_URL"
```

Use REVIEW_EVIDENCE as a screenshot path prefix under build/. The smoke test uses 390 × 844
and 1366 × 820 viewports. Compare two rapid pushes and parallel PRs, then a failed build,
a closed PR and an expired or removed artifact. Verify the old link cannot silently show a
different model. Repeat for a cold and a warm run on the same design. Record Actions creation,
job start and end, cache hit, first interactive frame and runner-minutes. The browser logs
`requestToViewMs` from workflow creation, including queue time and any delay before opening the page.
Open promptly and record that delay. Browser-only or export-only times cannot establish the 2–5 minute target.
