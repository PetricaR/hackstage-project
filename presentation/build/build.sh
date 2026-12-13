#!/usr/bin/env bash
# Rebuilds the pitch deck and the appendix from their DeckSpec JSON, with the app's own exporter.
# Run from the repository root:  bash presentation/build/build.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
WEB="$ROOT/src/web"
OUT="$ROOT/presentation"
TMP="$(mktemp -d)"
CHROME="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"

# Bundle the renderer with the app's dependencies (pptxgenjs, jszip) from src/web/node_modules.
"$WEB/node_modules/.bin/esbuild" "$ROOT/presentation/build/render.ts" --bundle --platform=node --format=esm \
  --target=node20 --outfile="$TMP/render.mjs" --log-level=warning \
  --banner:js="import { createRequire } from 'module'; const require = createRequire(import.meta.url);" \
  --resolve-extensions=.ts,.js,.mjs --main-fields=module,main --alias:jszip="$WEB/node_modules/jszip" --alias:pptxgenjs="$WEB/node_modules/pptxgenjs"

pdf() {  # <deck.json> <out-stem>
  node "$TMP/render.mjs" "$1" "$2"
  "$CHROME" --headless=new --disable-gpu --no-pdf-header-footer --virtual-time-budget=5000 \
    --print-to-pdf="$2.pdf" "file://$2.html" 2>/dev/null
  rm -f "$2.html"
  echo "wrote $2.pdf"
}

pdf "$OUT/pitch-deck.json" "$OUT/WBT-Influence-Room-pitch"
pdf "$WEB/src/deck-export/__fixtures__/avon.deck.json" "$OUT/appendix/campaign-report-avon-colorup"
rm -rf "$TMP"
