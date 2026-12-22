#!/usr/bin/env bash
# Run from the repository root. Keep the module scanner away from local files.
set -euo pipefail
out="$PWD/.pages"
mkdir -p "$out"
git archive origin/gh-pages genearteOpenEEL_doc.py ee.js favicon_oeel logo_white.svg | tar -x -C "$out"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git archive HEAD | tar -x -C "$work"
cp "$out"/{genearteOpenEEL_doc.py,ee.js} "$work/"
(
  cd "$work"
  python3 genearteOpenEEL_doc.py
  node -e "global.ee = require('./ee.js'); require('./openEEL_doc')"
)
if [[ -n "${OEEL_EXAMPLES:-}" ]]; then
  cp "$OEEL_EXAMPLES" "$work/examples.json"
elif ! curl -fsSL --retry 3 --max-time 30 https://raw.githubusercontent.com/open-geocomputing/OpenEEL_Examples/master/doc/functionPerExample.json -o "$work/examples.json"; then
  echo "Examples unavailable, using last published index" >&2
  cp "$out/examples.json" "$work/examples.json"
fi
python3 .github/site/render.py "$work" "$out"

node --check .pages/site.js
git show origin/gh-pages:doc.json > "$work/published.json"
python3 .github/site/check.py "$out" "$work"
