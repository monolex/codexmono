# CodexMono Changelog

All notable changes to the CodexMono font family will be documented in this file.

Format based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

---

## [Unreleased]

## [1.1.0-rc.3] - 2026-12-31

The 28 × 64 grid in RC.2 left so little space between marks that Mac font smoothing made medium and dark shade look almost solid. RC.3 uses two continuous diagonal bands per cell. The 300-unit repeat gives each tone room to grow without closing the gaps. The bands narrow only outside the nominal block. [See the outlines and measurements](https://codexmono.com/notes/terminal-blocks#diagonals).

Across twelve TTFs, just U+2591, U+2592 and U+2593 changed shape. All 408,309 glyphs kept their advances at each of eight weights. On an M3 Pro, CoreText reproduced the expected advances and glyph choices for 854,696 shaping samples across the family, with no fallback in those samples.

At 14 pt and 2×, the largest increase in medium shade near an unclipped join fell from 13.02 to 3.55 percentage points. The design still allows overhang. The result depends on line spacing, smoothing and whether the terminal draws its own blocks.

## [1.1.0-rc.2] - 2026-12-30

Light, medium and dark shade now share the vertical bounds of the full block in all 12 variants. The old light shade stopped 131 units above the bottom of the solid block. The [D+ design](https://codexmono.com/notes/terminal-blocks) uses a 28 × 64 grid with 7, 14 and 21 positions in every row. The five outer rows at either end use widths of 55%, 55%, 20%, 100% and 100%, counting inward.

The shades keep a 600-unit advance throughout the weight axis. Line clipping and adaptation to integer cell widths remain renderer decisions. Applications with built-in block graphics can ignore these outlines.

## [1.1.0-rc.1] - 2026-12-30

The candidate keeps the twelve family names, the 100–800 axis and 600/1,200-unit advances. The EA Hermes TTF grows from 22.04 to 39.00 MiB.

| Body | JetBrains Mono | Pretendard 94% | Han 90% | Kana 94% | Noto Emoji |
|---:|---:|---:|---:|---:|---:|
| 100 | 100 | 220 | 245 | 300 | 300 |
| 200 | 150 | 285 | 290 | 320 | 315 |
| 300 | 230 | 380 | 335 | 365 | 335 |
| 400 | 350 | 460 | 400 | 420 | 370 |
| 500 | 500 | 545 | 450 | 485 | 420 |
| 600 | 630 | 625 | 510 | 555 | 550 |
| 700 | 720 | 705 | 590 | 640 | 640 |
| 800 | 800 | 810 | 680 | 735 | 700 |

- Hangul uses one uniform scale and baseline shift across 11,172 syllables. Han follows regional sources and kana uses Japanese forms. The four existing families keep their original scope.
- Core composites now use the calibrated components in every variant. Braille, blocks, rules, hyphens and Powerline joins follow the grid. Seven additional math and terminal signs cover ↳ ⇣ ↵ ⎯ ∗ ⩽ ⩾.
- Percent and ampersand use one proportional fit per sign across the axis. The other 93 printable ASCII entries retain the source outlines at the selected weights.
- The eight Nerd and Hermes variants retain all 10,410 Nerd Fonts 3.4.0 assignments and add 214 previously unused private entries from 3.5.1. U+EC03 is the intentional blank. Powerline and progress bar joins keep their overlap.
- Hermes composes the 3,944 fully qualified Unicode Emoji 17 inputs into single two-cell glyphs. Some modifiers share the same monochrome drawing. Terminal selection of color emoji and built-in graphics remains application-specific.
- A raw FE0F substitution also covers digits, #, *, © and ® where CoreText presents the selector separately. Bare ASCII still occupies one cell.

HarfBuzz covered 3,069,016 scalar advances across the eight weights. CoreText read all twelve TTFs directly on macOS. All 24 distribution files are listed in [CHECKSUMS.md](CHECKSUMS.md).

## [1.0.9] - 2026-12-25

### Fixed
- The EA and Traditional families no longer claim the 290 letters of old Hangul (U+1113–1160, U+1176–11A7, U+11C3–11FF, U+A960–A97C, U+D7B0–D7FB). They had the letters but no rules to put them together, so a syllable such as ᄒᆞᆫ showed its first letter alone. A font of the system draws them now: Noto Sans CJK and Malgun Gothic put them together; macOS has no font that does and shows them side by side.
- The shorter of the two character maps in each of these six files, read by older software, was still the one of 1.0.5 and pointed 544 symbols at other drawings. Both maps say the same now.

### Verification
- The six files pass the width, shaping, reference-outline and TTF/WOFF2 checks. Every letter that stays has the outline and the advance of 1.0.7 at weights 100, 400 and 800. The other six font files are those of 1.0.8.

## [1.0.8] - 2026-12-24

### Fixed
- The three KR families carry the 67 modern Hangul letters (U+1100–1112, U+1161–1175, U+11A8–11C2) from the EA baseline. Text shaped by CoreText, which is Safari and every macOS web view, drew a syllable written in its letters, such as a file name made on a Mac, in another font and off its cells; it now draws the same syllable as the composed form.

### Verification
- The KR families pass the width, shaping, reference-outline and TTF/WOFF2 checks. The other nine font files are those of 1.0.7.

## [1.0.7] - 2026-11-18

### Fixed
- Resolve 1,312 common text symbols from declared, pinned sources in all 12 variants instead of retaining whichever drawing was already present in a destination family.
- Derive 79 shared-symbol presentation alternates from the same normalized drawing. The record, pause, stop, track, eject and arrow controls no longer acquire decorative negative-square buttons through FE0F. One- and two-cell advances remain distinct without stretching the drawing.
- Restore solid U+25FC in EA Hermes, consistent medium squares and the teardrop-spoked U+273D design. Semantic ballot boxes, negative symbols and hatching are preserved.
- Add missing common symbols to the core repertoire, including text signs and extended arrows, through the same declared source selection.

### Verification
- The font audit now checks selected presentation outlines, source-drawing identity and cross-family consistency at all supported weights. Width checks and TTF/WOFF2 parity remain separate requirements.
- Version 1.0.6's default record circle and width checks did not establish complete artwork correctness: its FE0F backplate and destination-family symbol mismatches remained. This release corrects that acceptance gap.
- The pinned width policy is unchanged. Known mode-qualified Ghostty differences are documented in `UNICODE-CONTRACT.md`.

## [1.0.6] - 2026-11-17

### Fixed
- Reconciled mapped advances with the Unicode 17 terminal-width policy: one cell is 600 units and two cells are 1200, including variable-weight metrics. Earlier imports retained 1200/1800-unit advances for narrow characters and proportional advances in EA/Traditional.
- Restored core character coverage missing from regional variants and added the full Braille and encoded sextant ranges plus selected technical and legacy-computing symbols.
- Added a solid-circle, one-cell U+23FA text glyph and explicit FE0E/FE0F presentation mappings. Emoji artwork no longer supplies the default text marker; supported emoji presentation variants use two cells in every family.
- Corrected the U+258D three-eighths boundary and U+259C quadrant edge. Block geometry uses the default 1.35-em cell with measured outer-edge overlap; internal fraction boundaries are preserved.
- Preserved normal Latin/CJK reference outlines while updating composite references, mark anchors and variation metrics with the width repair.

### Added
- A digest-checked font build recipe, pinned source data, a production-width-map generator and a release audit under `build/` in the source repository.
- `docs/UNICODE-CONTRACT.md` and `docs/FONT-BUILD.md` define source provenance, supported presentation forms, checks and spacing limits.
- Attribution for the selected Noto Sans Symbols 2 v2.008 glyphs and Unicode/width data.

### Verification
- All 12 TTFs pass mapped-character width checks at all eight weights 100 through 800, standard presentation-sequence checks, contextual accents/Hangul samples, and preservation of the reference Latin/CJK outlines.
- All 12 WOFF2 outputs match their TTF character/metric/variation data.
- Chromium and WebKit font probes agree on one-cell text and two-cell emoji record markers. The default-row block raster matrix covers font sizes 8/12/13/16/20, device ratios 1/2 and scale 0.6/0.7/0.85/1.
- Font proof does not certify an emulator's variation-selector cell handling. Extra line leading or tracking is not promised seamless by a fixed font outline.

## [1.0.5] - 2026-05-20

### Added
- New CLI commands that surface data already bundled in the package:
  - `info [target]` — family metadata (characters, size, description, paths) from index.js, with `--json`.
  - `path <target>` — print absolute font paths for scripting (`--woff2` for web assets).
  - `css [target]` — print `@font-face` declarations for web use.
  - `verify [target]` — check installed/bundled SHA256 against `docs/CHECKSUMS.md`, with `--json`.
  - `config <editor>` — generate font config for vscode/kitty/alacritty/wezterm/ghostty/vim/neovim/iterm2/jetbrains/terminal.
  - `doctor` — diagnose install state, package integrity, and stray/foreign CodexMono fonts.
  - `which <char|U+XXXX>` and `chars <text>` — Unicode coverage queries via a self-contained TrueType cmap reader (formats 4 + 12, no native/Python deps; cross-validated against fontTools).
- `--json` machine-readable output (info, verify, which, chars) and `--woff2` path selector for automation/AI consumption.
- `initiate/` discovery layer (`initiate.md` + `initiate.json`) for OpenCLIs/agent discovery. The banner is monogrid Q.E.D verified. No `SKILL.md`: CodexMono is a passive font asset with no recurring autonomous trigger, so the `monogrid` validator carries the agent-facing skill and references codexmono via `pairs_with`.

### Changed
- `uninstall` with no target now defaults to `all` (was `core`), so a bare `codexmono uninstall` removes every CodexMono family instead of silently leaving Nerd/Hermes installed.

### Fixed
- Aligned lagging version strings to the published package version (index.js, CSS comment, CHECKSUMS header were stuck at 1.0.2/1.0.3).

## [1.0.4] - 2026-03-10

### Changed
- Republished as 1.0.4 (package version bump over 1.0.3; CLI behavior and font set unchanged).

## [1.0.3] - 2026-03-10

### Added
- Added explicit CLI install targets: `core`, `nerd`, `hermes`, and `all`.

### Changed
- Changed the root `codexmono` command to show a command hub instead of immediately installing fonts.
- Clarified npm postinstall output and README examples so users see the command structure before installation.
- Normalized package metadata for npm publish by using a valid `bin` path and canonical repository URL.

## [1.0.2] - 2026-03-09

### Added
- Added official `CodexMono Hermes` distribution artifacts under `fonts/hermes/{ttf,woff2}`.
- Published four Hermes family variants: base, `KR`, `EA`, and `Traditional`.
- Bundled upstream notice files for `Noto Emoji` and `Nerd Fonts`.

### Changed
- Promoted the first Hermes emoji build baseline using `Noto Emoji` 300 static masters while keeping `Hermes` as the broader public family identity.
- Fixed the package entrypoint and CSS asset paths to match the actual `fonts/` directory layout.
- Expanded package metadata to expose `Nerd` and `Hermes` families as first-class bundled artifacts.
- Clarified docs so `Nerd` reads as a compatibility layer and `Hermes` reads as the larger integrated messenger family built above it.

## [1.0.1] - 2026-03-09

### Changed
- Promoted the `U+273D 623-in-600 live` treatment into `CodexMono-EA.ttf` and `CodexMono-Traditional.ttf`.
- Added official `CodexMono Nerd` distribution artifacts under `fonts/nerd/{ttf,woff2}`.
- Published `monolex-codexmono-1.0.1.tgz` with both base and nerd families bundled.

## [1.0.0] - 2025-10-23

### 🎉 Initial Public Release: Philosophy-Driven AI LLM Protocol Font

**CodexMono™** - This is not a font. This is a brick.

### Philosophy

#### Core Concepts Integrated
- **Brick Metaphor**: 600 units = One unit of trust
- **SMPC Philosophy**: Simplicity is Managed Part Chaos (foundational to Monolex)
- **Trust Contract**: Dual protocol for AI and Human interaction
- **AI LLM Protocol**: Bridge between machine precision and human readability

#### The Fundamental Equation
```
Alignment = Trust = Structure = Shared Reality
```

### Features

#### Four Font Variants

**CodexMono-EA.ttf** - East Asia Complete ⭐ Recommended
- **36,434 glyphs** with 100% Variable Font support
- **Korean**: 11,172 Hangul syllables
- **Japanese**: ~200 Kana characters
- **Simplified Chinese**: 20,976 characters (简体字)
- **Special characters**: ①②③, ㈜, Ａａ, old Hangul Jamo
- **File size**: 18 MB (TTF), 7.39 MB (WOFF2)

**CodexMono-Traditional.ttf** - Traditional Chinese
- **33,720 characters** with 100% Variable Font support
- **Traditional Chinese**: 15,383 characters (繁體字)
- **Korean + Japanese**: Complete coverage
- **File size**: 17 MB (TTF), 6.97 MB (WOFF2)

**CodexMono-KR.ttf** - Korean/Japanese Focused
- **15,132 characters** with 100% Variable Font support
- **Korean Hangul** + **Japanese Kana**
- **No Chinese characters** (smaller file size)
- **File size**: 5.8 MB (TTF), 1.80 MB (WOFF2)

**CodexMono.ttf** - Latin Core
- **4,007 characters** with 100% Variable Font support
- **Latin, Greek, Cyrillic**, Math symbols, Programming symbols
- **File size**: 648 KB (TTF), 227 KB (WOFF2)

#### Variable Font Technology
- **Weight axis**: 100 to 800 (Thin to ExtraBold)
- **Single file**: All weights in one font file
- **Named instances**: 8 predefined weights
- **Smooth interpolation**: Infinite weight values between 100-800

#### Perfect Monospace Alignment
- **Latin/ASCII**: 600 units (half-width)
- **East Asia characters**: 1200 units (full-width) = Two bricks
- **Exact 1:2 ratio**: Perfect terminal grid alignment
- **Center-aligned**: All glyphs precisely centered with equal bearings

#### Source Fonts Integration

**JetBrains Mono** - Programming excellence
- Used for: Latin, ASCII, programming symbols
- Advance width: 600 units (preserved exactly)
- License: SIL OFL 1.1

**Pretendard** - Elegant Korean/Japanese
- Used for: Korean Hangul (11,172 chars), Japanese Kana (189 chars)
- Modification: Converted from variable-width to 1200 units monospace
- Quality: Premium typography preserved
- License: SIL OFL 1.1

**Noto Sans Mono** - Extended coverage
- Used for: Extended Latin, Greek, Cyrillic, Math, Box drawing
- Modification: Bearing adjustments for terminal compatibility
- Strategy: Terminal-first design philosophy
- License: SIL OFL 1.1

**Noto Sans SC / TC** - Chinese characters
- Used for: Simplified Chinese (SC) and Traditional Chinese (TC)
- Modification: Centered to 1200 monospace with precise scaling
- Result: Visual consistency across all East Asia characters
- License: SIL OFL 1.1

#### Terminal-First Design Philosophy

**Box Drawing Characters**: Negative bearings for seamless connections
```
─ │ ┌ ┐ └ ┘ ├ ┤ ┬ ┴ ┼
LSB/RSB: 0 to -20px (overflow strategy)
Purpose: Perfect line connections in terminal UI
```

**Arrow Characters**: Aggressive compression for maximum visibility
```
← → ↑ ↓ ↔
Bearing reduction: -220px to -286px
Purpose: Clear visibility in code editors
```

### Documentation

**README.md** - Philosophy-enhanced user guide
- "This is not a font. This is a brick" introduction
- SMPC philosophy explanation
- Trust Contract (AI + Human)
- Monolex Terminal integration diagram
- Complete installation and configuration

**ATTRIBUTION.md** - Complete source credits
- All source fonts credited with authors
- Detailed modification descriptions
- SIL OFL 1.1 compliance verification
- Character source breakdown
- Legal usage guidelines

**postinstall.js** - Philosophy on npm install
- Displays core concepts when package is installed
- SMPC equation breakdown
- Trust Contract quotes
- Monolex connection with flow diagram

### License

**SIL Open Font License 1.1**

- ✅ Free for personal and commercial use
- ✅ Can be modified and redistributed
- ✅ Can be bundled with software
- ✅ Can be used in web fonts
- ❌ Cannot be sold as standalone product
- ❌ Modified versions cannot use "CodexMono" name

### Use Cases

**Monolex AI Terminal** ⭐ Foundational project
- CodexMono began as the foundational project that shaped Monolex
- Built specifically for CodexMono's philosophy
- Trust Contract honored: every alignment preserved, every brick respected
- Perfect environment for SMPC principles

**AI Terminals** - Primary use case
- Multilingual AI responses (Korean, Japanese, Chinese, English)
- Mathematical formulas (∑, ∫, ∂, ∇)
- Database queries (⋈ join operators)
- Terminal UI with perfect box drawing
- Code blocks in all languages

**Programming**
- Support for all major programming languages
- East Asia comments in code
- Math symbols for scientific computing
- Terminal graphics and CLI apps

**Technical Documentation**
- Mixed language content
- Mathematical notation
- Code examples
- Terminal output

### Quality Metrics

**Character Coverage**
- Total Unicode: 36,434 characters (EA version)
- Korean: 11,172 complete syllables
- Japanese: ~200 Kana characters
- Chinese: 20,976 Simplified + 15,383 Traditional
- Latin/Extended: 4,007 characters

**Performance**
- Web loading: 7.39 MB for complete East Asia (woff2)
- Variable Font: Single file, all weights
- Rendering: Perfect monospace on all platforms
- Compatibility: All modern browsers and terminals

### Credits

**Original Font Authors**
- Philipp Nurullin & Konstantin Bulenkov (JetBrains Mono)
- Kil Hyung-jin 길형진 (Pretendard)
- Google Fonts Team (Noto fonts)

**CodexMono Development**
- NIIA (Neural Intelligence Integration Architecture)
- Project: Monolex.ai AI Terminal
- Copyright: © 2025 Monolex.AI (Umzikim Inc.)
- Contact: legal@monolex.ai

### Links

- **Website**: https://monolex.ai/with/codexmono
- **Repository**: https://github.com/monolex/codexmono
- **npm Package**: https://www.npmjs.com/package/@monolex/codexmono
- **Email**: legal@monolex.ai

---

## Version Philosophy

**Why v1.0.0?**

This is the first public release of CodexMono with complete philosophy integration. The font represents more than typography—it's a protocol for trust between humans and AI.

**What makes this 1.0.0:**
- Complete character coverage for multilingual development
- Philosophy fully integrated across all documentation
- Proven Variable Font technology
- Terminal-optimized design
- Monolex Terminal integration
- npm distribution with CLI tool
- Comprehensive documentation

**Core Message:**
```
CodexMono = SMPC × Brick × Protocol
          = Philosophy → Code → Trust → Future
```

---

*CodexMono™ - Where Philosophy Meets Typography*

**Developed by NIIA for Monolex.AI** | Licensed under SIL OFL 1.1

© 2025 Monolex.AI (Umzikim Inc.) | All source fonts © their respective authors

---

Released: 2025-10-23
Version: 1.0.0
