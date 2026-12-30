# CodexMono.com

The [public site](https://codexmono.com/) lives in [site](../site). The initial specimen, the type tester and both downloads use EA Hermes 1.1.0-rc.3. The design lab uses separate variable subsets so the source weights can also be adjusted individually.

## Updating the site

Edit the specimen and notes in [index.html](../site/index.html), the controls in [type.js](../site/type.js) and the layout in [type.css](../site/type.css). The terminal blocks article has an [HTML template](../site/notes/terminal-blocks.html.in) and [CoreText data](../site/notes/measurements.json). Assembly embeds the data so the article also works as a downloaded HTML file.

Run the following from a clean checkout on a build host with a POSIX shell, zip, sed and Python with the packages in [requirements.txt](../build/requirements.txt).

```sh
sh build/site.sh
```

This creates a static tree at `build/output/site`. It includes the [shared navigation](../site/mast.html.in) on every page, packages the existing public TTF with notices, copies the full WOFF2 for the editable sample and generates browser subsets. For visual review serve that directory as the web root. Pages resolves the extensionless article, character browser and credits URLs.

## Comparing fonts

[Compare fonts](https://codexmono.com/compare) uses the small WOFF2 files and [measurements](../site/compare/catalog.json) under `site/compare`. They are served from `/specimens/`. The page loads the three visible cuts on demand. Its preset URLs contain a sample name, two font keys, size, requested weight and scaling mode. The complete editor text stays on the tester page.

To regenerate the comparison on a build host, put the original files listed in the catalog in a source directory and run `python3 build/compare.py /path/to/sources`. The current EA Hermes input comes from the repository. The previous distribution uses the file name `previous.ttf`. Noto CJK collections use the face index listed beside each digest. Keep the source notices with the web subsets.

The [generator](../build/compare.py) reads coverage from each full regular font, shapes 20 samples with HarfBuzz and measures text with FreeType at 200 pixels per em. Source widths remain intact. Incomplete samples appear in the missing-character report. Joined sequences are counted separately because some builds expose the components individually.

Only the three English log samples allow system emoji fallback. Their live rows measure the bar’s offset relative to the first line in the same browser. The native table marks unavailable emoji presentations separately. The [nine input lines and recorded results](../site/data/emoji-logs.json) also drive the macOS and terminal tables. On macOS, CoreText provided the bar offset at the UTF-16 string index and the font for each run. In Ghostty 1.4.0 on Linux the cursor position query followed the prefix, before the vertical bar. All nine lines assign two cells to the bracketed field and 17 to the whole row.

The opening comparison measures the starting column of each separator or right border against the advance of zero. It also measures capital H and six Hangul syllables at each weight and computes the overlap of five glyph pairs at 13 pixels per em. The ten character probes describe those exact code points.

The [shade comparison](https://codexmono.com/compare#edges) starts with 15 columns of selectable text in each of four web fonts. The fades, diagonals, checkerboards, waveform, system monitor and reference tiles show all 16 ordered pairs of `░▒▓█` horizontally and vertically. The [three-font sample](https://codexmono.com/compare#shades) uses 16 columns for a ramp, its reverse and a wave.

The size and weight controls apply to the live text. The shared clipping control also switches the recorded figure below. The live rows use a 1.32 em line height and the six weights common to all four builds, from 200 to 700.

The live specimens start with browser defaults. On macOS, **Grayscale AA** requests grayscale antialiasing in all four live columns. Neither mode sets a different color or opacity for individual blocks. The downloaded fonts carry no browser settings.

At 28 CSS pixels and weight 400 on an M3 Pro at 2×, Chrome drew the middle two RC.2 tiles at about 96% and 98% of the way from the dark background to white with default smoothing. RC.3 reads about 52% and 77% in the same conditions, or 45% and 70% with grayscale antialiasing. These readings compare mean screenshot RGB values inside the tiles with the background and solid block. The CoreText figure measures alpha separately.

The enlarged figure uses [CoreText masks](../build/data/light-shade-3x2.json) of three columns by two lines. To capture them on a Mac build host, run `swift build/shade_pair.swift` with the TTF paths for CodexMono EA Hermes, JetBrains Mono, IBM Plex Mono and Source Code Pro in that order. Save the JSON output before regenerating the comparison catalog. Both passes draw six copies into a single 51 × 74 pixel surface at weight 400 and 28 pixels per em. Only the clipped pass limits each line to its own 37 rows. Coverage comes from the displayed pixels, with the join between zero-based rows 36 and 37.

## Character browser

[glyphs.py](../build/glyphs.py) groups all 51,282 EA Hermes code points and adds 2,760 multi-code-point emoji sequences. It uses Unicode 17 and the private-use entries in Nerd Fonts 3.5.1 for names. The two name files in `build/data` are derived from the fully qualified rows in Unicode emoji-test.txt and the char values in Nerd Fonts glyphnames.json. The notices are linked on the credits page.

The [browser](../site/glyphs.js) reads a range index and loads one variable WOFF2 and its labels for each group of 96 entries. Spaces are included for standalone shaping. A link such as [/glyphs#hangul/D55C](https://codexmono.com/glyphs#hangul/D55C) identifies a character independently of page size. Multi-code-point entries join hexadecimal values with hyphens.

The overview counts come from the same groups that supply the character pages. The code point total excludes multi-code-point emoji sequences. The glyph browser places U+2500–U+259F in a 600 × 1,320 unit viewport with a baseline at 1,020. The live variable font draws the text. The viewport keeps the overlap outside the visible cell, including in the enlarged view.

Deploy the assembled directory from the intended main commit as a separate operation.

```sh
wrangler pages deploy build/output/site --project-name codexmono --branch main --commit-hash "$(git rev-parse HEAD)"
```

The apex domain serves the site. The Cloudflare zone rule named CodexMono www to apex redirects the www alias and preserves the request path and query. Confirm the desktop ZIP contains the TTF listed in [CHECKSUMS.md](CHECKSUMS.md). The public site is independent of the private research project.

## Changing the specimen

The small WOFF2 files in [site/fonts](../site/fonts) are variable subsets. CodexMono powers the first specimen and the initial editor. The editor loads the complete font on focus. The five other files supply JetBrains Mono 2.304, Pretendard 1.3.9, Noto Sans SC, Noto Sans JP and Noto Emoji 3.005 for the lab. Keep the subset family names distinct and the source notices in the [credits](../site/credits.html). When adding examples, include all of their characters in the corresponding subset.

The terminal blocks article opens with a comparison of RC.2 and RC.3. Keep both matching specimen subsets in the repository. Assembly embeds the space and four block characters from each as small WOFF2 files, so the comparison works offline. The D+ figures and CSV document the earlier RC.2 experiments.

The opening specimen and the tester share 16 sets of three rows, including all 26 Latin capitals. Each row spans 17 cells in the font. The browser shapes whole grapheme clusters, including selectors, keycaps and joined emoji. The top labels derive from rendered advances. The bottom labels identify individual code points or give a sequence length. The full sequence is available on hover.

The lab uses 1,000 units per em, a 600-unit cell and a reference center 365 units above the baseline. Source adjustments scale both axes around the center. At the optical preset, Hangul uses 94% and +34.12 units, Han 90% and +23, kana 94% and +7.8. A full emoji advance of 2,600 source units maps to 1,200. The three small lines use the selected CSS pixel size even when the available width calls for a shorter example.

When a font release changes, update the versioned URLs in the page, stylesheet and packaging script together with the specimen subset, credits and social preview. The block article’s cover uses the same subset at a line height of 1.32 em and zero tracking. The full block occupies its own clipped cell so its intentional overhang stays clear of the adjacent shade. The article figures preserve their measured sources.
