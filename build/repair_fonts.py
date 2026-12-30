import argparse
import bisect
import copy
import hashlib
import json
from pathlib import Path

from fontTools.misc.roundTools import otRound
from fontTools.misc.transform import Transform
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates, USE_MY_METRICS
from fontTools.ttLib.tables.ttProgram import Program
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.builder import buildVarIdxMap

from symbol_artwork import shared_symbols


IDENTITY = Transform()
NO_VARIATION = 0xFFFFFFFF
RANGES = ((0x2300, 0x23FF), (0x2500, 0x27BF), (0x2800, 0x28FF), (0x1FB00, 0x1FBFF))
KR_RANGES = ((0x1100, 0x1112), (0x1161, 0x1175), (0x11A8, 0x11C2), (0x3040, 0x30FF), (0x31F0, 0x31FF))
OLD_HANGUL = ((0x1113, 0x1160), (0x1176, 0x11A7), (0x11C3, 0x11FF), (0xA960, 0xA97F), (0xD7B0, 0xD7FF))
WEIGHTS = (100, 200, 300, 400, 500, 600, 700, 800)
REGULAR = 0.3900146484375
REGULAR_ALREADY = (0x2026, 0x212E, 0x2328, 0x234D, 0x25CA, 0x26A1, 0xE0A2)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_woff2(output):
    web_path = output.parent.parent / "woff2" / (output.stem + ".woff2")
    web_path.parent.mkdir(parents=True, exist_ok=True)
    if web_path.exists():
        raise ValueError(f"WOFF2 output already exists: {web_path}")
    web = TTFont(output, recalcTimestamp=False)
    web.flavor = "woff2"
    web.save(web_path)
    web.close()
    return {"woff2_sha256": sha(web_path), "woff2_bytes": web_path.stat().st_size}


def properties(path):
    result = {}
    for line in path.read_text().splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        span, name = (part.strip() for part in line.split(";", 1))
        limits = span.split("..")
        result.setdefault(name, set()).update(range(int(limits[0], 16), int(limits[-1], 16) + 1))
    return result


def unicode_categories(path):
    result = {}
    first = None
    for line in path.read_text().splitlines():
        fields = line.split(";")
        cp = int(fields[0], 16)
        if fields[1].endswith(", First>"):
            first = cp
        elif fields[1].endswith(", Last>"):
            result.update((value, fields[2]) for value in range(first, cp + 1))
            first = None
        else:
            result[cp] = fields[2]
    return result


class Family:
    def __init__(self, font):
        self.font = font
        self.order = list(font.getGlyphOrder())
        self.variations = font["gvar"].variations
        self.cmap = dict(font.getBestCmap())
        self.imported = set()
        self.hvar_sources = {}
        self.explicit_widths = {}
        self.aliases = []
        if "HVAR" in font:
            table = font["HVAR"].table
            self.hvar_map = dict(table.AdvWidthMap.mapping) if table.AdvWidthMap else {name: index for index, name in enumerate(self.order)}
        else:
            self.hvar_map = None

    def copy_glyph(self, source, name, prefix):
        target = prefix + name
        if target in self.font["glyf"]:
            return target
        glyph = copy.deepcopy(source["glyf"][name])
        if glyph.isComposite():
            for component in glyph.components:
                component.glyphName = self.copy_glyph(source, component.glyphName, prefix)
        self.font["glyf"][target] = glyph
        self.font["hmtx"].metrics[target] = source["hmtx"].metrics[name]
        self.font["gvar"].variations[target] = copy.deepcopy(source["gvar"].variations.get(name, [])) if "gvar" in source else []
        if target not in self.order:
            self.order.append(target)
        if prefix in ("symbol.", "text."):
            self.imported.add(target)
        self.hvar_sources[target] = NO_VARIATION
        return target

    def clone_glyph(self, name, suffix):
        target = name + suffix
        if target in self.font["glyf"]:
            return target
        self.font["glyf"][target] = copy.deepcopy(self.font["glyf"][name])
        self.font["hmtx"].metrics[target] = self.font["hmtx"].metrics[name]
        self.font["gvar"].variations[target] = copy.deepcopy(self.font["gvar"].variations.get(name, []))
        if target not in self.order:
            self.order.append(target)
        self.hvar_sources[target] = name
        return target

    def write_cmap(self):
        self.font.setGlyphOrder(self.order)
        if self.hvar_map is not None:
            for name, source in self.hvar_sources.items():
                self.hvar_map[name] = self.hvar_map.get(source, NO_VARIATION) if isinstance(source, str) else source
            self.font["HVAR"].table.AdvWidthMap = buildVarIdxMap([self.hvar_map.get(name, NO_VARIATION) for name in self.order], self.order)
        for table in self.font["cmap"].tables:
            if table.isUnicode() and table.format in (4, 12):
                table.ensureDecompiled()
                table.cmap ={cp: name for cp, name in self.cmap.items() if table.format == 12 or cp <= 0xFFFF}


