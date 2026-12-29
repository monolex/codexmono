import argparse
import bisect
import hashlib
import json
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen

from repair_fonts import KR_RANGES, OLD_HANGUL, REGULAR, early_peak, properties, thin_glyphs, unicode_categories
from symbol_artwork import shared_symbols


def outline(glyphs, name):
    pen = DecomposingRecordingPen(glyphs)
    glyphs[name].draw(pen)
    bounds = BoundsPen(glyphs)
    glyphs[name].draw(bounds)
    return pen.value, bounds.bounds


def same_shape(actual, reference):
    actual_path, actual_box = actual
    reference_path, reference_box = reference
    if actual_box is None or reference_box is None:
        return actual_box == reference_box and actual_path == reference_path
    actual_span = max(actual_box[2] - actual_box[0], actual_box[3] - actual_box[1])
    reference_span = max(reference_box[2] - reference_box[0], reference_box[3] - reference_box[1])
    if not actual_span or not reference_span or len(actual_path) != len(reference_path):
        return False
    tolerance = 3 / actual_span
    for (actual_op, actual_points), (reference_op, reference_points) in zip(actual_path, reference_path):
        if actual_op != reference_op or len(actual_points) != len(reference_points):
            return False
        for actual_point, reference_point in zip(actual_points, reference_points):
            if actual_point is None or reference_point is None:
                if actual_point != reference_point:
                    return False
                continue
            for axis in (0, 1):
                left = (actual_point[axis] - actual_box[axis]) / actual_span
                right = (reference_point[axis] - reference_box[axis]) / reference_span
                if abs(left - right) > tolerance:
                    return False
    return True


def same_translated_outline(actual, reference, offset):
    if len(actual) != len(reference):
        return False
    for (op, points), (ref_op, ref_points) in zip(actual, reference):
        if op != ref_op or len(points) != len(ref_points):
            return False
        for point, ref_point in zip(points, ref_points):
            if point is None or ref_point is None:
                if point != ref_point:
                    return False
            elif abs(point[0] - ref_point[0] - offset) > 1 or abs(point[1] - ref_point[1]) > 1:
                return False
    return True


