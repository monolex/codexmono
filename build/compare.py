import hashlib
import io
import json
import sys
from pathlib import Path

import freetype
import uharfbuzz as hb
from fontTools.ttLib import TTFont


ROOT = Path(__file__).resolve().parents[1]
SOURCES = Path(sys.argv[1])
OUT = ROOT / "site" / "compare"
OUT.mkdir(exist_ok=True)
SAMPLES = {
    "code": ("Code", ["const id = 0x1F + 42;", "const n = map[id] ?? 0;", "if (n !== 0) log(n);"], "jetbrains", "fira"),
    "shapes": ("Similar shapes", ["0O0  1Il  5Ss  8B  Z2", "bpdq  rn m  vv w  gjy", "()[]{} <>  ->  !=  =="], "cascadia", "source"),
    "mixed": ("Mixed scripts", ["AaBb  한글  漢字  かな", "かな  Code  中文  서울", "코드  東京  {01}  文件"], "d2", "sarasa-k"),
    "korean": ("Korean", ["01  src/한글.ts  128 ms", "02  src/서울.ts   94 ms", "03  src/코드.ts  108 ms"], "d2", "nanum"),
    "chinese": ("Simplified Chinese", ["01  打开文件  128 ms", "02  编译代码   94 ms", "03  保存完成  108 ms"], "sarasa-sc", "noto-sc"),
    "traditional": ("Traditional Chinese", ["01  開啟檔案  128 ms", "02  編譯程式   94 ms", "03  儲存完成  108 ms"], "sarasa-tc", "noto-tc"),
    "japanese": ("Japanese", ["01  ひらがな  128 ms", "02  カタカナ   94 ms", "03  読み込み  108 ms"], "sarasa-j", "noto-j"),
    "symbols": ("Math & arrows", ["x + y = 42    x ≠ 0", "a ≤ b ≤ c     a → b", "π × r²        ± ∞ √"], "jetbrains", "cascadia"),
    "frames": ("Box drawing", ["┌────────┬────────┐", "│ main   │ 128 ms │", "└────────┴────────┘"], "jetbrains", "plex"),
    "shades": ("Shaded blocks", ["░░░░▒▒▒▒▓▓▓▓████"] * 3, "previous", "jetbrains"),
    "braille": ("Braille", ["⠋ ⠙ ⠹ ⠸ ⠼ ⠴ ⠦ ⠧ ⠇", "⠁ ⠃ ⠇ ⡇ ⡧ ⡷ ⡿ ⣿ ⠿", "⣀ ⣄ ⣤ ⣦ ⣶ ⣷ ⣿ ⡿ ⠿"], "previous", "cascadia"),
    "icons": ("Nerd icons", ["  main      01", "  src       02", "  build      "], "previous", "nf"),
    "emoji": ("Emoji", ["😀 😎 🤖 👻 🐱 🦊", "📁 💻 🔧 💡 🔑 📦", "🌍 🚀 🧭 🎧 🎮 🔥"], "previous", "noto-emoji"),
    "joined": ("Joined emoji", ["👩‍💻 🧑‍🔬 👨‍🚀", "🐦‍🔥 🐈‍⬛ 🐕‍🦺", "🍋‍🟩 😵‍💫 🧑‍🎨"], "previous", "noto-emoji"),
}
FEATURES = {"kern":False, "liga":False, "clig":False, "calt":False}
WEIGHTS = range(100,801,100)
STYLES = {100:"Thin",200:"ExtraLight",300:"Light",400:"Regular",500:"Medium",600:"SemiBold",700:"Bold"}
ICONS = set(json.loads((ROOT / "build/data/nerd-names-3.5.1.json").read_text()))


def cuts(name, weights):
    return [name+"-"+STYLES[w]+".ttf" for w in weights]


