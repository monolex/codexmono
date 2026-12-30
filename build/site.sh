set -eu
cd "$(dirname "$0")/.."
out=build/output/site
mkdir -p "$out/fonts" "$out/downloads" "$out/notes" "$out/notices" "$out/data" "$out/specimens"
cp site/*.css site/*.js site/*.svg site/*.png site/*.xml site/*.txt site/_headers "$out/"
for page in site/*.html
do
    sed '/^<body/r site/mast.html.in' "$page" > "$out/${page##*/}"
done
cp site/fonts/*.woff2 "$out/fonts/"
cp site/data/* "$out/data/"
cp site/compare/* "$out/specimens/"
cp site/notices/* licenses/*.txt "$out/notices/"
cp fonts/hermes/woff2/CodexMono-EA-Hermes.woff2 "$out/fonts/CodexMono-EA-Hermes-1.1.0-rc.3.woff2"
zip -q -X -j "$out/downloads/CodexMono-EA-Hermes-1.1.0-rc.3.zip" fonts/hermes/ttf/CodexMono-EA-Hermes.ttf licenses/*.txt docs/ATTRIBUTION.md docs/UNICODE-CONTRACT.md docs/CHECKSUMS.md
for rc in 2 3
do
    pyftsubset "site/fonts/CodexMono-1.1.0-rc.$rc.woff2" --text=' ░▒▓█' --flavor=woff2 --drop-tables+=HVAR --output-file="build/output/shades-$rc.woff2"
done
sed -e '/^<body/r site/mast.html.in' -e '/id="masks"/r site/notes/measurements.json' \
    -e "s|@RC2@|$(base64 < build/output/shades-2.woff2 | tr -d '\n')|" \
    -e "s|@RC3@|$(base64 < build/output/shades-3.woff2 | tr -d '\n')|" \
    site/notes/terminal-blocks.html.in > "$out/notes/terminal-blocks.html"
python3 build/glyphs.py fonts/hermes/ttf/CodexMono-EA-Hermes.ttf "$out/characters/rc3" "$out/index.html"
