#!/usr/bin/env bash
# Publish an existing version tag as a GitHub release with two ZIPs, core and full. Safe to run again:
# a release that exists keeps its notes and its ZIPs, only a missing ZIP is added, and a draft left by a
# run that stopped is published. It never makes a tag and never moves one.
set -euo pipefail
cd "$(dirname "$0")/../.."
tag=${1:-}
[[ "$tag" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || {
    echo 'Usage: bash workshop/tools/publish_release.sh vMAJOR.MINOR.PATCH' >&2
    exit 2
}
git show-ref --verify --quiet "refs/tags/$tag" || { echo "There is no tag $tag" >&2; exit 2; }
PYTHON=${PYTHON:-python3}
"$PYTHON" workshop/tools/release.py check "$tag"

dist=$(mktemp -d)
trap 'rm -rf -- "$dist"' EXIT
"$PYTHON" workshop/tools/release.py zips --out "$dist/zips"
"$PYTHON" workshop/tools/release.py notes "$tag" > "$dist/notes.md"

if ! gh release view "$tag" >/dev/null 2>&1; then
    gh release create "$tag" "$dist"/zips/*.zip --verify-tag --title "$tag" --notes-file "$dist/notes.md"
    exit
fi

# An upload that was cut off is listed too, but never reaches the state "uploaded".
uploaded=$(gh release view "$tag" --json assets --jq '.assets[] | select(.state == "uploaded") | .name')
for zip in "$dist"/zips/*.zip; do
    if grep -qxF -- "$(basename "$zip")" <<<"$uploaded"; then
        echo "Kept $(basename "$zip")"
    else
        # --clobber only replaces a broken upload here: complete ones were kept above.
        gh release upload "$tag" "$zip" --clobber
    fi
done
if [[ $(gh release view "$tag" --json isDraft --jq .isDraft) == true ]]; then
    gh release edit "$tag" --draft=false
fi
