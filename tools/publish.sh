#!/usr/bin/env bash
# The last step of the pipeline: publishes the files that all tests have used. Called by .github/workflows/ci.yml when every other job is green.
#   tools/publish.sh FOLDER [--check]      --check: looks at the files and at GitHub, changes nothing
# - A version is published once. Its files are never replaced: who checked a checksum yesterday must find the same file today.
# - Nobody sees half a release: it is a draft until every file has arrived, with the right size.
set -euo pipefail
dir=$1; check=${2:-}
ver=$(python -c "import dvsynq; print(dvsynq.__version__)"); tag="v$ver"
cd "$dir"
for f in "DVSynq-Setup-$ver.exe" "DVSynq-Windows-$ver.zip" "DVSynq-Validation-Kit-$ver.zip" "DVSynq-BuildKit-$ver.zip" DVSynq-runtime-win64-py312.zip "DVSynq-$ver.cdx.json" DVSynq-E2E-report.zip SHA256SUMS.txt; do
  [ -s "$f" ] || { echo "::error::missing: $f"; exit 1; }
done
sed -i 's/\r$//' SHA256SUMS.txt
sha256sum --check --strict SHA256SUMS.txt
for f in *; do      # files that were added after the build (the test report)
  [ "$f" = SHA256SUMS.txt ] || grep -qF "  $f" SHA256SUMS.txt || sha256sum "$f" >> SHA256SUMS.txt
done
state=$(gh release view "$tag" --json isDraft --jq .isDraft 2>/dev/null || echo none)
if [ "$state" = false ]; then echo "$tag is published already. Nothing was replaced. A change of the program needs a new version number."; exit 0; fi
if [ "$check" = --check ]; then echo "ready: $tag with $(ls | wc -l) files"; exit 0; fi
if [ "$state" = none ]; then
  notes="$OLDPWD/docs/releases/$tag.md"; [ -f "$notes" ] || { echo "::error::no notes: docs/releases/$tag.md"; exit 1; }
  gh release create "$tag" --draft --title "DVSynq AI $ver" --notes-file "$notes" --target "$GITHUB_SHA"
fi
for f in *; do
  for n in 1 2 3 4 5; do
    if gh release upload "$tag" "$f" --clobber; then break; fi
    if [ "$n" = 5 ]; then echo "::error::upload failed: $f"; exit 1; fi
    sleep $((n * ${PAUSE:-15}))
  done
done
gh release view "$tag" --json assets --jq '.assets[] | "\(.size) \(.name)"' | LC_ALL=C sort > "${TMPDIR:-/tmp}/there"
for f in *; do echo "$(stat -c %s "$f") $f"; done | LC_ALL=C sort > "${TMPDIR:-/tmp}/here"
diff "${TMPDIR:-/tmp}/here" "${TMPDIR:-/tmp}/there" || { echo "::error::the draft is not complete. It was not published."; exit 1; }
newest=$(gh release view --json tagName --jq .tagName 2>/dev/null || echo "$tag")
latest=true; [ "$(printf '%s\n%s\n' "$tag" "$newest" | sort -V | tail -1)" = "$tag" ] || latest=false      # a slow run of an older version must not become "latest"
gh release edit "$tag" --draft=false --latest=$latest
echo "published: $tag"
