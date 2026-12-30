import uharfbuzz as hb
from fontTools.otlLib.builder import buildLigatureSubstSubtable, buildLookup
from fontTools.ttLib import TTFont

from cut_letters import STEPS, center, draw, faces, outlines


def sequences(path):
    for line in path.read_text().splitlines():
        raw, _, state = line.partition(";")
        if not raw.startswith("#") and state:
            yield tuple(int(n,16) for n in raw.split())


def target(shaper, codes):
    buf = hb.Buffer()
    buf.add_codepoints(list(codes))
    buf.guess_segment_properties()
    hb.shape(shaper, buf)
    return buf.glyph_infos[0].codepoint


def glyphs(codes, cmap, forms):
    names = []
    for i,cp in enumerate(codes):
        if cp == 0xFE0F:
            names[-1] = forms.get(codes[i-1]) or names[-1]
        else:
            names.append(cmap[cp])
    return tuple(names)


def compose(font, rules):
    gsub = font["GSUB"].table
    index = len(gsub.LookupList.Lookup)
    lookup = buildLookup([buildLigatureSubstSubtable(rules)])
    gsub.LookupList.Lookup.append(lookup)
    gsub.LookupList.LookupCount = index + 1
    for item in gsub.FeatureList.FeatureRecord:
        if item.FeatureTag == "ccmp":
            item.Feature.LookupListIndex.insert(0, index)
            item.Feature.LookupCount = len(item.Feature.LookupListIndex)


def integrate(family, paths, props, weights, coords):
    font = family.font
    path = paths["emoji"]
    source = faces(path, weights, STEPS)
    original = TTFont(path)
    shaper = hb.Font(hb.Face(path.read_bytes()))
    cmap = family.cmap
    forms = next(t for t in font["cmap"].tables if t.format == 14).uvsDict
    variants = dict(forms[0xFE0F])
    outputs = {}

    def install(gid, name):
        masters, ends, flags = outlines(source, gid)
        scale = 1200/2600
        drawings = center(masters, scale, 0, 365-700*scale)
        draw(family, name, 1200, coords, drawings, ends, flags)
        outputs[gid] = name

    for cp in sorted(props["Emoji_Presentation"]):
        if cp == 0x26A1 or 0x1F1E6 <= cp <= 0x1F1FF:
            continue
        gid = original.getGlyphID(original.getBestCmap()[cp])
        install(gid, cmap[cp])
    for cp,name in sorted(variants.items()):
        if cp < 128 or cp in props["Emoji_Presentation"] or name and name.endswith(".presentationFE0F"):
            continue
        gid = original.getGlyphID(original.getBestCmap()[cp])
        alternate = name or f"emoji.alt{cp:X}"
        install(gid, alternate)
        variants[cp] = alternate
    forms[0xFE0F] = sorted(variants.items())
    rules = {}
    for codes in sequences(paths["sequences"]):
        names = glyphs(codes, cmap, variants)
        if len(names) < 2:
            continue
        gid = target(shaper, codes)
        if gid not in outputs:
            install(gid, f"emoji.seq{gid}")
        rules[names] = outputs[gid]
        if 0xFE0F in codes:
            rules[tuple(cmap[cp] for cp in codes)] = outputs[gid]
    compose(font, rules)
    return {"emoji":len(outputs), "sequences":len(rules)}