def drawing(font, name):
    points, ends, _ = font["glyf"][name].getCoordinates(font["glyf"])
    return list(points), list(ends)


def bounds(glyphs, name):
    pen = BoundsPen(glyphs)
    glyphs[name].draw(pen)
    return pen.bounds


def fit_transform(font, glyph_sets, name, width, category, imported):
    if width == 0:
        return IDENTITY
    box = bounds(glyph_sets[400], name)
    if box is None:
        return IDENTITY
    old_width = font["hmtx"].metrics[name][0]
    if old_width == width and not imported:
        return IDENTITY
    x0, y0, x1, y1 = box
    for weight in WEIGHTS:
        varied = bounds(glyph_sets[weight], name)
        if varied:
            x0, y0 = min(x0, varied[0]), min(y0, varied[1])
            x1, y1 = max(x1, varied[2]), max(y1, varied[3])
    scale = min(1.0, (width - 40) / (x1 - x0)) if x1 > x0 else 1.0
    sy = 1.0 if category.startswith(("L", "N")) else scale
    center_y = (y0 + y1) / 2
    dy = (360 if imported and category.startswith("S") else center_y) - center_y * sy
    return Transform(scale, 0, 0, sy, (width - (x0 + x1) * scale) / 2, dy)


def transform_anchor(anchor, transform):
    if anchor is None or transform == IDENTITY:
        return
    if getattr(anchor, "XDeviceTable", None) or getattr(anchor, "YDeviceTable", None):
        raise ValueError("A transformed mark anchor has device/variation adjustments requiring an explicit conversion")
    anchor.XCoordinate, anchor.YCoordinate = map(otRound, transform.transformPoint((anchor.XCoordinate, anchor.YCoordinate)))


def transform_marks(font, transforms):
    if "GPOS" not in font:
        return
    for lookup in font["GPOS"].table.LookupList.Lookup:
        for subtable in lookup.SubTable:
            if lookup.LookupType not in (4, 6):
                raise ValueError(f"Unreviewed GPOS lookup type {lookup.LookupType}")
            mark_coverage = subtable.MarkCoverage if lookup.LookupType == 4 else subtable.Mark1Coverage
            mark_array = subtable.MarkArray if lookup.LookupType == 4 else subtable.Mark1Array
            for name, record in zip(mark_coverage.glyphs, mark_array.MarkRecord):
                transform_anchor(record.MarkAnchor, transforms.get(name, IDENTITY))
            if lookup.LookupType == 4:
                for name, record in zip(subtable.BaseCoverage.glyphs, subtable.BaseArray.BaseRecord):
                    for anchor in record.BaseAnchor:
                        transform_anchor(anchor, transforms.get(name, IDENTITY))
            else:
                for name, record in zip(subtable.Mark2Coverage.glyphs, subtable.Mark2Array.Mark2Record):
                    for anchor in record.Mark2Anchor:
                        transform_anchor(anchor, transforms.get(name, IDENTITY))


