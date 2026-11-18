import json


def shared_symbols(policy_path, sources, categories, emoji, variations):
    policy = json.loads(policy_path.read_text())
    if policy.get("schema") != "codexmono.symbol-artwork.v1" or policy.get("presentation") != "same-outline-centered":
        raise ValueError("Unrecognized symbol artwork policy")
    if policy.get("source_precedence") != ["core", "symbols", "regional"] or policy.get("exclude_emoji_presentation") is not True:
        raise ValueError("Unreviewed symbol source or presentation policy")
    cmaps = {key: font.getBestCmap() for key, font in sources.items()}
    candidates = set().union(*(set(cmap) for cmap in cmaps.values()))
    result = {}
    text_lo, text_hi = policy["text_variation_range"]
    for cp in sorted(candidates):
        in_range = categories.get(cp) in policy["categories"] and any(lo <= cp <= hi for lo, hi in policy["ranges"])
        text_variation = cp in variations and text_lo <= cp <= text_hi
        if not (in_range or text_variation) or cp in emoji["Emoji_Presentation"]:
            continue
        for source in policy["source_precedence"]:
            if cp in cmaps[source]:
                result[cp] = (source, cmaps[source][cp])
                break
    return result
