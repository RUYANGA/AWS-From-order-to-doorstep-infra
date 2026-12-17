#!/usr/bin/env bash
# Export docs/architecture.svg to docs/architecture.png at 2x with headless Chrome.
set -euo pipefail
DOCS="$(cd "$(dirname "$0")/.." && pwd)"
CHROME="${CHROME:-$(command -v google-chrome || command -v chromium || command -v chromium-browser)}"
read -r W H < <(sed -n 's/.*<svg[^>]*width="\([0-9]*\)" height="\([0-9]*\)".*/\1 \2/p' "$DOCS/architecture.svg" | head -1)
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
printf '<!doctype html><html><body style="margin:0;background:#fff"><img src="file://%s" width="%s" height="%s"></body></html>' \
  "$DOCS/architecture.svg" "$W" "$H" > "$TMP/page.html"
"$CHROME" --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=2 \
  --window-size="$W,$H" --screenshot="$DOCS/architecture.png" "file://$TMP/page.html" >/dev/null 2>&1
echo "wrote $DOCS/architecture.png"
