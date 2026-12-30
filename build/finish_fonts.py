import argparse
import copy
import json
from pathlib import Path

import freetype as ft
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph

from cut_letters import LOAD, ROOT, STEPS, center, draw, faces, outlines
from fit_emoji import compose
from repair_fonts import Family, NO_VARIATION, WEIGHTS, sha, write_woff2


def match_core(family, core):
    names = [n for n in family.order if n.startswith("core.")]
    for name in names:
        origin = name[5:]
        glyph = copy.deepcopy(core["glyf"][origin])
        if glyph.isComposite():
            for part in glyph.components:
                part.glyphName = "core." + part.glyphName
        family.font["glyf"].glyphs[name] = glyph
        family.font["hmtx"].metrics[name] = core["hmtx"][origin]
        family.variations[name] = core["gvar"].variations.get(origin, [])
        family.hvar_sources[name] = NO_VARIATION
    return len(names)


def fit_symbols(family, path, shared):
    font = family.font
    cmap = family.cmap
    source = faces(path, WEIGHTS, STEPS)
    coords = [v for _,v in sorted(font["avar"].segments["wght"].items())]
    variants = dict(next(t for t in font["cmap"].tables if t.format == 14).uvsDict[0xFE0F])
    private = {c for c in cmap if 0xE000<=c<=0xF8FF or 0xF0000<=c<=0xFFFFD}
    private.difference_update(range(0xE0B0,0xE0D8), range(0xEE00,0xEE06))
    targets = (shared | private | set(range(32,127))) - set(range(0x23BA,0x23BE))
    fitted = []
    for cp in sorted(targets):
        name = cmap[cp]
        width = font["hmtx"][name][0]
        gid = font.getGlyphID(name)
        edges = []
        for face in source.values():
            face.load_glyph(gid, LOAD)
            box = face.glyph.outline.get_bbox()
            edges.append((box.xMin,box.xMax))
        low, high = min(l for l,r in edges), max(r for l,r in edges)
        if low>=0 and high<=width:
            continue
        factor = min(1, width/(high-low))
        shift = min(max(0, -low*factor), width-high*factor)
        masters, ends, flags = outlines(source, gid)
        drawings = center(masters,factor,shift,365*(1-factor))
        draw(family,name,width,coords,drawings,ends,flags)
        if cp in shared and variants.get(cp):
            alt = variants[cp]
            advance = font["hmtx"][alt][0]
            translated = center(drawings,1,(advance-width)/2,0)
            draw(family,alt,advance,coords,translated,ends,flags)
        fitted.append([cp,low,high,factor,shift])
    return fitted


def new_icons(family, path):
    source = {3:ft.Face(str(path))}
    font = TTFont(path,lazy=True)
    cmap = font.getBestCmap()
    added = []
    for cp in sorted(cmap.keys()-family.cmap.keys()):
        if not (0xE000<=cp<=0xF8FF or 0xF0000<=cp<=0xFFFFD):
            continue
        masters, ends, flags = outlines(source, font.getGlyphID(cmap[cp]))
        scale = 600 / font["hmtx"][cmap[cp]][0]
        drawings = center(masters, scale, 0, 360-614*scale)
        name = f"nerd.{cp:X}"
        draw(family,name,600,[],drawings,ends,flags)
        family.cmap[cp] = name
        added.append(cp)
    return added


def presentations(family):
    font = family.font
    cmap = family.cmap
    if 0xFE0F not in cmap:
        name = "uniFE0F"
        cmap[0xFE0F] = name
        family.order.append(name)
        font["glyf"].glyphs[name] = Glyph()
        font["hmtx"].metrics[name] = (0,0)
        family.hvar_sources[name] = NO_VARIATION
    forms = next(t for t in font["cmap"].tables if t.format == 14).uvsDict
    rules = {(cmap[c],cmap[0xFE0F]):n for c,n in forms[0xFE0F] if c<256 and n}
    compose(font,rules)
    return len(rules)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("font",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--core",type=Path,required=True)
    parser.add_argument("--sources",type=Path,required=True)
    parser.add_argument("--report",type=Path,required=True)
    parser.add_argument("--woff2",action="store_true")
    args = parser.parse_args()
    shared = {row["cp"] for row in json.loads(args.report.read_text())[0]["shared_artwork"]}
    font = TTFont(args.font,recalcTimestamp=False)
    family = Family(font)
    copies = match_core(family,TTFont(args.core,lazy=True))
    fitted = fit_symbols(family,args.font,shared)
    added = []
    if args.font.stem.endswith(("-Nerd","-Hermes")):
        entry = json.loads((ROOT / "letters.json").read_text())["sources"]["nerd"]
        added = new_icons(family,args.sources / entry["file"])
    pairs = presentations(family)
    family.write_cmap()
    font["glyf"].glyphOrder = family.order
    args.output.parent.mkdir(parents=True,exist_ok=True)
    font.save(args.output)
    result = {"font":args.output.name,"core":copies,"fitted":fitted,"added":added,"pairs":pairs,"mapped":len(family.cmap),"sha256":sha(args.output)}
    if args.woff2:
        result.update(write_woff2(args.output))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
