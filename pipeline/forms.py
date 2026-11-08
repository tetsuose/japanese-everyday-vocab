"""Common spoken forms for one vocabulary entry.

The conjugation class comes from the JMdict part of speech passed in by the
caller. Endings are only a check: if the reading does not match that class,
the paradigm is left out. Homophones stay on their own entries. This module
does not merge, rank, or rewrite the word list.
"""

from readings import annotate_surface

VERB_CLASS = {
    "v1", "v5u", "v5u-s", "v5k", "v5k-s", "v5g", "v5s", "v5t", "v5n",
    "v5b", "v5m", "v5r", "v5aru", "v5r-i", "vk", "vs-i", "vs-s",
}
SKIP_VERB = {"vz", "v2a-s", "v2k-s", "v2g-s", "v2s-s", "v2b-s", "v2t-s", "v2d-s", "v2h-s", "v2m-s", "v2n-s", "v2r-s", "v2w-s", "v2y-s", "v2z-s", "vs-c", "vn", "vr"}

GODAN_A = {"う": "わ", "く": "か", "ぐ": "が", "す": "さ", "つ": "た", "ぬ": "な", "ぶ": "ば", "む": "ま", "る": "ら"}
GODAN_I = {"う": "い", "く": "き", "ぐ": "ぎ", "す": "し", "つ": "ち", "ぬ": "に", "ぶ": "び", "む": "み", "る": "り"}
GODAN_TE = {"う": "って", "く": "いて", "ぐ": "いで", "す": "して", "つ": "って", "ぬ": "んで", "ぶ": "んで", "む": "んで", "る": "って"}
GODAN_TA = {"う": "った", "く": "いた", "ぐ": "いだ", "す": "した", "つ": "った", "ぬ": "んだ", "ぶ": "んだ", "む": "んだ", "る": "った"}
GODAN_LAST = {
    "v5u": "う", "v5u-s": "う", "v5k": "く", "v5k-s": "く", "v5g": "ぐ", "v5s": "す",
    "v5t": "つ", "v5n": "ぬ", "v5b": "ぶ", "v5m": "む", "v5r": "る", "v5aru": "る", "v5r-i": "る",
}
KURU = {"くる": "来る", "きます": "来ます", "こない": "来ない", "きた": "来た", "きて": "来て"}


def is_hira(ch):
    return "\u3040" <= ch <= "\u309f"


def _tags(pos):
    tags = set(pos or [])
    if "v1-s" in tags:
        tags.add("v1")
        tags.discard("v1-s")
    if "v5s" in tags and "vs-c" in tags:
        tags.discard("vs-c")
    return tags


def resolve_kind(vocab_pos, pos_tags):
    """Return a paradigm name, or (None, reason) when the class is not single."""
    tags = _tags(pos_tags)
    if vocab_pos == "suru":
        if tags & {"vs", "vs-i", "vs-s"}:
            return "suru-noun", ""
        return "plain", ""
    if vocab_pos == "i-adj":
        if "adj-ix" in tags:
            return "adj-ix", ""
        if "adj-i" in tags:
            return "i-adj", ""
        return None, "词典第一义不是い形容词，这里不按词尾列变化。"
    if vocab_pos == "na-adj":
        if "adj-na" in tags:
            return "na-adj", ""
        return None, "词典第一义不是な形容词，这里不按词尾列变化。"
    if vocab_pos != "verb":
        return "plain", ""
    found = [name for name in VERB_CLASS if name in tags]
    skipped = [name for name in tags if name in SKIP_VERB or name.startswith("v2") or name.startswith("v4")]
    if len(found) == 1 and not skipped:
        return found[0], ""
    if not found and not skipped and "vs" in tags:
        return "suru-noun", ""
    if skipped and not found:
        return None, "这类变化不固定，这里不列变形。"
    return None, "词典对这个词给出的活用类型不止一种，这里不选一套。"


