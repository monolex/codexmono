import argparse
import json
from collections import Counter
from pathlib import Path

import freetype as ft
from fontTools.misc.roundTools import otRound
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from fontTools.ttLib.tables.ttProgram import Program
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.models import normalizeValue, piecewiseLinearMap

from repair_fonts import Family, NO_VARIATION, properties, sha, write_woff2


ROOT = Path(__file__).resolve().parent
STEPS = range(8)
ENDS = (0, 3, 7)
LOAD = ft.FT_LOAD_NO_SCALE | ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_NO_BITMAP


def axis(font, han, curve):
    bends = han["avar"].segments["wght"]
    places = [piecewiseLinearMap((w-100)/800, bends) for w in curve]
    coords = [normalizeValue(x, (places[0], places[3], places[7])) for x in places]
    font["avar"].segments["wght"] = {normalizeValue(i, (0, 3, 7)): x for i, x in enumerate(coords)}
    return coords


def faces(path, weights, steps):
    result = {}
    for i in steps:
        face = ft.Face(str(path))
        if face.has_multiple_masters:
            values = [weights[i] if a.tag == "wght" else a.default for a in face.get_variation_info().axes]
            face.set_var_design_coords(values)
        result[i] = face
    return result


def outlines(source, gid):
    masters = {}
    for i, face in source.items():
        face.load_glyph(gid, LOAD)
        shape = face.glyph.outline
        masters[i] = shape.points
    return masters, shape.contours, bytearray(t & 1 for t in shape.tags)


def draw(family, name, width, coords, masters, ends, flags):
    font = family.font
    pts = masters[3]
    glyph = Glyph()
    glyph.numberOfContours = len(ends)
    if pts:
        glyph.coordinates = GlyphCoordinates(pts)
        glyph.endPtsOfContours, glyph.flags = ends, flags
        glyph.program = Program()
        glyph.recalcBounds(None)
    if name not in font["glyf"]:
        family.order.append(name)
    font["glyf"].glyphs[name] = glyph
    font["hmtx"].metrics[name] = (width, getattr(glyph, "xMin", 0))
    family.hvar_sources[name] = NO_VARIATION
    steps = []
    indices = sorted(masters)
    for j, i in enumerate(indices):
        if i == 3 or masters[i] == pts:
            continue
        support = coords[indices[max(0,j-1)]], coords[i], coords[indices[min(len(indices)-1,j+1)]]
        deltas = [(a-x, b-y) for (a,b), (x,y) in zip(masters[i],pts)]
        step = TupleVariation({"wght":support}, deltas + [(0,0)]*4)
        if len(pts) > 12 and width == 1200:
            step.optimize(pts + [(0,0),(width,0),(0,0),(0,0)], ends)
        steps.append(step)
    family.variations[name] = steps


def latin(family, path, coords, weights):
    font = family.font
    source = faces(path, weights, STEPS)
    limit = font.getGlyphID("idotbelowdotless")
    names = family.order[:limit+1] + [family.cmap[c] for c in (*range(0x2500,0x2580),0x2010,0x2011,0x2212)]
    count = 0
    for name in dict.fromkeys(names):
        if not family.variations.get(name):
            continue
        masters, ends, flags = outlines(source, font.getGlyphID(name))
        draw(family, name, font["hmtx"][name][0], coords, masters, ends, flags)
        count += 1
    return count


def center(masters, scale, left, dy):
    return {i:[(otRound(x*scale+left), otRound(y*scale+dy)) for x,y in pts] for i,pts in masters.items()}


def regional(family, plan, paths, region, coords, reserved):
    covered = set(reserved)
    counts = Counter()
    fonts = {}
    for script in plan["scripts"]:
        curve = script["curve"]
        steps = ENDS if curve == "han" else STEPS
        spans = [[int(x,16) for x in s.split("-")] for s in script["ranges"]]
        wanted = {cp for cp in family.cmap if any(lo<=cp<=hi for lo,hi in spans)} - covered
        for key in script["source"]:
            key = region if key == "REGION" else key
            if key not in fonts:
                fonts[key] = TTFont(paths[key], lazy=True)
            original = fonts[key]
            cmap = original.getBestCmap()
            group = sorted(wanted.intersection(cmap))
            if not group:
                continue
            source = faces(paths[key], plan["weights"][curve], steps)
            units = original["head"].unitsPerEm
            for cp in group:
                name = family.cmap[cp]
                width = family.font["hmtx"][name][0]
                if not width:
                    continue
                gid = original.getGlyphID(cmap[cp])
                masters, ends, flags = outlines(source, gid)
                advance = original["hmtx"][cmap[cp]][0]
                scale = script["scale"]/units
                shift = script["shift"]
                if width == 600 and advance * scale * 1000 > width:
                    factor = width/(advance * scale * 1000)
                    scale *= factor
                    shift = 365 + (shift-365)*factor
                scale *= 1000
                drawings = center(masters, scale, (width-advance*scale)/2, shift)
                draw(family, name, width, coords, drawings, ends, flags)
                counts[script["name"]] += 1
            wanted.difference_update(group)
            covered.update(group)
            if not wanted:
                break
    return counts


