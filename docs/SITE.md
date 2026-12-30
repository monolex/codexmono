# CodexMono.com

The [public site](https://codexmono.com/) lives in [site](../site). The initial specimen, the type tester and both downloads use EA Hermes 1.1.0-rc.2. The design lab uses separate variable subsets so the source weights can also be adjusted individually.

## Updating the site

Edit the specimen and notes in [index.html](../site/index.html), the controls in [type.js](../site/type.js) and the layout in [type.css](../site/type.css). The terminal blocks article has an [HTML template](../site/notes/terminal-blocks.html.in) and [CoreText data](../site/notes/measurements.json). Assembly embeds the data so the article also works as a downloaded HTML file.

Run the following from a clean checkout on a build host with a POSIX shell, zip and sed.

```sh
sh build/site.sh
```

This creates a static tree at `build/output/site`. It packages the existing public TTF with notices and copies the existing WOFF2 for the editable sample. It does not generate or publish a font. For visual review serve that directory as the web root. Pages resolves the extensionless article and credits URLs.

Deploy the assembled directory from the intended main commit as a separate operation.

```sh
wrangler pages deploy build/output/site --project-name codexmono --branch main --commit-hash "$(git rev-parse HEAD)"
```

The apex domain serves the site. The Cloudflare zone rule named CodexMono www to apex redirects the www alias and preserves the request path and query. Confirm the desktop ZIP contains the TTF listed in [CHECKSUMS.md](CHECKSUMS.md). The public site is independent of the private research project.

## Changing the specimen

The small WOFF2 files in [site/fonts](../site/fonts) are variable subsets. CodexMono powers the first specimen and the initial editor. The editor loads the complete font on focus. The five other files supply JetBrains Mono 2.304, Pretendard 1.3.9, Noto Sans SC, Noto Sans JP and Noto Emoji 3.005 for the lab. Keep the subset family names distinct and the source notices in the [credits](../site/credits.html). When adding examples, include all of their characters in the corresponding subset.

The opening specimen and the tester share 14 sets of three rows. Each row spans 17 cells in the font. The browser shapes whole grapheme clusters, including selectors, keycaps and joined emoji. The top labels derive from rendered advances. The bottom labels identify individual code points or give a sequence length. The full sequence is available on hover.

The lab uses 1,000 units per em, a 600-unit cell and a reference center 365 units above the baseline. Source adjustments scale both axes around the center. At the optical preset, Hangul uses 94% and +34.12 units, Han 90% and +23, kana 94% and +7.8. A full emoji advance of 2,600 source units maps to 1,200. The three small lines use the selected CSS pixel size even when the available width calls for a shorter example.

When a font release changes, update the versioned URLs in the page, stylesheet and packaging script together with the specimen subset, credits and social preview. The block article’s cover uses the same subset at a line height of 1.32 em and zero tracking. The full block occupies its own clipped cell so its intentional overhang stays clear of the adjacent shade. The article figures preserve their measured sources.
