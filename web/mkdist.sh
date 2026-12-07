#!/bin/sh
# mkdist.sh: a self-contained copy of site/ for ordinary static web hosting -> dist/exile/ and dist/exile-web.zip.
# The ES modules are renamed .mjs -> .js (many hosts serve .mjs with the wrong MIME type, and browsers refuse such
# modules); an .htaccess sets the .wasm type for Apache hosts.  Everything is relative, so the folder works at any path.
set -e
cd "$(dirname "$0")"
D=dist/exile; rm -rf dist; mkdir -p "$D"
cp site/index.html site/style.css site/audio-worklet.js site/elkweb.wasm "$D/"
sed 's/elkcore\.mjs/elkcore.js/g; s/elkweb\.mjs/elkweb.js/g' site/main.js > "$D/main.js"
cp site/elkcore.mjs "$D/elkcore.js"
cp site/elkweb.mjs "$D/elkweb.js"
sed -i '' 's/main\.mjs/main.js/g' "$D/index.html"
cp -R site/build site/logs "$D/"
cat > "$D/.htaccess" <<'H'
AddType application/wasm .wasm
AddType text/javascript .js .mjs
AddType application/octet-stream .exklog .bin .rom .ssd
H
(cd dist && zip -qr exile-web.zip exile)
grep -n "\.mjs" "$D"/*.js "$D"/index.html || true
du -sh "$D" dist/exile-web.zip