class Expected:
    def __init__(self, font, weight):
        self.plain = font.getGlyphSet(location={"wght": weight})
        place = self.plain.location.get("wght", 0)
        self.thin = set(thin_glyphs(font))
        if self.thin:
            self.moved = font.getGlyphSet(location={"wght": REGULAR * (1 + place) if place < 0 else REGULAR + (1 - REGULAR) * place}, normalized=True)
        found = font["gvar"].variations.items() if "gvar" in font and place > 0 else ()
        self.peaks = {name: peak for name, variations in found for peak in map(early_peak, variations) if peak}
        if self.peaks:
            self.stretched = font.getGlyphSet(location={"wght": place * max(self.peaks.values())}, normalized=True)

    def outline(self, name):
        glyphs = self.moved if name in self.thin else self.stretched if name in self.peaks else self.plain
        return outline(glyphs, name)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("fonts", type=Path)
    parser.add_argument("--widths", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--expect-fonts", type=int, default=12)
    parser.add_argument("--require-woff2", action="store_true")
    parser.add_argument("--sources", type=Path, default=Path(__file__).resolve().parent / "sources.json")
    parser.add_argument("--emoji-widths", type=Path, default=Path(__file__).resolve().parent / "data/emoji-widths-17.json")
    args = parser.parse_args()
    if args.expect_fonts < 1:
        raise ValueError("The expected font count must be positive")
    data = json.loads(args.widths.read_text())
    ranges = data["ranges"]
    starts = [row[0] for row in ranges]
    presentation = json.loads(args.emoji_widths.read_text())
    source_manifest = json.loads(args.sources.read_text())
    source_paths = {key: args.sources.parent / entry["file"] for key, entry in source_manifest["inputs"].items()}
    for key, path in source_paths.items():
        if hashlib.sha256(path.read_bytes()).hexdigest() != source_manifest["inputs"][key]["sha256"]:
            raise ValueError(f"Audit input digest mismatch: {key}")
    for relative, expected in source_manifest["baseline"].items():
        if hashlib.sha256((args.baseline / relative).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Audit baseline digest mismatch: {relative}")
    sources = {"core": TTFont(args.baseline / "ttf/CodexMono.ttf"),
               "regional": TTFont(args.baseline / "ttf/CodexMono-EA.ttf"),
               "symbols": TTFont(source_paths["symbols"])}
    categories = unicode_categories(source_paths["unicode_data"])
    emoji = properties(source_paths["emoji_data"])
    variations = {cp for cp, _, _ in presentation}
    artwork = shared_symbols(source_paths["artwork_policy"], sources, categories, emoji, variations)
    source_glyphs = {(key, weight): Expected(font, weight) for key, font in sources.items() for weight in (100, 200, 300, 400, 500, 600, 700, 800)}
    approved = {(cp, weight): source_glyphs[(source, weight)].outline(name) for cp, (source, name) in artwork.items() for weight in (100, 200, 300, 400, 500, 600, 700, 800)}
    family_artwork = {}
    presentation_widths = {(cp, selector): cells * 600 for cp, selector, cells in presentation}
    def width_of(cp):
        return ranges[bisect.bisect_right(starts, cp) - 1][2]
    reports = []
    paths = sorted(args.fonts.rglob("*.ttf"))
    if len(paths) != args.expect_fonts:
        raise ValueError(f"Expected {args.expect_fonts} font files, found {len(paths)}")
    for path in paths:
        font = TTFont(path)
        cmap = font.getBestCmap()
        baseline = TTFont(args.baseline / path.relative_to(args.fonts))
        missing = sorted(cp for cp in set(baseline.getBestCmap()) - set(cmap) if not any(lo <= cp <= hi for lo, hi in OLD_HANGUL))
        absent = [cp for lo, hi in [(0x2580, 0x259F), (0x2800, 0x28FF), (0x1FB00, 0x1FB3B)] for cp in range(lo, hi + 1) if cp not in cmap]
        regional = TTFont(args.baseline / "ttf/CodexMono-EA.ttf")
        absent.extend(cp for cp in regional.getBestCmap() if (0xFF00 <= cp <= 0xFFEF or ("-KR" in path.name and any(lo <= cp <= hi for lo, hi in KR_RANGES))) and cp not in cmap)
        regional.close()
        axis = [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in font["fvar"].axes]
        face = hb.Face(path.read_bytes())
        failures = []
        samples = []
        baseline_axis = [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in baseline["fvar"].axes]
        if axis != baseline_axis:
            failures.append({"axis_before": baseline_axis, "axis_after": axis})
        preserved_shapes = 0
        checked_artwork = 0
        for weight in (100, 200, 300, 400, 500, 600, 700, 800):
            shaped = hb.Font(face)
            shaped.scale = (face.upem, face.upem)
            shaped.set_variations({"wght": weight})
            before = len(failures)
            for cp, name in sorted(cmap.items()):
                expected = width_of(cp)
                if expected < 0:
                    continue
                buffer = hb.Buffer()
                buffer.flags = hb.BufferFlags.DO_NOT_INSERT_DOTTED_CIRCLE
                buffer.add_codepoints([cp])
                buffer.guess_segment_properties()
                hb.shape(shaped, buffer, {"kern": False, "liga": False, "calt": False})
                advance = sum(position.x_advance for position in buffer.glyph_positions)
                if advance != expected * 600:
                    failures.append({"cp": f"U+{cp:04X}", "glyph": name, "weight": weight, "expected": expected * 600, "actual": advance,
                                     "shaped": [font.getGlyphName(info.codepoint) for info in buffer.glyph_infos]})
            for text, expected in data["samples"] + [["A\u0301", 1], ["Ǆ\u0301", 1], ["e\u0301", 1], ["가\u302e", 2], ["가\u302f", 2], ["▘▘ ▝▝", 5]]:
                if any(ord(char) not in cmap and ord(char) not in (0xFE0E, 0xFE0F) for char in text):
                    continue
                buffer = hb.Buffer()
                buffer.add_str(text)
                buffer.guess_segment_properties()
                hb.shape(shaped, buffer, {"kern": False, "liga": False, "calt": False})
                advance = sum(position.x_advance for position in buffer.glyph_positions)
                samples.append({"text": text, "weight": weight, "expected": expected * 600, "actual": advance})
                if advance != expected * 600:
                    failures.append({"text": text, "weight": weight, "expected": expected * 600, "actual": advance})
            for cp, selector, expected in presentation:
                if cp not in cmap:
                    continue
                buffer = hb.Buffer()
                buffer.add_codepoints([cp, selector])
                buffer.guess_segment_properties()
                hb.shape(shaped, buffer, {"kern": False, "liga": False, "calt": False})
                advance = sum(position.x_advance for position in buffer.glyph_positions)
                if advance != expected * 600:
                    failures.append({"presentation": [f"U+{cp:04X}", f"U+{selector:04X}"], "weight": weight, "expected": expected * 600, "actual": advance})
            print(json.dumps({"font": path.name, "weight": weight, "cmap": len(cmap), "width_failures": len(failures) - before}), flush=True)
            old_glyphs = Expected(baseline, weight)
            new_glyphs = font.getGlyphSet(location={"wght": weight})
            for cp in artwork:
                if cp not in cmap:
                    failures.append({"missing_shared_symbol": f"U+{cp:04X}", "weight": weight})
                    continue
                default = outline(new_glyphs, cmap[cp])
                if not same_shape(default, approved[(cp, weight)]):
                    failures.append({"unapproved_symbol_outline": f"U+{cp:04X}", "weight": weight, "source": artwork[cp][0]})
                for selector in ((0, 0xFE0E, 0xFE0F) if cp in variations else (0,)):
                    buffer = hb.Buffer()
                    buffer.add_codepoints([cp, selector] if selector else [cp])
                    buffer.guess_segment_properties()
                    hb.shape(shaped, buffer, {"kern": False, "liga": False, "calt": False})
                    drawings = [outline(new_glyphs, font.getGlyphName(info.codepoint)) for info in buffer.glyph_infos]
                    drawings = [drawing for drawing in drawings if drawing[1] is not None]
                    expected = presentation_widths[(cp, selector)] if selector else width_of(cp) * 600
                    actual_advance = sum(position.x_advance for position in buffer.glyph_positions)
                    expected_drawings = 0 if default[1] is None else 1
                    if len(drawings) != expected_drawings or actual_advance != expected:
                        failures.append({"symbol_shaping": f"U+{cp:04X}", "selector": selector, "weight": weight, "drawings": len(drawings), "advance": actual_advance, "expected": expected})
                        continue
                    drawing = drawings[0][0] if drawings else []
                    offset = (expected - width_of(cp) * 600) / 2
                    if not same_translated_outline(drawing, default[0], offset):
                        failures.append({"presentation_artwork": f"U+{cp:04X}", "selector": selector, "weight": weight})
                    key = (cp, selector, weight)
                    first = family_artwork.setdefault(key, drawing)
                    if not same_translated_outline(drawing, first, 0):
                        failures.append({"family_artwork_mismatch": f"U+{cp:04X}", "selector": selector, "weight": weight})
                    checked_artwork += 1
            for char in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+-=()[]{}éÅñ가나다라마바사아자차카타파하天地中文日本語':
                cp = ord(char)
                old_name = baseline.getBestCmap().get(cp)
                if old_name is None or baseline["hmtx"].metrics[old_name][0] != width_of(cp) * 600:
                    continue
                preserved_shapes += 1
                if not same_translated_outline(outline(new_glyphs, cmap[cp])[0], old_glyphs.outline(old_name)[0], 0):
                    failures.append({"changed_reference_outline": char, "weight": weight})
        marker = cmap.get(0x23FA)
        marker_data = None
        if marker:
            glyphs = font.getGlyphSet()
            pen = BoundsPen(glyphs)
            glyphs[marker].draw(pen)
            marker_data = {"advance": font["hmtx"].metrics[marker][0], "contours": font["glyf"][marker].numberOfContours, "bounds": pen.bounds}
            if marker_data["advance"] != 600 or marker_data["contours"] != 1:
                failures.append({"record_marker": marker_data})
        else:
            failures.append({"missing": "U+23FA"})
        web_path = path.parent.parent / "woff2" / (path.stem + ".woff2")
        web_parity = None
        if web_path.exists():
            web = TTFont(web_path)
            comparable = [tag for tag in font.keys() if tag not in ("GlyphOrder", "head", "loca", "glyf", "hmtx")]
            web_parity = (web.getBestCmap() == cmap and web["hmtx"].metrics == font["hmtx"].metrics
                          and web.getGlyphOrder() == font.getGlyphOrder()
                          and all(web.getTableData(tag) == font.getTableData(tag) for tag in comparable))
            if web_parity and web.getTableData("glyf") != font.getTableData("glyf"):
                for name in font.getGlyphOrder():
                    left = font["glyf"][name].getCoordinates(font["glyf"])
                    right = web["glyf"][name].getCoordinates(web["glyf"])
                    if left[0] != right[0] or left[1] != right[1] or [value & 1 for value in left[2]] != [value & 1 for value in right[2]]:
                        web_parity = False
                        break
            if not web_parity:
                failures.append({"woff2_parity": False})
            web.close()
        elif args.require_woff2:
            failures.append({"missing_woff2": str(web_path)})
        reports.append({"font": str(path.relative_to(args.fonts)), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                        "axis": axis, "lost_codepoints": missing, "missing_terminal_repertoire": absent,
                        "failures": failures, "samples": samples, "record_marker": marker_data,
                        "preserved_reference_shapes": preserved_shapes, "woff2_parity": web_parity})
        reports[-1]["checked_symbol_artwork"] = checked_artwork
        font.close()
        baseline.close()
    args.report.write_text(json.dumps({"harfbuzz": hb.version_string(), "width_policy": data["crate"], "fonts": reports}, indent=2, ensure_ascii=False))
    failed = sum(len(r["failures"]) + len(r["lost_codepoints"]) + len(r["missing_terminal_repertoire"]) for r in reports)
    print(json.dumps({"fonts": len(reports), "failures": failed}), flush=True)
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