def apply_transforms(family, transforms, widths):
    font = family.font
    glyf = font["glyf"]
    referenced = {component.glyphName for name in family.order for component in getattr(glyf[name], "components", [])}
    protected = {name: family.clone_glyph(name, ".original") for name, transform in transforms.items() if transform != IDENTITY and name in referenced}
    for name in list(family.order):
        glyph = glyf[name]
        transform = transforms.get(name, IDENTITY)
        if glyph.isComposite():
            for component in glyph.components:
                component.glyphName = protected.get(component.glyphName, component.glyphName)
                if transform != IDENTITY:
                    if not hasattr(component, "x"):
                        raise ValueError(f"Point-attached composite needs explicit conversion: {name}")
                    _, values = component.getComponentInfo()
                    combined = transform.transform(Transform(*values))
                    component.x, component.y = otRound(combined.dx), otRound(combined.dy)
                    component.transform = [[combined.xx, combined.xy], [combined.yx, combined.yy]]
                if name in widths:
                    component.flags &= ~USE_MY_METRICS
        elif transform != IDENTITY and glyph.numberOfContours > 0:
            glyph.coordinates.transform(((transform.xx, transform.xy), (transform.yx, transform.yy)))
            glyph.coordinates.translate((transform.dx, transform.dy))
        if transform != IDENTITY:
            glyph.program = Program()
            glyph.program.fromBytecode([])
        advance, lsb = font["hmtx"].metrics[name]
        font["hmtx"].metrics[name] = (widths.get(name, advance), otRound(lsb * transform.xx + transform.dx))
        for variation in font["gvar"].variations.get(name, []):
            variation.coordinates = [None if point is None else (otRound(point[0] * transform.xx), otRound(point[1] * transform.yy)) for point in variation.coordinates]
            if name in widths and len(variation.coordinates) >= 4:
                left = variation.coordinates[-4] or (0, 0)
                right = variation.coordinates[-3] or (0, 0)
                variation.coordinates[-3] = (left[0], right[1])
    transform_marks(font, transforms)
    font.setGlyphOrder(family.order)
    if "HVAR" in font:
        table = font["HVAR"].table
        if table.LsbMap is not None or table.RsbMap is not None:
            raise ValueError("Unreviewed HVAR sidebearing map")
        old = dict(table.AdvWidthMap.mapping) if table.AdvWidthMap else {name: index for index, name in enumerate(family.order)}
        for name, source in family.hvar_sources.items():
            old[name] = old.get(source, NO_VARIATION) if isinstance(source, str) else source
        table.AdvWidthMap = buildVarIdxMap([NO_VARIATION if name in widths else old.get(name, NO_VARIATION) for name in family.order], family.order)
    for name in family.order:
        glyf[name].recalcBounds(glyf)


def repair_graphics(family, overlap_x, overlap_y):
    font = family.font
    for cp, name in family.cmap.items():
        if not (0x2580 <= cp <= 0x259F or 0x1FB00 <= cp <= 0x1FB8B):
            continue
        if font["gvar"].variations.get(name):
            raise ValueError(f"Terminal geometry has unreviewed variable outlines: {cp:04X}")
        coordinates, ends, flags = font["glyf"][name].getCoordinates(font["glyf"])
        glyph = Glyph()
        glyph.numberOfContours = len(ends)
        glyph.endPtsOfContours = list(ends)
        glyph.flags = copy.deepcopy(flags)
        glyph.coordinates = copy.deepcopy(coordinates)
        glyph.program = Program()
        glyph.program.fromBytecode([])
        for index, (x, y) in enumerate(glyph.coordinates):
            if cp == 0x258D and x == 200:
                x = 225
            if cp == 0x259C and x == -10:
                x = 0
            if cp not in (0x2591, 0x2592, 0x2593):
                if x <= 0:
                    x = -overlap_x
                elif x >= 600:
                    x = 600 + overlap_x
                if y <= -314.5:
                    y = -315 - overlap_y
                elif y >= 1034.5:
                    y = 1035 + overlap_y
            glyph.coordinates[index] = (otRound(x), otRound(y))
        font["glyf"][name] = glyph
        glyph.recalcBounds(font["glyf"])
        font["hmtx"].metrics[name] = (600, getattr(glyph, "xMin", 0))


def thin_glyphs(font):
    if "gvar" not in font:
        return []
    cmap, variations = font.getBestCmap(), font["gvar"].variations
    regular = {cmap[cp] for cp in REGULAR_ALREADY if cp in cmap}
    return [name for name in font.getGlyphOrder() if name not in regular and [v.axes for v in variations.get(name, [])] == [{"wght": (0.0, 1.0, 1.0)}]]