def apply_stem(word, kana, new_kana):
    """Keep the kanji stem when the new reading still starts with that stem."""
    if not new_kana:
        return None
    shared = 0
    while shared < len(word) and shared < len(kana):
        left = word[-1 - shared]
        right = kana[-1 - shared]
        if left == right and is_hira(left):
            shared += 1
            continue
        break
    if shared == 0:
        if new_kana.startswith(kana):
            return word + new_kana[len(kana):]
        return new_kana
    stem_word = word[:-shared]
    stem_kana = kana[:-shared]
    if new_kana.startswith(stem_kana):
        return stem_word + new_kana[len(stem_kana):]
    return new_kana


def _ruby_item(kind, label, usage, surface, kana, speak=None, note="", sample=None):
    ruby = annotate_surface(surface, kana)
    if "".join(segment.get("t", "") for segment in ruby) != surface:
        return None
    item = {
        "kind": kind,
        "label": label,
        "usage": usage,
        "surface": surface,
        "kana": kana,
        "speak": speak or kana,
        "ruby": ruby,
    }
    if note:
        item["note"] = note
    if sample:
        item["sample"] = sample
    return item


def _sample(prefix, prefix_kana, item, suffix, suffix_kana, zh):
    segments = []
    if prefix:
        segments.extend(annotate_surface(prefix, prefix_kana))
    segments.extend(item["ruby"])
    if suffix:
        segments.extend(annotate_surface(suffix, suffix_kana))
    shown = "".join(segment.get("t", "") for segment in segments)
    if shown != f"{prefix}{item['surface']}{suffix}":
        return None
    return {"ruby": segments, "zh": zh}


def _with_sample(item, prefix, prefix_kana, suffix, suffix_kana, zh):
    if item is None:
        return None
    sample = _sample(prefix, prefix_kana, item, suffix, suffix_kana, zh)
    if sample:
        item["sample"] = sample
    return item


def _kuru_surface(word, kana, new_kana):
    if not kana.endswith("くる") or not new_kana.startswith(kana[:-2]):
        return None
    rest = new_kana[len(kana) - 2:]
    if word.endswith("来る"):
        ending = KURU.get(rest)
        if not ending:
            return None
        return word[:-2] + ending
    if word.endswith("くる"):
        return word[:-2] + rest
    return None


def _writing_items(word):
    items = []
    seen = {word.get("word") or "", word.get("kana") or ""}
    for alt in word.get("kanjiAlt") or []:
        if not alt or alt in seen:
            continue
        seen.add(alt)
        item = _ruby_item("write", "书写", "同一个词的另一种汉字，不是活用", alt, word["kana"])
        if item:
            items.append(item)
    for alt in word.get("kanaAlt") or []:
        if not alt or alt in seen or alt == word.get("kana"):
            continue
        seen.add(alt)
        item = _ruby_item("read", "也读", "同一个词的另一种读法，不是别的词", alt, alt)
        if item:
            items.append(item)
    return items


