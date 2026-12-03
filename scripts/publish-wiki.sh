#!/usr/bin/env bash
# Publish wiki/ to the repository's GitHub wiki: the manuals' copies (User-Manual, Getting-Started,
# Training-Manual, Home, _Sidebar; made by `python -m previewer.cli manual-wiki`) and the technical
# pages (Docs-*.md, Technical-Documentation.md and wiki/images/; made from the Backstage TechDocs in
# iswe-backstage/previewer by `python scripts/techdocs_to_wiki.py`). Run from a machine that can push
# to the repository.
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
rm -rf "$TMP/wiki"/Docs-*.md "$TMP/wiki/images"   # mirrored, so renamed or removed pages go
cp wiki/*.md "$TMP/wiki/"
if [ -d wiki/images ]; then
  mkdir -p "$TMP/wiki/images"
  cp -R wiki/images/. "$TMP/wiki/images/"
fi
cd "$TMP/wiki"
git add -A
if git diff --cached --quiet; then
  echo "The wiki is already up to date."
  exit 0
fi
git commit -q -m "Update from the in-app manuals and the Backstage docs ($REV)"
git push -q origin HEAD
echo "Published: https://github.com/$REPO/wiki"