def move_regular(font):
    glyf, variations, metrics = font["glyf"], font["gvar"].variations, font["hmtx"].metrics
    names = thin_glyphs(font)
    for name in names:
        variation = variations[name][0]
        thin, control = glyf._getCoordinatesAndControls(name, metrics, None)
        variation.calcInferredDeltas(thin, control.endPts)
        black = [(x + dx, y + dy) for (x, y), (dx, dy) in zip(thin, variation.coordinates)]
        regular = GlyphCoordinates([(otRound(x + REGULAR * dx), otRound(y + REGULAR * dy)) for (x, y), (dx, dy) in zip(thin, variation.coordinates)])
        glyf._setCoordinates(name, regular, metrics, None)
        variations[name] = []
        for region, goal in (((-1.0, -1.0, 0.0), thin), ((0.0, 1.0, 1.0), black)):
            step = TupleVariation({"wght": region}, [(otRound(gx - x), otRound(gy - y)) for (gx, gy), (x, y) in zip(goal, regular)])
            step.optimize(regular, control.endPts)
            if step.hasImpact():
                variations[name].append(step)
    return len(names)


def early_peak(variation):
    start, peak, end = variation.axes.get("wght", (0.0, 0.0, 0.0))
    return peak if start == 0.0 and 0.0 < peak < 1.0 and peak == end else None


def reach_heaviest(font):
    early = [variation for variations in font["gvar"].variations.values() for variation in variations if early_peak(variation)]
    for variation in early:
        variation.axes = {"wght": (0.0, 1.0, 1.0)}
    return len(early)


