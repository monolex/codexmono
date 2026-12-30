# CodexMono Unicode and cell contract

The font owns glyph coverage, glyph outlines and advance widths. The terminal's existing planner owns character-cell positions. This repair adds no renderer drawing path.

## Candidate 1.1.0-rc.3

The candidate carries forward the 1.0.9 policies below with these changes.

- Seven Noto Sans Math signs are mapped in every variant. All 1,312 common text symbols remain consistent across families. Oversized non-joining signs use a uniform scale and horizontal placement based on the maximum outline extent across weights. U+23BA–23BD, Powerline separators and progress bar fragments keep their joining edges.
- The Hangul frame uses 94% of the original em and a shift of 34.12 units. The horizontal position is centered on the source advance. Han uses 90% and a shift of 23. Kana uses 94% and a shift of 7.8. No syllable is individually resized. The cell advance stays fixed.
- The `avar` coordinates follow the regional Han curve. Local `gvar` contributions connect each adjacent pair of sampled outlines. The full set of anchors is in [CHANGELOG.md](CHANGELOG.md).
- Hermes assigns Noto Emoji 3.005 outlines to default emoji and selected presentation alternates. Existing text drawings, the lightning sign, single regional indicators and private mappings keep their own rules. Long sequences are composed in `ccmp`. Explicit selector substitutions handle fourteen Latin-1 cases on macOS. The mixed-font and terminal fallback policies are external to this file.
- The grid uses 600 by 1,350 units. The full block extends 25 units horizontally and 70 vertically on each side. U+2591 through U+2593 use x = 0…600 and y = −385…1,105. Two diagonal bands repeat at a horizontal pitch of 300, with widths of 60, 135 and 210 units. Each successive shade includes the one before it. Both ends taper within the 70-unit overhang. The outlines stay fixed across weights. Rule overlap is 15 and 60. The typographic ascent and descent remain 1,020 and −300.

## Baseline and shared policies

## Reproducible inputs

The input family is the immutable 1.0.5 distribution at commit `664c1ade01a7f96c45bdaa25ce0481d2051eaf2d`. The generated files are outputs, never their own next build inputs. Each input's digest is checked before generation.

Terminal widths are generated from `unicode-width` 0.2.2, the same version used by the Monolex engine. That crate uses Unicode 17.0.0. This is an explicit compatibility policy, not a claim that East Asian Width alone defines every terminal or that Unicode 17 is the latest Unicode release.

Text symbol additions come from Noto Sans Symbols 2 v2.008, source revision `25b00f0d3f40873a005287514ba2a48558655314`. Its selected coverage is Miscellaneous Technical, box/block/geometric/dingbat symbols, Braille and Symbols for Legacy Computing. The recipe imports named code points with normalized metrics; it does not merge the source font wholesale or import its proportional advance policy.

Halfwidth/fullwidth forms missing from a variant come from the already shipped EA baseline. KR also receives missing modern kana, kana extensions and the modern Hangul letters from that source; with the letters present a shaper composes them into the family's own syllables. These copies retain their variable outlines and pass through the same width contract; they are not replaced by a browser's unrelated CJK fallback.

## Widths and shaping

- One terminal column is 600 font units; two columns are 1200.
- Combining/default-ignorable widths follow the pinned terminal data and are verified as shaped sequences as well as isolated mapped glyphs.
- Existing code points are retained, except the letters of old Hangul (`OLD_HANGUL` in the recipe): no family has the rules that put them together, so they are left to a font of the system that does. Conflicting cmap aliases receive independent glyph metrics.
- Oversized alphabetic outlines fit horizontally; geometric symbols retain aspect ratio. Composite children retain their original shapes when a parent's referenced glyph is normalized elsewhere.
- gvar, HVAR and mark anchors are updated with the outline/metric change. An advance that is fixed only at the default weight is insufficient.
- CJK outlines and the public weight axis remain available. The audit checks weight endpoints and default weight, glyph references and TTF/WOFF2 equivalence.

The isolated-code-point audit disables HarfBuzz's synthetic dotted-circle insertion, because an inserted base is not the combining character's own advance. Contextual samples use normal shaping, including Hangul with tone marks, and must still occupy the expected cells.

## Text and emoji presentation

U+23FA by itself and with FE0E is a one-column text record symbol: a solid circle. Explicit FE0F selects a two-column advance with the same circle centered in those two columns. The outline is translated by 300 units, not enlarged or replaced with a negative-square button. The mappings live in cmap format 14.

`build/data/symbol-artwork.json` owns the common text-symbol repertoire. It selects mathematical, currency and other symbols in U+2000–23FF and U+25A0–2BFF, plus standard text-presentation bases in U+0080–2E7F. Emoji-default characters are excluded. Each codepoint selects its drawing from the pinned Core, Symbols 2, then EA source in that order, independently of the destination family's existing glyph. The resolved per-codepoint source and source glyph are recorded in the build report. Regional CJK characters, phonetic marks, private-use icons and emoji-default artwork retain their separate owners.

The policy currently resolves 1,312 shared symbols, including 79 standard presentation bases. Every family receives the same source drawing. A supported presentation form changes its advance and horizontal placement while preserving its normalized outline and size. Encoded boxes, hatching and negative symbols keep their semantic elements; no contour is deleted by a generic square-removal rule. Other emoji presentations retain the existing licensed Hermes source.

The browser probe established why this belongs in the font: without an explicit FE0F glyph, Chromium fell back to a 22-unit display advance at 20px, while WebKit retained the 12-unit text advance. The two-column expectation at that size is 24px. Selector handling therefore cannot be left to accidental browser fallback.

This is the pinned Monolex width contract, not universal emulator equivalence. The inspected Ghostty unicode mode agrees on U+23FA's 1/1/2 advances; its legacy mode retains scalar width. Eight FE0E pairs differ from the pinned font policy: U+3030, U+303D, U+3297, U+3299, U+1F202, U+1F21A, U+1F22F and U+1F237. No emulator policy is changed by the artwork repair.

## Terminal graphics

The nominal block cell is 600 by 1350 units, centered on the existing vertical center (360 units), matching the terminal's default line height. Internal fraction boundaries remain at their exact fractions. Small outline overscan at an outer cell boundary is measured with the real renderer before acceptance; it does not change advance width. The incorrect three-eighths boundary and the stray quadrant edge are corrected in font data.

Positive tracking or extra line leading deliberately separates text cells. A fixed font outline cannot promise seamless blocks for every arbitrary spacing setting. No settings are clamped and no such universal claim is made. Default joins, neighboring blank-cell spill and fractional zoom are separate acceptance measurements.

## Release evidence

The release must retain the complete per-font changes, input/output hashes, scalar-width audit, selector shaping, representative combining/CJK text, terminal graphics and browser measurements. Publication, system installation, bundled consumer assets and installed application behavior are distinct results. A source commit or valid checksum proves none of the later states by itself.
