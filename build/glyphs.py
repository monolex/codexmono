import io
import json
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

import uharfbuzz as hb
from fontTools import unicodedata as scripts
from fontTools.ttLib import TTFont, woff2


DATA = Path(__file__).parent / "data"
PAGE = 96


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n")


def group(cp):
    if 0xAC00 <= cp <= 0xD7A3:
        return "hangul"
    if 0x4E00 <= cp <= 0x9FFF:
        return "han"
    if 0x2800 <= cp <= 0x28FF:
        return "braille"
    if 0x2500 <= cp <= 0x259F or 0x1FB00 <= cp <= 0x1FBFF:
        return "terminal"
    if 0xE000 <= cp <= 0xF8FF or cp >= 0xF0000:
        return "private"
    script = scripts.script(cp)
    if script in ("Hira", "Kana") or 0x3040 <= cp <= 0x30FF or 0xFF66 <= cp <= 0xFF9F:
        return "kana"
    if script == "Hang":
        return "jamo"
    if script == "Latn" or 0x30 <= cp <= 0x39:
        return "latin"
    if script == "Grek":
        return "greek"
    if script == "Cyrl":
        return "cyrillic"
    category = unicodedata.category(chr(cp))
    if category[0] in "MCZ":
        return "marks"
    if script in ("Hani", "Bopo") or 0x2E80 <= cp <= 0x33FF or 0xFE10 <= cp <= 0xFFEF:
        return "east-asian"
    if category == "Sm" or 0x2190 <= cp <= 0x22FF or 0x27F0 <= cp <= 0x2AFF:
        return "math"
    return "symbols"


def repertoire(font):
    names = {}
    for row in (DATA / "UnicodeData-17.txt").read_text().splitlines():
        code, name, *fields = row.split(";")
        if name == "<control>":
            name = fields[8] or "Control"
        if not name.startswith("<"):
            names[chr(int(code, 16))] = name
    icons = json.loads((DATA / "nerd-names-3.5.1.json").read_text())
    emoji = json.loads((DATA / "emoji-names-17.json").read_text())
    names.update(icons)
    names.update(emoji)
    sets = defaultdict(list)
    metrics = font["hmtx"].metrics
    chars = font.getBestCmap()
    for cp in sorted(chars):
        char = chr(cp)
        if char in icons:
            key = "icons"
        elif char in emoji:
            key = "emoji"
        else:
            key = group(cp)
        label = names.get(char) or unicodedata.name(char, f"Private use U+{cp:04X}")
        sets[key].append((char, label, metrics[chars[cp]][0]))
    for char, label in emoji.items():
        if len(char) > 1:
            sets["sequences"].append((char, label, 1200))
    return sets


def intervals(items):
    result = []
    for char, _, _ in items:
        code = ord(char)
        if result and code == result[-1][1] + 1:
            result[-1][1] = code
        else:
            result.append([code, code])
    return result


def export(font_path, output):
    face = hb.Face(font_path.read_bytes())
    groups = repertoire(TTFont(font_path, lazy=True))
    index = {}
    output.mkdir(parents=True, exist_ok=True)
    for key, items in groups.items():
        index[key] = [s for s, _, _ in items] if key == "sequences" else intervals(items)
        for start in range(0, len(items), PAGE):
            part = items[start:start + PAGE]
            selection = hb.SubsetInput()
            selection.unicode_set.add(0x20)
            if key == "marks":
                selection.unicode_set.add(0x25CC)
            selection.unicode_set.update(ord(ch) for text, _, _ in part for ch in text)
            subset = hb.subset(face, selection)
            base = output / f"{key}-{start // PAGE + 1}"
            woff2.compress(io.BytesIO(subset.blob.data), base.with_suffix(".woff2"))
            write(base.with_suffix(".json"), part)
        print(key, len(items), flush=True)
    write(output / "index.json", {"pageSize": PAGE, "sets": index})
    return {key: len(items) for key, items in groups.items()}


def render_counts(page, counts):
    html = page.read_text()
    total = sum(counts.values()) - counts["sequences"]
    for key, value in {**counts, "points": total, "groups": len(counts)}.items():
        html = html.replace("{{" + key + "}}", f"{value:,}")
    page.write_text(html)


if __name__ == "__main__":
    counts = export(Path(sys.argv[1]), Path(sys.argv[2]))
    for page in sys.argv[3:]:
        render_counts(Path(page), counts)