def repair(input_path, core, regional, symbols, emoji_font, width_of, categories, emoji, variations, args, output):
    font = TTFont(input_path, recalcTimestamp=False)
    axes = [(axis.axisTag, axis.minValue, axis.defaultValue, axis.maxValue) for axis in font["fvar"].axes]
    for donor in (core, regional, emoji_font):
        donor_axes = [(axis.axisTag, axis.minValue, axis.defaultValue, axis.maxValue) for axis in donor["fvar"].axes]
        if donor_axes != axes or donor["avar"].segments != font["avar"].segments:
            raise ValueError("Variable source coordinates differ; an explicit axis conversion is required")
    family = Family(font)
    original_cmap = dict(family.cmap)
    for cp in original_cmap:
        if any(lo <= cp <= hi for lo, hi in OLD_HANGUL):
            del family.cmap[cp]
    for cp, name in core.getBestCmap().items():
        if cp not in family.cmap or drawing(font, family.cmap[cp]) != drawing(core, name):
            family.cmap[cp] = family.copy_glyph(core, name, "core.")
    for cp, name in regional.getBestCmap().items():
        selected = 0xFF00 <= cp <= 0xFFEF or ("-KR" in input_path.name and any(lo <= cp <= hi for lo, hi in KR_RANGES))
        if selected and cp not in family.cmap:
            family.cmap[cp] = family.copy_glyph(regional, name, "regional.")
    symbol_cmap = symbols.getBestCmap()
    text_emoji = emoji["Emoji"] - emoji["Emoji_Presentation"]
    hermes = "Hermes" in input_path.name
    emoji_originals = {}
    for cp, name in symbol_cmap.items():
        selected = any(lo <= cp <= hi for lo, hi in RANGES)
        imported_emoji = hermes and cp in text_emoji and cp in original_cmap and cp not in core.getBestCmap()
        if imported_emoji:
            emoji_originals[cp] = original_cmap[cp]
        if (selected and cp not in (family.cmap if hermes and cp in emoji["Emoji"] else core.getBestCmap())) or imported_emoji:
            family.cmap[cp] = family.copy_glyph(symbols, name, "symbol.")
    artwork_sources = {"core": core, "symbols": symbols, "regional": regional}
    artwork = shared_symbols(args.artwork_policy, artwork_sources, categories, emoji, variations)
    for cp, (source, name) in artwork.items():
        prefix = "symbol." if source == "symbols" else f"shared_{source}."
        family.cmap[cp] = family.copy_glyph(artwork_sources[source], name, prefix)
    uvs = {0xFE0E: [], 0xFE0F: []}
    centered_alternates = {}
    for cp in sorted(variations):
        if cp not in family.cmap:
            continue
        default = family.cmap[cp]
        if cp in artwork:
            for selector in (0xFE0E, 0xFE0F):
                cells = args.presentation_widths[(cp, selector)]
                if cells == width_of(cp):
                    uvs[selector].append((cp, None))
                    continue
                alternate = family.clone_glyph(default, f".presentation{selector:04X}")
                family.explicit_widths[alternate] = cells * 600
                centered_alternates[alternate] = cp
                uvs[selector].append((cp, alternate))
            continue
        if width_of(cp) == 1:
            uvs[0xFE0E].append((cp, None))
            alternate = emoji_originals.get(cp)
            if alternate is None and cp in emoji_font.getBestCmap():
                alternate = family.copy_glyph(emoji_font, emoji_font.getBestCmap()[cp], "emoji.")
            alternate = alternate or family.clone_glyph(default, ".emoji")
            family.explicit_widths[alternate] = args.presentation_widths[(cp, 0xFE0F)] * 600
            uvs[0xFE0F].append((cp, alternate))
        elif width_of(cp) == 2:
            alternate = family.copy_glyph(symbols, symbol_cmap[cp], "text.") if cp in symbol_cmap else family.clone_glyph(default, ".text")
            family.explicit_widths[alternate] = args.presentation_widths[(cp, 0xFE0E)] * 600
            uvs[0xFE0E].append((cp, alternate))
            uvs[0xFE0F].append((cp, None))
    widths = dict(family.explicit_widths)
    glyph_categories = {}
    for cp, name in sorted(family.cmap.items()):
        cells = width_of(cp)
        if cells < 0:
            continue
        target = cells * 600
        if name in widths and widths[name] != target:
            alternate = family.clone_glyph(name, f".cell{cells}")
            family.cmap[cp] = alternate
            family.aliases.append({"cp": cp, "from": name, "to": alternate})
            name = alternate
        widths[name] = target
        glyph_categories.setdefault(name, categories.get(cp, "Cn"))
    family.write_cmap()
    glyph_sets = {weight: font.getGlyphSet(location={"wght": weight}) for weight in WEIGHTS}
    transforms = {name: fit_transform(font, glyph_sets, name, width, glyph_categories.get(name, "So"), name in family.imported) for name, width in widths.items()}
    for cp, name in family.cmap.items():
        if 0x2580 <= cp <= 0x259F:
            transforms[name] = Transform(1, 0, 0, 1350 / 1320, 0, 360 * (1 - 1350 / 1320))
        elif 0x2800 <= cp <= 0x28FF:
            transforms[name] = Transform(1, 0, 0, 1, -50, 106)
        elif 0x1FB00 <= cp <= 0x1FBAF and name.startswith("symbol."):
            transforms[name] = Transform(0.6, 0, 0, 1.35, 0, -315 + 161 * 1.35)
    for alternate, cp in centered_alternates.items():
        default = family.cmap[cp]
        transform = transforms[default]
        offset = (widths[alternate] - widths[default]) / 2
        transforms[alternate] = Transform(transform.xx, transform.xy, transform.yx, transform.yy, transform.dx + offset, transform.dy)
    changes = [{"glyph": name, "advance_before": font["hmtx"].metrics[name][0], "advance_after": width, "transform": list(transforms[name])} for name, width in widths.items() if width != font["hmtx"].metrics[name][0] or transforms[name] != IDENTITY]
    apply_transforms(family, transforms, widths)
    repair_graphics(family, args.overlap_x, args.overlap_y)
    if any(uvs.values()):
        table = CmapSubtable.newSubtable(14)
        table.platformID, table.platEncID, table.language = 0, 5, 0xFF
        table.cmap = {}
        table.uvsDict = {selector: values for selector, values in uvs.items() if values}
        font["cmap"].tables.append(table)
    moved = move_regular(font)
    reached = reach_heaviest(font)
    font["head"].fontRevision = float(args.version)
    font["head"].modified = 3877718400
    for record in font["name"].names:
        if record.nameID == 5:
            record.string = f"Version {args.version}; CodexMono Unicode cell repair".encode(record.getEncoding())
        elif record.nameID == 3:
            record.string = f"{args.version};MONO;{font['name'].getDebugName(6)}".encode(record.getEncoding())
    font["OS/2"].recalcUnicodeRanges(font)
    if len(set(family.order)) != len(family.order) or set(family.order) != set(font["glyf"].glyphs):
        raise ValueError("Glyph order and glyph data disagree")
    output.parent.mkdir(parents=True, exist_ok=True)
    font.save(output)
    report = {"input": str(input_path.relative_to(args.baseline)), "input_sha256": sha(input_path), "output_sha256": sha(output), "ttf_bytes": output.stat().st_size, "before_count": len(original_cmap), "after_count": len(family.cmap), "added": sorted(set(family.cmap) - set(original_cmap)), "changes": changes, "aliases": family.aliases, "selectors": {str(key): len(value) for key, value in uvs.items()}, "shared_artwork": [{"cp": cp, "source": source, "source_glyph": name, "glyph": family.cmap[cp]} for cp, (source, name) in artwork.items()], "centered_alternates": len(centered_alternates), "regular_moved": moved, "heaviest_reached": reached, "block_geometry": {"width": 600, "height": 1350, "overlap_x": args.overlap_x, "overlap_y": args.overlap_y}}
    font.close()
    if args.woff2:
        report.update(write_woff2(output))
    return report