def _verb_items(kind, word, kana):
    surface = word["word"]
    if kind in GODAN_LAST:
        last = GODAN_LAST[kind]
        if not kana.endswith(last):
            return None
        stem = kana[:-1]
        nai = stem + GODAN_A[last] + "ない"
        masu = stem + GODAN_I[last] + "ます"
        te = stem + GODAN_TE[last]
        ta = stem + GODAN_TA[last]
        nai_note = ""
        masu_note = ""
        te_note = ""
        ta_note = ""
        if kind == "v5k-s":
            te = stem + "って"
            ta = stem + "った"
            te_note = "行く的て形是「って」，不是「いて」。"
            ta_note = "行く的过去是「った」，不是「いた」。"
        elif kind == "v5u-s":
            te = stem + "うて"
            ta = stem + "うた"
            te_note = "这个う动词的て形是「うて」，不是「って」。"
            ta_note = "这个う动词的过去是「うた」，不是「った」。"
        elif kind == "v5aru":
            masu = stem + "います"
            masu_note = "礼貌形是「います」，不是「ります」。"
        elif kind == "v5r-i":
            if kana != "ある":
                return None
            nai = "ない"
            nai_note = "ある的否定是「ない」，不是「あらない」。"
        return [
            ("dict", "原形", "词典里的基本形", kana, "", "", ""),
            ("masu", "礼貌", "对别人说", masu, masu_note, "明日", "あした"),
            ("nai", "否定", "不做、不是", nai, nai_note, "あまり", "あまり"),
            ("ta", "过去", "已经发生", ta, ta_note, "もう", "もう"),
            ("te", "て形", "连接，或后面接请求", te, te_note, "", ""),
        ]
    if kind == "v1":
        if not kana.endswith("る"):
            return None
        stem = kana[:-1]
        return [
            ("dict", "原形", "词典里的基本形", kana, "", "", ""),
            ("masu", "礼貌", "对别人说", stem + "ます", "", "明日", "あした"),
            ("nai", "否定", "不做、不是", stem + "ない", "", "あまり", "あまり"),
            ("ta", "过去", "已经发生", stem + "た", "", "もう", "もう"),
            ("te", "て形", "连接，或后面接请求", stem + "て", "", "", ""),
        ]
    if kind == "vk":
        if not kana.endswith("くる"):
            return None
        prefix = kana[:-2]
        return [
            ("dict", "原形", "词典里的基本形", kana, "", "", ""),
            ("masu", "礼貌", "对别人说", prefix + "きます", "「来」在礼貌形里读 ki。", "明日", "あした"),
            ("nai", "否定", "不来", prefix + "こない", "「来」在否定里读 ko。", "あまり", "あまり"),
            ("ta", "过去", "已经来了", prefix + "きた", "「来」在过去里读 ki。", "もう", "もう"),
            ("te", "て形", "连接，或后面接请求", prefix + "きて", "「来」在て形里读 ki。", "", ""),
        ]
    if kind in {"vs-i", "vs-s"}:
        if not kana.endswith("する") or not surface.endswith("する"):
            return None
        prefix = kana[:-2]
        rows = [
            ("dict", "原形", "词典里的基本形", kana, "", "", ""),
            ("masu", "礼貌", "对别人说", prefix + "します", "", "明日", "あした"),
        ]
        if kind == "vs-i":
            rows.append(("nai", "否定", "不做", prefix + "しない", "", "あまり", "あまり"))
        rows.extend([
            ("ta", "过去", "已经发生", prefix + "した", "", "もう", "もう"),
            ("te", "て形", "连接，或后面接请求", prefix + "して", "", "", ""),
        ])
        return rows
    return None


def _adjective_rows(kind, word, kana):
    if kind == "adj-ix":
        if kana.endswith("いい"):
            kana_stem = kana[:-2] + "よ"
        elif kana.endswith("よい"):
            kana_stem = kana[:-1]
        else:
            return None
        if word.endswith("いい"):
            surf_stem = word[:-2]
        elif word.endswith("よい"):
            surf_stem = word[:-1]
        elif word.endswith("良い") or word.endswith("好い"):
            surf_stem = word[:-1]
        else:
            return None
        note = "「いい」的否定、过去和连接用「よ」，不是在「い」后面直接加。"
        return [
            ("dict", "原形", "词典里的基本形", word, kana, ""),
            ("nai", "否定", "不太这样", surf_stem + "よくない", kana_stem + "くない", note),
            ("past", "过去", "以前是这样", surf_stem + "よかった", kana_stem + "かった", note),
            ("te", "连接", "这样，然后接下一个", surf_stem + "よくて", kana_stem + "くて", note),
        ]
    if kind == "i-adj":
        if not kana.endswith("い") or not word.endswith("い"):
            return None
        return [
            ("dict", "原形", "词典里的基本形", word, kana, ""),
            ("nai", "否定", "不太这样", apply_stem(word, kana, kana[:-1] + "くない"), kana[:-1] + "くない", ""),
            ("past", "过去", "以前是这样", apply_stem(word, kana, kana[:-1] + "かった"), kana[:-1] + "かった", ""),
            ("te", "连接", "这样，然后接下一个", apply_stem(word, kana, kana[:-1] + "くて"), kana[:-1] + "くて", ""),
        ]
    if kind == "na-adj":
        return [
            ("dict", "原形", "词典里的基本形", word, kana, ""),
            ("ren", "连体", "后面接名词时加な", apply_stem(word, kana, kana + "な"), kana + "な", ""),
            ("nai", "否定", "口语里说「じゃない」", apply_stem(word, kana, kana + "じゃない"), kana + "じゃない", ""),
            ("past", "过去", "以前是这样", apply_stem(word, kana, kana + "だった"), kana + "だった", ""),
            ("te", "连接", "这样，然后接下一个", apply_stem(word, kana, kana + "で"), kana + "で", ""),
        ]
    return None


