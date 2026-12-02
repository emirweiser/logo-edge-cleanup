#!/bin/sh
# Builds the web admin panel and places it where the backend serves it (/api/panel).
# Run after frontend changes: sh scripts/build-web-panel.sh
set -e
cd "$(dirname "$0")/.."
OUT=/tmp/admin_web_build_$(date +%s)
PANEL_BASE=/api/panel npx expo export -p web --output-dir "$OUT"
# Deploy pipelines drop any folder named node_modules -> icon fonts went missing in production.
if [ -d "$OUT/assets/node_modules" ]; then
  mv "$OUT/assets/node_modules" "$OUT/assets/vendor"
  grep -rl "assets/node_modules/" "$OUT" --include=*.js --include=*.html --include=*.css --include=*.json | xargs -r sed -i 's#assets/node_modules/#assets/vendor/#g'
fi
if [ -d ../backend/admin_web ]; then mv ../backend/admin_web "/tmp/admin_web_old_$(date +%s)"; fi
# PWA: manifest + iOS home-screen tags (needed for notifications from the home-screen app)
python3 - "$OUT/index.html" <<'PY'
import sys
p = sys.argv[1]; s = open(p, encoding="utf-8").read()
tags = ('<link rel="manifest" href="/api/panel/manifest.webmanifest">'
        '<meta name="theme-color" content="#08142A">'
        '<meta name="apple-mobile-web-app-capable" content="yes">'
        '<meta name="mobile-web-app-capable" content="yes">'
        '<meta name="apple-mobile-web-app-title" content="Marina Sipariş">'
        '<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">'
        '<link rel="apple-touch-icon" href="/api/panel/icon-192.png">')
if 'rel="manifest"' not in s:
    s = s.replace("</head>", tags + "</head>", 1)
open(p, "w", encoding="utf-8").write(s)
PY
mv "$OUT" ../backend/admin_web
echo "Web panel built -> backend/admin_web"
