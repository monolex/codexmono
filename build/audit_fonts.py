import argparse
import bisect
import hashlib
import json
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("fonts", type=Path)
    parser.add_argument("--widths", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--expect-fonts", type=int, default=12)
    parser.add_argument("--require-woff2", action="store_true")
    parser.add_argument("--emoji-widths", type=Path, default=Path(__file__).resolve().parent / "data/emoji-widths-17.json")
    args = parser.parse_args()
    if args.expect_fonts < 1:
        raise ValueError("The expected font count must be positive")
    data = json.loads(args.widths.read_text())
    ranges = data["ranges"]
    starts = [row[0] for row in ranges]
    presentation = json.loads(args.emoji_widths.read_text())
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
        missing = sorted(set(baseline.getBestCmap()) - set(cmap))
        absent = [cp for lo, hi in [(0x2580, 0x259F), (0x2800, 0x28FF), (0x1FB00, 0x1FB3B)] for cp in range(lo, hi + 1) if cp not in cmap]
        regional = TTFont(args.baseline / "ttf/CodexMono-EA.ttf")
        absent.extend(cp for cp in regional.getBestCmap() if (0xFF00 <= cp <= 0xFFEF or ("-KR" in path.name and (0x3040 <= cp <= 0x30FF or 0x31F0 <= cp <= 0x31FF))) and cp not in cmap)
        regional.close()
        axis = [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in font["fvar"].axes]
        face = hb.Face(path.read_bytes())
        failures = []
        samples = []
        baseline_axis = [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in baseline["fvar"].axes]
        if axis != baseline_axis:
            failures.append({"axis_before": baseline_axis, "axis_after": axis})
        preserved_shapes = 0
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
            old_glyphs = baseline.getGlyphSet(location={"wght": weight})
            new_glyphs = font.getGlyphSet(location={"wght": weight})
            for char in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+-=()[]{}éÅñ가나다라마바사아자차카타파하天地中文日本語':
                cp = ord(char)
                old_name = baseline.getBestCmap().get(cp)
                if old_name is None or baseline["hmtx"].metrics[old_name][0] != width_of(cp) * 600:
                    continue
                old_pen = DecomposingRecordingPen(old_glyphs)
                new_pen = DecomposingRecordingPen(new_glyphs)
                old_glyphs[old_name].draw(old_pen)
                new_glyphs[cmap[cp]].draw(new_pen)
                preserved_shapes += 1
                if old_pen.value != new_pen.value:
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
        font.close()
        baseline.close()
    args.report.write_text(json.dumps({"harfbuzz": hb.version_string(), "width_policy": data["crate"], "fonts": reports}, indent=2, ensure_ascii=False))
    failed = sum(len(r["failures"]) + len(r["lost_codepoints"]) + len(r["missing_terminal_repertoire"]) for r in reports)
    print(json.dumps({"fonts": len(reports), "failures": failed}), flush=True)
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
