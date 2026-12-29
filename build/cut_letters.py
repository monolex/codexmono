import argparse
import bisect
import copy
import json
from multiprocessing import Pool
from pathlib import Path

from fontTools import subset
from fontTools.misc.roundTools import otRound
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from fontTools.ttLib.tables.ttProgram import Program
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.builder import buildVarIdxMap
from fontTools.varLib.models import normalizeValue, piecewiseLinearMap

from repair_fonts import NO_VARIATION, sha, write_woff2


REGIONS = (((-1.0, -1.0, 0.0), 0), ((0.0, 1.0, 1.0), 2))
OPENED = {}


class Source:
    def __init__(self, path):
        self.font = TTFont(path, lazy=True)
        self.glyf = self.font["glyf"]
        self.metrics = self.font["hmtx"].metrics
        self.cmap = self.font.getBestCmap()
        axis = next(axis for axis in self.font["fvar"].axes if axis.axisTag == "wght")
        self.limits = (axis.minValue, axis.defaultValue, axis.maxValue)
        self.bends = self.font["avar"].segments["wght"] if "avar" in self.font else None
        self.scale = 1000 / self.font["head"].unitsPerEm

    def place(self, weight):
        at = normalizeValue(weight, self.limits)
        return piecewiseLinearMap(at, self.bends) if self.bends else at

    def steps(self, name):
        return [variation for variation in self.font["gvar"].variations.get(name, []) if set(variation.axes) == {"wght"}]

    def simple(self, name):
        points, control = self.glyf._getCoordinatesAndControls(name, self.metrics, None)
        count = len(points) - 4
        steps = []
        for variation in self.steps(name):
            step = TupleVariation(variation.axes, list(variation.coordinates))
            step.calcInferredDeltas(points, control.endPts)
            steps.append((variation.axes["wght"], step.coordinates[:count]))
        return list(points)[:count], steps, list(control.endPts), list(control.flags)

    def composite(self, name):
        points, steps, ends, flags = [], {}, [], []
        moves = {v.axes["wght"]: [move or (0, 0) for move in v.coordinates] for v in self.steps(name)}
        for index, component in enumerate(self.glyf[name].components):
            part, part_steps, part_ends, part_flags = self.outline(component.glyphName)
            (xx, xy), (yx, yy) = getattr(component, "transform", ((1, 0), (0, 1)))
            start = len(points)
            points += [(x * xx + y * yx + component.x, x * xy + y * yy + component.y) for x, y in part]
            ends += [end + start for end in part_ends]
            flags += part_flags
            part_steps = dict(part_steps)
            for region in set(part_steps) | set(moves):
                left, up = moves[region][index] if region in moves else (0, 0)
                deltas = part_steps.get(region, [(0, 0)] * len(part))
                steps.setdefault(region, {})[start] = [(x * xx + y * yx + left, x * xy + y * yy + up) for x, y in deltas]
        whole = []
        for region, pieces in steps.items():
            deltas = [(0, 0)] * len(points)
            for start, piece in pieces.items():
                deltas[start:start + len(piece)] = piece
            whole.append((region, deltas))
        return points, whole, ends, flags

    def outline(self, name):
        glyph = self.glyf[name]
        if glyph.isComposite():
            return self.composite(name)
        return self.simple(name) if glyph.numberOfContours else ([], [], [], [])


def share(region, at):
    start, peak, end = region
    if at == peak:
        return 1.0
    if at <= start or at >= end:
        return 0.0
    return (at - start) / (peak - start) if at < peak else (end - at) / (end - peak)