def build_pack(word, pos_tags):
    """Forms for one stored entry. None when there is nothing reliable to show."""
    kind, reason = resolve_kind(word.get("pos") or "", pos_tags)
    items = []
    note = ""
    kana = word.get("kana") or ""
    surface = word.get("word") or ""
    if kind in VERB_CLASS:
        rows = _verb_items(kind, word, kana)
        if rows is None:
            note = "读音和词典标的活用类型对不上，这里不猜。"
        else:
            if kind == "vs-s":
                note = "这种「する」的否定有「さない」和「しない」两种，这里不替你选。"
            for key, label, usage, new_kana, form_note, prefix, prefix_kana in rows:
                if kind == "vk":
                    written = _kuru_surface(surface, kana, new_kana)
                elif key == "dict":
                    written = surface
                elif kind == "v5r-i" and key == "nai":
                    written = "ない"
                else:
                    written = apply_stem(surface, kana, new_kana)
                if not written:
                    note = "有的形式对不上汉字，这里整组不列。"
                    items = []
                    break
                speak = word.get("speak") if key == "dict" and word.get("speak") else new_kana
                item = _ruby_item(key, label, usage, written, new_kana, speak, form_note)
                if item is None:
                    note = "有的形式对不上读音，这里整组不列。"
                    items = []
                    break
                if key == "masu":
                    item = _with_sample(item, prefix, prefix_kana, "", "", "明天这么说。")
                elif key == "nai":
                    item = _with_sample(item, prefix, prefix_kana, "", "", "不太这样。")
                elif key == "ta":
                    item = _with_sample(item, prefix, prefix_kana, "", "", "已经这样了。")
                elif key == "te":
                    item = _with_sample(item, "", "", "から", "から", "这样之后。")
                items.append(item)
    elif kind in {"adj-ix", "i-adj", "na-adj"}:
        rows = _adjective_rows(kind, surface, kana)
        if rows is None:
            note = "读音和词典标的形容词类型对不上，这里不猜。"
        else:
            for key, label, usage, written, new_kana, form_note in rows:
                if not written:
                    note = "有的形式对不上汉字，这里整组不列。"
                    items = []
                    break
                speak = word.get("speak") if key == "dict" and word.get("speak") else new_kana
                item = _ruby_item(key, label, usage, written, new_kana, speak, form_note)
                if item is None:
                    note = "有的形式对不上读音，这里整组不列。"
                    items = []
                    break
                if key == "nai":
                    item = _with_sample(item, "あまり", "あまり", "", "", "不太这样。")
                elif key == "past":
                    item = _with_sample(item, "昨日", "きのう", "", "", "昨天是这样。")
                elif key == "te":
                    item = _with_sample(item, "", "", "、それから", "、それから", "这样，然后。")
                elif key == "ren":
                    item = _with_sample(item, "", "", "人", "ひと", "修饰后面的人。")
                items.append(item)
    elif kind == "suru-noun":
        if kana and surface and not surface.endswith("する") and not kana.endswith("する"):
            written = apply_stem(surface, kana, kana + "する")
            item = _ruby_item("suru", "搭配", "后面加「する」就能当动词说", written, kana + "する")
            item = _with_sample(item, "毎日", "まいにち", "", "", "每天这么做。")
            if item:
                items.append(item)
    elif kind is None:
        note = reason
    items.extend(_writing_items(word))
    if not items and not note:
        return None
    pack = {"items": items}
    if note:
        pack["note"] = note
    return pack