FONTS = [
    ("codex","CodexMono EA Hermes",["CodexMono-EA-Hermes.ttf"],"https://github.com/monolex/codexmono"),
    ("previous","CodexMono 1.0.9",["previous.ttf"],"https://github.com/monolex/codexmono"),
    ("jetbrains","JetBrains Mono",["JetBrainsMono[wght].ttf"],"https://github.com/JetBrains/JetBrainsMono"),
    ("fira","Fira Code",["FiraCode-6.2.ttf"],"https://github.com/tonsky/FiraCode"),
    ("cascadia","Cascadia Code",["CascadiaCode[wght].ttf"],"https://github.com/microsoft/cascadia-code"),
    ("source","Source Code Pro",["SourceCodePro[wght].ttf"],"https://github.com/adobe-fonts/source-code-pro"),
    ("plex","IBM Plex Mono",cuts("IBMPlexMono",STYLES),"https://github.com/IBM/plex"),
    ("geist","Geist Mono",["GeistMono[wght].ttf"],"https://github.com/vercel/geist-font"),
    ("inconsolata","Inconsolata",["Inconsolata[wdth,wght].ttf"],"https://github.com/google/fonts/tree/main/ofl/inconsolata"),
    ("martian","Martian Mono",["MartianMono[wdth,wght].ttf"],"https://github.com/google/fonts/tree/main/ofl/martianmono"),
    ("roboto","Roboto Mono",["RobotoMono[wght].ttf"],"https://github.com/google/fonts/tree/main/ofl/robotomono"),
    ("noto","Noto Sans Mono",["NotoSansMono[wdth,wght].ttf"],"https://github.com/google/fonts/tree/main/ofl/notosansmono"),
    ("anonymous","Anonymous Pro",cuts("AnonymousPro",[400,700]),"https://github.com/google/fonts/tree/main/ofl/anonymouspro"),
    ("ubuntu","Ubuntu Sans Mono",["UbuntuSansMono[wght].ttf"],"https://github.com/google/fonts/tree/main/ufl/ubuntusansmono"),
    ("d2","D2Coding",["D2Coding-Ver1.3.2-20180524.ttf"],"https://github.com/naver/d2-coding-font"),
    ("nanum","Nanum Gothic Coding",["NanumGothicCoding.ttf"],"https://github.com/naver/nanumfont"),
    ("monoplex","Monoplex KR",cuts("MonoplexKR",[300,400]),"https://github.com/y-kim/monoplex"),
    ("jbmh","JetBrains Mono Hangul",cuts("JetBrainsMonoHangul",[300,400,700]),"https://github.com/Jhyub/JetBrainsMonoHangul"),
    ("nf","JetBrains Mono Nerd",cuts("JetBrainsMonoNerdFont",[400,700]),"https://github.com/ghostty-org/ghostty/tree/v1.4.0/src/font/res"),
    ("noto-emoji","Noto Emoji",["archive-Noto.ttf"],"https://github.com/googlefonts/noto-emoji"),
]
REGIONS = {"K":6,"SC":7,"TC":8,"J":5}
for region in REGIONS:
    FONTS.append(("sarasa-"+region.lower(),"Sarasa Mono "+region,cuts("SarasaMono"+region,[200,300,400,600,700]),"https://github.com/be5invis/Sarasa-Gothic/releases/tag/v1.0.44"))
    FONTS.append(("noto-"+region.lower(),"Noto Sans Mono CJK "+{"K":"KR","J":"JP"}.get(region,region),["NotoSansCJK-Regular.ttc","NotoSansCJK-Bold.ttc"],"https://github.com/notofonts/noto-cjk"))


def shape(font,text):
    buf=hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font,buf,FEATURES)
    return list(zip(buf.glyph_infos,buf.glyph_positions))


def available(font,lines):
    for text in lines:
        glyphs=shape(font,text)
        if any(g.codepoint==0 for g,p in glyphs):
            return False
    return True


def web_subset(face,codes,slug,number,filename):
    selection=hb.SubsetInput()
    selection.unicode_set.update(codes)
    selection.name_id_set.update(range(0,26))
    data=hb.subset(face,selection).blob.data
    f=TTFont(io.BytesIO(data),recalcTimestamp=False)
    family="CM Study "+str(number)
    if slug=="ubuntu":
        family="Ubuntu Sans Mono derivative "+family
    ps=family.replace(" ","")
    for record in f["name"].names:
        if record.nameID in (1,3,4,6,16,18,20,21,25):
            record.string=(family if record.nameID in (1,4,16,18,21) else ps).encode(record.getEncoding())
    if "CFF " in f:
        cff=f["CFF "].cff
        cff.fontNames=[ps]
        top=cff.topDictIndex[0]
        top.FamilyName=family
        top.FullName=family
    f.flavor="woff2"
    f.save(OUT/filename)


