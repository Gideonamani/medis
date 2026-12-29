#!/usr/bin/env bash
# Takes the Preview Lab pictures whose model looks different or whose figure or recipe has changed: Home's and the share cards' (issues #490,
# #501). Used by bake-preview-models.yml, from the repository root, with TAG, SHA, RELEASE_BASE and GH_TOKEN set.
# A picture that fails keeps its last good version, and because it still records what it was made from, the next run
# tries it again. Never fails: on trouble the registry is put back and the report says so.
cd preview-lab
retake() {
  node scripts/capture-home-pictures.mjs --write --commit "$SHA" --release-base "$RELEASE_BASE" \
    --out ../build/home-pictures --summary ../build/registry/pictures.md || return 1
  if compgen -G "../build/home-pictures/*.webp" > /dev/null; then
    gh release upload "$TAG" ../build/home-pictures/*.webp --clobber || return 1
    # Download them as the deploy will, and check sizes and hashes.
    rm -f public/thumbnails/home-*.webp
    node scripts/fetch-assets.mjs --max-total-mb 100 || return 1
    npm run validate:registry || return 1
  fi
}
if ! retake; then
  git checkout -- registry/home-pictures.json
  echo "**Home pictures not retaken, the last ones stay.** The run's log has the reason." > ../build/registry/pictures.md
  echo "::warning::Home pictures were not retaken; the last ones stay"
fi
cat ../build/registry/pictures.md >> "$GITHUB_STEP_SUMMARY"
