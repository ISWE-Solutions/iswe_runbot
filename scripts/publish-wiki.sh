#!/usr/bin/env bash
# Publish the manuals' wiki copies (wiki/*.md, made by `python -m previewer.cli manual-wiki`) to
# the repository's GitHub wiki. Run from a machine that can push to the repository.
#   scripts/publish-wiki.sh [owner/repo]
set -euo pipefail
cd "$(dirname "$0")/.."
REPO="${1:-ISWE-Solutions/iswe_runbot}"
REV=$(git rev-parse --short HEAD)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
if ! git clone -q "https://github.com/$REPO.wiki.git" "$TMP/wiki" 2>/dev/null; then
  echo "The wiki has no pages yet. Open https://github.com/$REPO/wiki, press 'Create the first page',"
  echo "save it with any text, then run this again (it replaces that page)."
  exit 1
fi
cp wiki/*.md "$TMP/wiki/"
cd "$TMP/wiki"
git add -A
if git diff --cached --quiet; then
  echo "The wiki is already up to date."
  exit 0
fi
git commit -q -m "Update from the in-app manuals ($REV)"
git push -q origin HEAD
echo "Published: https://github.com/$REPO/wiki"
