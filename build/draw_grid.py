import argparse
import json
import math
from pathlib import Path

from fontTools.misc.roundTools import otRound
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from fontTools.ttLib.tables.ttProgram import Program
from fontTools.ttLib.tables.TupleVariation import TupleVariation

from repair_fonts import sha, write_woff2


CELL, FOOT, HEAD = 600, -315, 1035
REACH_ACROSS, REACH_UP = 15, 60
LINE = (50, 82, 134)
DOT = 150
DOTS = ((0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (0, 3), (1, 3))
HYPHENS = {0x2010: (200, 400), 0x2011: (200, 400), 0x2212: (65, 535)}


def circle(x, y):
    radius, points, flags = DOT / 2, [], []
    for step in range(16):
        reach = radius if step % 2 == 0 else radius / math.cos(math.pi / 8)
        angle = -step * math.pi / 8
        points.append((otRound(x + reach * math.cos(angle)), otRound(y + reach * math.sin(angle))))
        flags.append(1 - step % 2)
    return points, flags


def braille(cp):
    points, flags, ends = [], [], []
    for bit, (column, row) in enumerate(DOTS):
        if cp - 0x2800 >> bit & 1:
            part, marks = circle(CELL * (2 * column + 1) / 4, HEAD - (HEAD - FOOT) * (2 * row + 1) / 8)
            points += part
            flags += marks
            ends.append(len(points) - 1)
    return points, flags, ends


def shade(level, bottom, top):
    points, ends = [], []
    edges = (55, 55, 20, 100, 100)
    columns = [otRound(CELL * i / 28) for i in range(29)]
    rows = [otRound(bottom + (top - bottom) * j / 64) for j in range(65)]
    for j in range(64):
        depth = min(j, 63 - j)
        spans = []
        for i in range(28):
            phase = (i - j + 2 * ((i // 4 + j // 4) % 2)) % 4
            if (0, 2, 1, 3)[phase] >= level:
                continue
            left, right = columns[i:i + 2]
            if depth < len(edges):
                gap = (right - left) * (100 - edges[depth]) / 200
                spans.append((otRound(left + gap), otRound(right - gap)))
            elif spans and spans[-1][1] == left:
                spans[-1] = (spans[-1][0], right)
            else:
                spans.append((left, right))
        for left, right in spans:
            points.extend(((left, rows[j]), (left, rows[j + 1]), (right, rows[j + 1]), (right, rows[j])))
            ends.append(len(points) - 1)
    return points, [1] * len(points), ends


def draw_shades(font):
    cmap = font.getBestCmap()
    block = font["glyf"][cmap[0x2588]]
    for level, cp in enumerate((0x2591, 0x2592, 0x2593), 1):
        points, flags, ends = shade(level, block.yMin, block.yMax)
        set_glyph(font, cmap[cp], [points] * 3, flags, ends)


def moved(value, middle, thick, double):
    if double:
        for line in (middle - 100, middle + 100):
            if abs(value - line) == 50:
                return line + math.copysign(thick / 2, value - line)
    if abs(value - middle) == 50:
        return middle + math.copysign(thick / 2, value - middle)
    if abs(value - middle) == 100:
        return middle + math.copysign(thick, value - middle)
    return value


def reached(value, low, high, reach):
    return low - reach if value < low else high + reach if value > high else value


def line(points, thick):
    double_across = any(x in (150, 450) for x, _ in points)
    double_up = any(y in (220, 520) for _, y in points)
    return [(reached(moved(x, 300, thick, double_across), 0, CELL, REACH_ACROSS), reached(moved(y, 370, thick, double_up), FOOT, HEAD, REACH_UP)) for x, y in points]


def arc(points, thick):
    count = len(points)
    ends = [index for index in range(count) if sorted(abs(a - b) for a, b in zip(points[index], points[(index + 1) % count])) == [0, 100]]
    turn = [(ends[0] + 1 + step) % count for step in range(count)]
    result = [None] * count
    for step in range(count // 2):
        pair = turn[step], turn[-1 - step]
        middle = [(a + b) / 2 for a, b in zip(points[pair[0]], points[pair[1]])]
        for index in pair:
            result[index] = tuple(m + (p - m) * thick / 100 for p, m in zip(points[index], middle))
    return [(reached(x, 0, CELL, REACH_ACROSS), reached(y, FOOT, HEAD, REACH_UP)) for x, y in result]


def set_glyph(font, name, drawings, flags, ends):
    glyf = font["glyf"]
    regular = [(otRound(x), otRound(y)) for x, y in drawings[1]]
    glyph = Glyph()
    glyph.numberOfContours = len(ends)
    if ends:
        glyph.endPtsOfContours, glyph.flags, glyph.coordinates = list(ends), bytearray(flags), GlyphCoordinates(regular)
        glyph.program = Program()
        glyph.program.fromBytecode([])
        glyph.recalcBounds(glyf)
    glyf.glyphs[name] = glyph
    steps = []
    for region, index in (((-1.0, -1.0, 0.0), 0), ((0.0, 1.0, 1.0), 2)):
        step = TupleVariation({"wght": region}, [(otRound(gx) - x, otRound(gy) - y) for (gx, gy), (x, y) in zip(drawings[index], regular)] + [(0, 0)] * 4)
        if step.hasImpact():
            steps.append(step)
    font["gvar"].variations[name] = steps
    font["hmtx"].metrics[name] = (CELL, getattr(glyph, "xMin", 0))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("font", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--woff2", action="store_true")
    args = parser.parse_args()
    font = TTFont(args.font, recalcTimestamp=False)
    cmap, glyf = font.getBestCmap(), font["glyf"]
    draw_shades(font)
    drawn = {"braille": 0, "lines": 0, "hyphens": 0, "powerline": 0, "shades": 3}
    for cp in range(0xE0B0, 0xE0B4):
        name = cmap[cp]
        glyph = glyf[name]
        glyph.coordinates = GlyphCoordinates([(x, FOOT if y == -300 else HEAD if y == 1020 else y) for x, y in glyph.coordinates])
        glyph.recalcBounds(glyf)
        drawn["powerline"] += 1
    for cp in range(0x2800, 0x2900):
        if cp in cmap:
            points, flags, ends = braille(cp)
            set_glyph(font, cmap[cp], [points] * 3, flags, ends)
            drawn["braille"] += 1
    for cp in range(0x2500, 0x2580):
        points, ends, flags = glyf[cmap[cp]].getCoordinates(glyf)
        points = list(points)
        if cp in (0x2571, 0x2572, 0x2573):
            continue
        shape = arc if 0x256D <= cp <= 0x2570 else line
        set_glyph(font, cmap[cp], [shape(points, thick) for thick in LINE], flags, ends)
        drawn["lines"] += 1
    hyphen = cmap[0x2D]
    points, ends, flags = glyf[hyphen].getCoordinates(glyf)
    left, right = min(x for x, _ in points), max(x for x, _ in points)
    order = list(font.getGlyphOrder())
    for cp, (start, stop) in HYPHENS.items():
        name = f"uni{cp:04X}.own"
        glyf.glyphs[name] = Glyph()
        glyph = glyf.glyphs[name]
        glyph.numberOfContours, glyph.endPtsOfContours, glyph.flags = len(ends), list(ends), bytearray(flags)
        glyph.coordinates = GlyphCoordinates([(start if x == left else stop if x == right else x, y) for x, y in points])
        glyph.program = Program()
        glyph.program.fromBytecode([])
        glyph.recalcBounds(glyf)
        font["gvar"].variations[name] = [TupleVariation(dict(step.axes), list(step.coordinates)) for step in font["gvar"].variations[hyphen]]
        font["hmtx"].metrics[name] = (CELL, glyph.xMin)
        order.append(name)
        for table in font["cmap"].tables:
            if table.isUnicode() and table.format in (4, 12):
                table.ensureDecompiled()
                table.cmap[cp] = name
        drawn["hyphens"] += 1
    if "HVAR" in font:
        advances = font["HVAR"].table.AdvWidthMap
        for cp in HYPHENS:
            advances.mapping[f"uni{cp:04X}.own"] = advances.mapping.get(hyphen, 0xFFFFFFFF)
    font.setGlyphOrder(order)
    glyf.glyphOrder = order
    args.output.parent.mkdir(parents=True, exist_ok=True)
    font.save(args.output)
    report = {"font": args.font.name, "drawn": drawn, "output_sha256": sha(args.output), "ttf_bytes": args.output.stat().st_size}
    if args.woff2:
        report.update(write_woff2(args.output))
    print(json.dumps(report))


if __name__ == "__main__":
    main()