def cut(path, name, script, cells):
    source = OPENED.get(path) or OPENED.setdefault(path, Source(path))
    points, steps, ends, flags = source.outline(name)
    width = cells * 600
    across, up = script["across"] * source.scale, script["up"] * source.scale
    left = width / 2 - across * source.metrics[name][0] / 2
    foot = script["middle"][1] - script["up"] * script["middle"][0]
    drawings = []
    for upright, level in script["weights"]:
        shares = [(share(region, source.place(upright)), share(region, source.place(level)), deltas) for region, deltas in steps]
        drawings.append([(across * (x + sum(s * deltas[i][0] for s, _, deltas in shares)) + left, up * (y + sum(s * deltas[i][1] for _, s, deltas in shares)) + foot) for i, (x, y) in enumerate(points)])
    regular = [(otRound(x), otRound(y)) for x, y in drawings[1]]
    variations = []
    for region, index in REGIONS:
        step = TupleVariation({"wght": region}, [(otRound(gx) - x, otRound(gy) - y) for (gx, gy), (x, y) in zip(drawings[index], regular)] + [(0, 0)] * 4)
        step.optimize(regular + [(0, 0), (width, 0), (0, 0), (0, 0)], ends)
        if step.hasImpact():
            variations.append((region, step.coordinates))
    return regular, ends, bytes(flags), variations, width


def varies(font, name):
    glyph = font["glyf"][name]
    return bool(font["gvar"].variations.get(name)) or (glyph.isComposite() and any(varies(font, part.glyphName) for part in glyph.components))


def give_back_weights(font, source, weights, cmap):
    glyf, variations, metrics = font["glyf"], font["gvar"].variations, font["hmtx"].metrics
    silent = [(cp, name) for cp, name in cmap.items() if cp in source.cmap and glyf[name].numberOfContours and not varies(font, name)]
    given = set()
    for cp, name in silent:
        points, ends, flags = glyf[name].getCoordinates(glyf)
        original, steps, original_ends, _ = source.outline(source.cmap[cp])
        if name in given or not steps or len(points) != len(original) or list(ends) != original_ends:
            continue
        fits = []
        for axis in (0, 1):
            here, there = [p[axis] for p in points], [p[axis] * source.scale for p in original]
            span = max(there) - min(there)
            scale = (max(here) - min(here)) / span if span else 1
            fits.append(scale * source.scale if all(abs((b - min(there)) * scale + min(here) - a) <= 2 for a, b in zip(here, there)) else None)
        if None in fits:
            continue
        glyph = Glyph()
        glyph.numberOfContours, glyph.endPtsOfContours, glyph.flags, glyph.coordinates = len(ends), list(ends), bytearray(flags), GlyphCoordinates(points)
        glyph.program = Program()
        glyph.program.fromBytecode([])
        glyph.recalcBounds(glyf)
        found = []
        for region, index in REGIONS:
            shares = [[(share(at, source.place(weight)), deltas) for at, deltas in steps] for weight in weights[index]]
            moves = [tuple(otRound(fits[axis] * sum(part * deltas[i][axis] for part, deltas in shares[axis])) for axis in (0, 1)) for i in range(len(points))]
            step = TupleVariation({"wght": region}, moves + [(0, 0)] * 4)
            step.optimize(list(points) + [(0, 0), (metrics[name][0], 0), (0, 0), (0, 0)], list(ends))
            if step.hasImpact():
                found.append(step)
        glyf.glyphs[name], variations[name] = glyph, found
        given.add(name)
    return len(given)


def cut_many(batch):
    return [(cp, script["name"], cut(path, name, script, cells)) for cp, path, name, script, cells in batch]


