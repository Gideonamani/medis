# Visual checkpoint records

For [issue #12](https://github.com/Gideonamani/medis/issues/12), keep one UTF-8 JSON object per comparison in this directory. Store media in Drive. Use `YYYY-MM-DD-prN.json` or append a lowercase, hyphen-separated alphanumeric slug before the extension. The date and PR number must match the record. Camera definitions belong in `cameras/` and are outside this format.

## lycoming.checkpoint/v1

All fields below are required. Object keys must be unique.

| Field | Value |
| --- | --- |
| schema | `lycoming.checkpoint/v1` |
| date, pr | Calendar date in YYYY-MM-DD form and a positive integer PR number |
| title, agent | Nonblank PR title and agent name |
| base, head | Distinct full lowercase Git commit hashes for the before and after builds |
| models, components | Arrays of nonblank registry IDs at the recorded revision. Include at least one model. Use an empty components list for an assembly-only change. |
| checks | Object with nonblank text for `solid_validity`, `static_overlaps`, `dropped_solids`, `path_sweep` and `completeness`. Quote the measured result and its run or report locator. For missing checks state why they were skipped. |
| open_items | Array of nonblank unresolved findings or follow-up links. Use an empty array if none remain. |
| media | Array of file objects. Include at least one each of `sheet`, `diff`, `pdf` and `web_glb`. Optional roles are `full_glb` and `step`. |

Each media object has five required fields. Set `role` to a role above, `drive_id` to a unique file ID using ASCII letters, digits, underscores or hyphens, and `url` to `https://drive.google.com/file/d/<drive_id>/view`. Record the uploaded file's positive integer size in `bytes` and its 64-character lowercase hexadecimal digest in `sha256`.

## Verification

Run `python scripts/check_checkpoints.py` from the repository root or use `python scripts/ci_checks.py --fast`. Every top-level JSON file is checked. Invalid records produce a nonzero exit status. An empty archive is valid during rollout.

The validator works offline. Reviewers still need to verify commit and registry references, inspect the evidence and compare downloaded bytes with the recorded hashes. A valid record can document failed engineering checks.

## Measure archived media

Use the actual Drive file IDs and the exact copies uploaded. Replace the example IDs below.
The command prints the complete JSON array for the record's `media` field.

```sh
python scripts/checkpoint_media.py \
  --file sheet SHEET_ID sheet.png --file diff DIFF_ID diff.png \
  --file pdf PDF_ID summary.pdf --file web_glb MODEL_ID model.glb
```

Repeat `--file` for additional sheets or optional exports. To audit a download, run the
same command with the downloaded paths and add `--verify checkpoints/2026-12-08-pr67.json`
using the actual record path. The command compares the full set by Drive ID, regardless
of order, and exits nonzero for missing, extra or changed files. It runs offline.
Verify the Drive IDs separately and run the record validator for non-media fields.

## Create a checkpoint after archiving

Prepare a UTF-8 JSON object outside this directory with all fields above except
`media`. Record actual check outcomes, including checks that were skipped.
Add `--create review.json checkpoints/2026-12-08-pr67.json` to the measurement
command above, replacing both example paths. The output name must match the
date and PR in the metadata. The tool inserts measured media, validates the
complete record and creates the file only if the destination is unused.
Use an existing output directory on a filesystem supporting hard links.
The command does not upload files or verify remote content.
