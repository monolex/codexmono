# CodexMono Unicode and cell contract

The font owns glyph coverage, glyph outlines and advance widths. The terminal's existing planner owns character-cell positions. This repair adds no renderer drawing path.

## Reproducible inputs

The input family is the immutable 1.0.5 distribution at commit `664c1ade01a7f96c45bdaa25ce0481d2051eaf2d`. The generated files are outputs, never their own next build inputs. Each input's digest is checked before generation.

Terminal widths are generated from `unicode-width` 0.2.2, the same version used by the Monolex engine. That crate uses Unicode 17.0.0. This is an explicit compatibility policy, not a claim that East Asian Width alone defines every terminal or that Unicode 17 is the latest Unicode release.

Text symbol additions come from Noto Sans Symbols 2 v2.008, source revision `25b00f0d3f40873a005287514ba2a48558655314`. Its selected coverage is Miscellaneous Technical, box/block/geometric/dingbat symbols, Braille and Symbols for Legacy Computing. The recipe imports named code points with normalized metrics; it does not merge the source font wholesale or import its proportional advance policy.

Halfwidth/fullwidth forms missing from a variant come from the already shipped EA baseline. KR also receives missing modern kana and kana extensions from that source. These copies retain their variable outlines and pass through the same width contract; they are not replaced by a browser's unrelated CJK fallback.

## Widths and shaping

- One terminal column is 600 font units; two columns are 1200.
- Combining/default-ignorable widths follow the pinned terminal data and are verified as shaped sequences as well as isolated mapped glyphs.
- Existing code points are retained. Conflicting cmap aliases receive independent glyph metrics.
- Oversized alphabetic outlines fit horizontally; geometric symbols retain aspect ratio. Composite children retain their original shapes when a parent's referenced glyph is normalized elsewhere.
- gvar, HVAR and mark anchors are updated with the outline/metric change. An advance that is fixed only at the default weight is insufficient.
- CJK outlines and the public weight axis remain available. The audit checks weight endpoints and default weight, glyph references and TTF/WOFF2 equivalence.

The isolated-code-point audit disables HarfBuzz's synthetic dotted-circle insertion, because an inserted base is not the combining character's own advance. Contextual samples use normal shaping, including Hangul with tone marks, and must still occupy the expected cells.

## Text and emoji presentation

U+23FA by itself and with FE0E is a one-column text record symbol: a solid circle. The imported negative-square button is emoji artwork and must not serve as that text glyph. The family retains a separate two-column emoji variant for explicit FE0F presentation through cmap format 14, using the already licensed Hermes source. This covers presentation sequences for the family's mapped symbols; it does not add the entire Hermes repertoire to the core family.

The browser probe established why this belongs in the font: without an explicit FE0F glyph, Chromium fell back to a 22-unit display advance at 20px, while WebKit retained the 12-unit text advance. The two-column expectation at that size is 24px. Selector handling therefore cannot be left to accidental browser fallback.

## Terminal graphics

The nominal block cell is 600 by 1350 units, centered on the existing vertical center (360 units), matching the terminal's default line height. Internal fraction boundaries remain at their exact fractions. Small outline overscan at an outer cell boundary is measured with the real renderer before acceptance; it does not change advance width. The incorrect three-eighths boundary and the stray quadrant edge are corrected in font data.

Positive tracking or extra line leading deliberately separates text cells. A fixed font outline cannot promise seamless blocks for every arbitrary spacing setting. No settings are clamped and no such universal claim is made. Default joins, neighboring blank-cell spill and fractional zoom are separate acceptance measurements.

## Release evidence

The release must retain the complete per-font changes, input/output hashes, scalar-width audit, selector shaping, representative combining/CJK text, terminal graphics and browser measurements. Publication, system installation, bundled consumer assets and installed application behavior are distinct results. A source commit or valid checksum proves none of the later states by itself.
