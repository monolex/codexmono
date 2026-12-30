set -eu
cd "$(dirname "$0")/.."
out=build/output/site
mkdir -p "$out/fonts" "$out/downloads" "$out/notes" "$out/notices" "$out/data"
cp site/*.html site/*.css site/*.js site/*.svg site/*.png site/*.xml site/*.txt site/_headers site/_redirects "$out/"
cp site/fonts/*.woff2 "$out/fonts/"
cp site/data/* "$out/data/"
cp site/notices/* licenses/*.txt "$out/notices/"
cp fonts/hermes/woff2/CodexMono-EA-Hermes.woff2 "$out/fonts/CodexMono-EA-Hermes-1.0.9.woff2"
zip -q -X -j "$out/downloads/CodexMono-EA-Hermes-1.0.9.zip" fonts/hermes/ttf/CodexMono-EA-Hermes.ttf licenses/*.txt docs/ATTRIBUTION.md docs/UNICODE-CONTRACT.md docs/CHECKSUMS.md
sed '/id="masks"/r site/notes/measurements.json' site/notes/terminal-blocks.html.in > "$out/notes/terminal-blocks.html"