def main():
    parser = argparse.ArgumentParser()
    root = Path(__file__).resolve().parent
    parser.add_argument("font", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--letters", type=Path, default=root / "letters.json")
    parser.add_argument("--widths", type=Path, default=root / "data/unicode-width-17.json")
    parser.add_argument("--version", default="1.100")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--woff2", action="store_true")
    args = parser.parse_args()
    plan = json.loads(args.letters.read_text())
    ranges = json.loads(args.widths.read_text())["ranges"]
    starts = [row[0] for row in ranges]
    region = plan["families"][args.font.stem.replace("-Nerd", "").replace("-Hermes", "")]
    paths = {}
    for key, entry in plan["sources"].items():
        paths[key] = args.sources / entry["file"]
        if sha(paths[key]) != entry["sha256"]:
            raise ValueError(f"Source digest mismatch: {key}")
    font = TTFont(args.font, recalcTimestamp=False)
    cmap = dict(font.getBestCmap())
    work = {}
    letters = {key: Source(path).cmap for key, path in paths.items()}
    for script in plan["scripts"]:
        spans = [[int(limit, 16) for limit in span.split("-")] for span in script["ranges"]]
        wanted = [cp for cp in cmap if any(lo <= cp <= hi for lo, hi in spans)]
        for key in script["source"]:
            key = region if key == "REGION" else key
            for cp in wanted:
                cells = ranges[bisect.bisect_right(starts, cp) - 1][2]
                if cp in letters[key] and cp not in work and cells > 0:
                    work[cp] = (cp, str(paths[key]), letters[key][cp], script, cells)
    batches = list(work.values())
    batches = [batches[at:at + 150] for at in range(0, len(batches), 150)]
    glyf, variations, metrics = font["glyf"], font["gvar"].variations, font["hmtx"].metrics
    order = list(font.getGlyphOrder())
    advances = {name: index for index, name in enumerate(order)}
    if "HVAR" in font and font["HVAR"].table.AdvWidthMap:
        advances = dict(font["HVAR"].table.AdvWidthMap.mapping)
    presentations = [(selector, cp, name) for table in font["cmap"].tables if table.format == 14 for selector, pairs in table.uvsDict.items() for cp, name in pairs]
    counts = {}
    with Pool(args.jobs) as pool:
        for batch in pool.imap(cut_many, batches):
            for cp, script, (points, ends, flags, steps, width) in batch:
                name = f"uni{cp:04X}.cut" if cp <= 0xFFFF else f"u{cp:X}.cut"
                glyph = Glyph()
                glyph.numberOfContours = len(ends)
                if ends:
                    glyph.endPtsOfContours, glyph.flags, glyph.coordinates = ends, bytearray(flags), GlyphCoordinates(points)
                    glyph.program = Program()
                    glyph.program.fromBytecode([])
                    glyph.recalcBounds(glyf)
                glyf.glyphs[name] = glyph
                variations[name] = [TupleVariation({"wght": at}, deltas) for at, deltas in steps]
                metrics[name] = (width, getattr(glyph, "xMin", 0))
                order.append(name)
                cmap[cp] = name
                counts[script] = counts.get(script, 0) + 1
    if "voices" in plan:
        counts["voices"] = give_back_weights(font, Source(paths[plan["voices"]["source"]]), plan["voices"]["weights"], cmap)
    for _, cp, name in presentations:
        if name and cp in work:
            width = metrics[name][0]
            aside = (width - metrics[cmap[cp]][0]) // 2
            glyf.glyphs[name] = copy.deepcopy(glyf[cmap[cp]])
            glyf[name].coordinates.translate((aside, 0))
            glyf[name].recalcBounds(glyf)
            variations[name] = copy.deepcopy(variations[cmap[cp]])
            metrics[name] = (width, glyf[name].xMin)
    font.setGlyphOrder(order)
    glyf.glyphOrder = order
    if "HVAR" in font:
        font["HVAR"].table.AdvWidthMap = buildVarIdxMap([advances.get(name, NO_VARIATION) for name in order], order)
    for table in font["cmap"].tables:
        if table.isUnicode() and table.format in (4, 12):
            table.ensureDecompiled()
            table.cmap = {cp: name for cp, name in cmap.items() if table.format == 12 or cp <= 0xFFFF}
    options = subset.Options(layout_features=["*"], name_IDs=["*"], name_languages=["*"], notdef_outline=True, glyph_names=True, hinting=True, passthrough_tables=True, recalc_timestamp=False)
    keep = subset.Subsetter(options)
    keep.populate(unicodes=[*cmap, *(selector for selector, _, _ in presentations)])
    keep.subset(font)
    font["head"].fontRevision = float(args.version)
    for record in font["name"].names:
        if record.nameID == 5:
            record.string = f"Version {args.version}; CodexMono letters cut for two cells".encode(record.getEncoding())
        elif record.nameID == 3:
            record.string = f"{args.version};MONO;{font['name'].getDebugName(6)}".encode(record.getEncoding())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    font.save(args.output)
    report = {"font": args.font.name, "region": region, "cut": counts, "input_sha256": sha(args.font), "output_sha256": sha(args.output), "ttf_bytes": args.output.stat().st_size}
    if args.woff2:
        report.update(write_woff2(args.output))
    print(json.dumps(report))


if __name__ == "__main__":
    main()