def main():
    parser = argparse.ArgumentParser()
    build_root = Path(__file__).resolve().parent
    parser.add_argument("--sources", type=Path, default=build_root / "sources.json")
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--symbols", type=Path)
    parser.add_argument("--widths", type=Path)
    parser.add_argument("--unicode-data", type=Path)
    parser.add_argument("--emoji-data", type=Path)
    parser.add_argument("--emoji-variations", type=Path)
    parser.add_argument("--emoji-widths", type=Path)
    parser.add_argument("--artwork-policy", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--version", default="1.010")
    parser.add_argument("--overlap-x", type=int, default=25)
    parser.add_argument("--overlap-y", type=int, default=70)
    parser.add_argument("--only")
    parser.add_argument("--woff2", action="store_true")
    args = parser.parse_args()
    sources = json.loads(args.sources.read_text())
    if sources.get("schema") != "codexmono.font-inputs.v1":
        raise ValueError("Unrecognized input manifest")
    for key, entry in sources["inputs"].items():
        path = getattr(args, key) or args.sources.parent / entry["file"]
        if sha(path) != entry["sha256"]:
            raise ValueError(f"Input digest mismatch: {key}")
        setattr(args, key, path)
    for relative, expected in sources["baseline"].items():
        if sha(args.baseline / relative) != expected:
            raise ValueError(f"Baseline digest mismatch: {relative}")
    actual_inputs = {str(path.relative_to(args.baseline)) for path in args.baseline.rglob("*.ttf")}
    if actual_inputs != set(sources["baseline"]):
        raise ValueError("Baseline font inventory differs from the input manifest")
    if args.only:
        selected = set(args.only.split(","))
        if not selected or not selected.issubset({Path(path).name for path in actual_inputs}):
            raise ValueError("Requested font selection is not in the baseline manifest")
    if args.output.resolve().is_relative_to(args.baseline.resolve()) or args.baseline.resolve().is_relative_to(args.output.resolve()):
        raise ValueError("Build output must be separate from the immutable baseline")
    if args.output.exists() and any(args.output.iterdir()):
        raise ValueError("Build output already contains data; inspect the original result")
    data = json.loads(args.widths.read_text())
    ranges = data["ranges"]
    starts = [row[0] for row in ranges]
    def width_of(cp):
        return ranges[bisect.bisect_right(starts, cp) - 1][2]
    emoji = properties(args.emoji_data)
    categories = unicode_categories(args.unicode_data)
    variations = {int(line.split()[0], 16) for line in args.emoji_variations.read_text().splitlines() if line and not line.startswith("#")}
    args.presentation_widths = {(cp, selector): cells for cp, selector, cells in json.loads(args.emoji_widths.read_text())}
    core = TTFont(args.baseline / "ttf/CodexMono.ttf")
    regional = TTFont(args.baseline / "ttf/CodexMono-EA.ttf")
    emoji_font = TTFont(args.baseline / "hermes/ttf/CodexMono-Hermes.ttf")
    symbols = TTFont(args.symbols)
    reports = []
    for path in sorted(args.baseline.rglob("*.ttf")):
        if args.only and path.name not in args.only.split(","):
            continue
        relative = path.relative_to(args.baseline)
        report = repair(path, core, regional, symbols, emoji_font, width_of, categories, emoji, variations, args, args.output / relative)
        reports.append(report)
        print(json.dumps({"font": str(relative), "added": len(report["added"]), "changed": len(report["changes"]), "sha256": report["output_sha256"]}), flush=True)
    if not reports:
        raise ValueError("No baseline fonts matched the requested build")
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "repair-report.json").write_text(json.dumps(reports, indent=2))


if __name__ == "__main__":
    main()