def metrics(face,font,weights,samples):
    info={}
    face.set_pixel_sizes(0,200)
    font.scale=(12800,12800)
    for w in weights:
        if face.has_multiple_masters:
            face.set_var_design_coords([w if ax.tag=="wght" else ax.default for ax in face.get_variation_info().axes])
            font.set_variations({"wght":w})
        cache={}
        x=font.get_nominal_glyph(ord("x"))
        zero=font.get_nominal_glyph(ord("0"))
        item={"x":round(font.get_glyph_extents(x).height/-12800,5) if x else 0,
              "cell":round(font.get_glyph_h_advance(zero)/12800,5) if zero and x else 0,"ink":{}}
        for key in samples:
            if key in ("shades","frames","braille","icons","joined","emoji"):
                continue
            ink=advance=0
            for line in SAMPLES[key][1]:
                for glyph,pos in shape(font,line):
                    gid=glyph.codepoint
                    if gid not in cache:
                        face.load_glyph(gid,freetype.FT_LOAD_RENDER|freetype.FT_LOAD_NO_HINTING|freetype.FT_LOAD_NO_BITMAP)
                        cache[gid]=sum(face.glyph.bitmap.buffer)/255
                    ink+=cache[gid]
                    advance+=pos.x_advance/64
            item["ink"][key]=round(100*ink/(advance*200),2)
        info[w]=item
    return info


def collect(slug,title,files,link):
    record={"name":title,"link":link,"files":[],"metrics":{}}
    for name in files:
        path=(ROOT / "fonts/hermes/ttf" if slug=="codex" else SOURCES)/name
        idx=REGIONS[slug.split("-")[1].upper()] if name.endswith(".ttc") else 0
        original=TTFont(path,fontNumber=idx,lazy=True)
        blob=path.read_bytes()
        f=hb.Face(blob,idx)
        font=hb.Font(f)
        variable="fvar" in original
        if variable:
            axis=next(a for a in original['fvar'].axes if a.axisTag=="wght")
            weights=[w for w in WEIGHTS if axis.minValue<=w<=axis.maxValue]
        else:
            weights=[original["OS/2"].usWeightClass]
        samples=[key for key,(_,lines,*_) in SAMPLES.items() if available(font,lines)]
        codes={ord(c) for key in samples for line in SAMPLES[key][1] for c in line}
        codes.update([32,48,72,120])
        filename=slug+('' if variable else '-'+str(weights[0]))+'.woff2'
        web_subset(f,codes,slug,filename.split('.')[0],filename)
        record["files"].append({"file":filename,"weights":weights,"samples":samples,
            "source":name,"sha256":hashlib.sha256(blob).hexdigest(),"index":idx})
        record["metrics"].update(metrics(freetype.Face(str(path),index=idx),font,weights,samples))
        if 400 in weights:
            if "joined" in samples:
                sequences=" ".join(SAMPLES["joined"][1]).split()
                record["joined"]=sum(sum(pos.x_advance>0 for glyph,pos in shape(font,text))==1 for text in sequences)
            cmap=set(original.getBestCmap())
            record["version"]={"codex":"1.1.0-rc.2","previous":"1.0.9"}.get(slug,original["name"].getDebugName(5).split(';')[0].removeprefix('Version '))
            if slug=="jbmh":
                record["version"]="20260222"
            record["copyright"]=original["name"].getDebugName(0)
            record["coverage"]=[len(cmap),len(cmap.intersection(range(0xac00,0xd7a4))),len(cmap.intersection(range(0x4e00,0xa000))),len(cmap.intersection(range(0x3040,0x3100))),len(cmap.intersection(range(0x2500,0x25a0))),sum(ord(c) in cmap for c in ICONS)]
        original.close()
    print(slug,record["version"],record["coverage"],list(record["metrics"]),flush=True)
    return record


if __name__=="__main__":
    fonts={slug:collect(slug,*params) for slug,*params in FONTS}
    (OUT/"catalog.json").write_text(json.dumps({"samples":SAMPLES,"fonts":fonts},ensure_ascii=False,separators=(",",":"))+"\n")