def symbols(family, paths, coords, protected):
    font = family.font
    original = TTFont(paths["MONO"], lazy=True)
    source = faces(paths["MONO"], [245,0,0,400,0,0,0,780], ENDS)
    matches = 0
    for cp in sorted(set(original.getBestCmap()).intersection(family.cmap) - protected):
        name = family.cmap[cp]
        glyph = font["glyf"][name]
        if cp >= 0xE000 or cp < 128 or glyph.numberOfContours <= 0 or family.variations.get(name):
            continue
        points = list(glyph.coordinates)
        gid = original.getGlyphID(original.getBestCmap()[cp])
        masters, ends, flags = outlines(source, gid)
        if len(points) != len(masters[3]) or ends != list(glyph.endPtsOfContours):
            continue
        factors = []
        for k in (0,1):
            old = [p[k] for p in points]
            raw = [p[k] for p in masters[3]]
            factor = (max(old)-min(old))/(max(raw)-min(raw) or 1)
            offset = min(old)-min(raw)*factor
            if any(abs(x*factor+offset-y)>2 for x,y in zip(raw,old)):
                break
            factors.append(factor)
        if len(factors) != 2:
            continue
        drawings = {i:[tuple(otRound(c[k]+(a[k]-b[k])*factors[k]) for k in (0,1))
                       for c,a,b in zip(points,pts,masters[3])] for i,pts in masters.items()}
        if drawings[0] != drawings[7]:
            draw(family, name, font["hmtx"][name][0], coords, drawings, ends, glyph.flags)
            matches += 1
    return matches


def math_signs(family, path, coords, codes):
    source = {3:ft.Face(str(path))}
    for code in codes:
        cp = int(code,16)
        masters, ends, flags = outlines(source, source[3].get_char_index(cp))
        xs = [x for x,y in masters[3]]
        scale = min(1, 560/(max(xs)-min(xs)))
        drawings = center(masters,scale,300-scale*(max(xs)+min(xs))/2,365*(1-scale))
        name = "math"+code
        draw(family,name,600,coords,drawings,ends,flags)
        family.cmap[cp] = name


def stamp_version(font):
    font["head"].fontRevision = 1.100
    for record in font["name"].names:
        if record.nameID == 5:
            record.string = "Version 1.100; CodexMono 1.1.0-rc.3".encode(record.getEncoding())
        elif record.nameID == 3:
            record.string = ("1.100-rc.3;MONO;"+font["name"].getDebugName(6)).encode(record.getEncoding())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("font", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--woff2", action="store_true")
    args = parser.parse_args()
    plan = json.loads((ROOT / "letters.json").read_text())
    paths = {key:args.sources/entry["file"] for key,entry in plan["sources"].items()}
    region = plan["families"][args.font.stem.replace("-Nerd","").replace("-Hermes","")]
    font = TTFont(args.font, recalcTimestamp=False)
    family = Family(font)
    props = properties(ROOT / "data/emoji-data-17.txt")
    coords = axis(font, TTFont(paths[region],lazy=True), plan["weights"]["han"])
    counts = {}
    counts["latin"] = latin(family, args.font, coords, plan["weights"]["latin"])
    protected = props["Emoji"] | {cp for cp,n in family.cmap.items() if n.startswith(("shared_", "symbol."))}
    protected.update(range(0x2500,0x2900))
    counts["symbols"] = symbols(family, paths, coords, protected)
    counts.update(regional(family, plan, paths, region, coords, protected))
    math_signs(family, paths["math"], coords, plan["math"])
    if "Hermes" in args.font.name:
        from fit_emoji import integrate
        counts.update(integrate(family, paths, props, plan["weights"]["emoji"], coords))
    family.write_cmap()
    font["glyf"].glyphOrder = family.order
    stamp_version(font)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    font.save(args.output)
    result = {"font":args.output.name,"counts":counts,"mapped":len(family.cmap),"sha256":sha(args.output)}
    if args.woff2:
        result.update(write_woff2(args.output))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
