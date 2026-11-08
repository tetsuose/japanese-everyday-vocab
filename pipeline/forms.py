"""Common spoken forms for one vocabulary entry.

The conjugation class comes from the JMdict part of speech passed in by the
caller. Endings are only a check: if the reading does not match that class,
the paradigm is left out. Homophones stay on their own entries. This module
does not merge, rank, or rewrite the word list.
"""

from form_examples import CHECKED
from readings import annotate_japanese, annotate_surface, _attach_roma, _bridge_sokuon_segments, form_lexicon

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
    return None, "词典里这个词的变化方式不止一种，这里先不选。"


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


# These notes keep ある / 居る / 要る / 射る / 会う / 合う apart.
# Their sentences live in form_examples.py, not in one shared template.
SENSE_FORMS = {
    "j1296400": {
        "dict": {"usage": "五段。东西、植物、事情的「有、在」"},
        "masu": {"usage": "开口说あります。东西、事情的「有、在」，不是居る。"},
        "te": {
            "usage": "东西或事情已经有了，再连接后面",
            "note": "ある是五段，て形あって。说的是事物已经存在。人在场用居る的いて。会う、合う写成会って、合って，读音也像あって，但是见面和合适。",
        },
    },
    "j1577980": {
        "dict": {"usage": "一段「居る」。人、动物在场"},
        "masu": {"usage": "开口说います。人、动物在场，不是ある，也不是射る。"},
        "te": {
            "usage": "这个人或动物已经在，再连接后面",
            "note": "居る是一段，て形いて。东西用ある的あって。射る的て形也读いて，但那是射箭，写在另一张卡上。",
        },
    },
    "j1546640": {
        "dict": {"usage": "五段。需要。不是居る"},
        "masu": {"usage": "开口说要ります。意思是需要，不是居る的います。"},
        "te": {
            "usage": "表示需要，再连接后面的结果",
            "note": "要る是五段，て形要って，读いって。不是居る的いて。",
        },
    },
    "j1322180": {
        "dict": {"usage": "一段。射箭。不是居る"},
        "masu": {"usage": "开口说射ます。对象是箭或飞镖，不是居る。"},
        "te": {
            "usage": "射完箭或飞镖之后",
            "note": "射る是一段，て形射て，读いて。和居る的いて同音，但这句的对象是靶。",
        },
    },
    "j1198180": {
        "dict": {"usage": "五段。和人见面"},
        "masu": {"usage": "开口说会います。见面。合适是合います，东西「有」是あります。"},
        "te": {
            "usage": "见完面之后再连接",
            "note": "会う是五段，会って读あって。合って也读あって，但是合适。ある的あって没有「会」。",
        },
    },
    "j1256520": {
        "nai": {
            "usage": "这个「ない」是固定说法，表示有可能发生，不是「不难」。",
            "note": "兼ねない和「难以」的否定不是一回事。言い兼ねない是「有可能说」。",
        },
    },
    "j1284430": {
        "dict": {"usage": "五段。合适、一致。不是见面"},
        "masu": {"usage": "开口说合います。尺寸或意见对得上，不是见面。"},
        "te": {
            "usage": "尺寸或意见对上之后再连接",
            "note": "合う是五段，合って读あって。见面要写会う。ある的あって是东西有了。",
        },
    },
}


def _reread(text):
    """Annotate a leftover piece MeCab had glued to the form."""
    if not text:
        return []
    segments, _roma, gaps = annotate_japanese(text, form_lexicon())
    if gaps or "".join(segment.get("t", "") for segment in segments) != text:
        return [{"t": text}]
    return segments


def _sentence_sample(item, sentence, zh):
    """Read the whole sentence, then keep this form's own ruby in one piece."""
    if item is None:
        return None
    segments, _roma, gaps = annotate_japanese(sentence, form_lexicon())
    if gaps or "".join(segment.get("t", "") for segment in segments) != sentence:
        return item
    surface = item["surface"]
    boundaries = {0}
    cursor = 0
    for segment in segments:
        cursor += len(segment.get("t") or "")
        boundaries.add(cursor)
    start = -1
    partial = -1
    search = 0
    while True:
        found = sentence.find(surface, search)
        if found < 0:
            break
        end_at = found + len(surface)
        if found in boundaries and end_at in boundaries:
            start = found
            break
        if partial < 0 and found in boundaries:
            partial = found
        search = found + 1
    if start < 0:
        start = partial if partial >= 0 else sentence.find(surface)
    if start < 0:
        return item
    end = start + len(surface)
    cursor = 0
    merged = []
    replaced = False
    for segment in segments:
        text = segment.get("t", "")
        seg_end = cursor + len(text)
        if seg_end <= start or cursor >= end:
            merged.append(segment)
        elif not replaced:
            if cursor == start and seg_end == end:
                merged.extend(item["ruby"])
            else:
                # The form can share a token with the kana before it, or run into the next token.
                if start > cursor:
                    merged.extend(_reread(text[: start - cursor]))
                merged.extend(item["ruby"])
                if seg_end > end:
                    merged.extend(_reread(text[end - cursor:]))
            replaced = True
        elif cursor < end < seg_end:
            # えあ + の became あの. Keep the kana that sits past the form.
            merged.extend(_reread(text[end - cursor:]))
        cursor = seg_end
    if not replaced:
        return item
    merged = _attach_roma(_bridge_sokuon_segments(merged))
    if "".join(segment.get("t", "") for segment in merged) != sentence:
        return item
    item["sample"] = {"ruby": merged, "zh": zh}
    return item


def _apply_sense(item, word, key):
    sense = SENSE_FORMS.get(word.get("id") or "", {}).get(key)
    if not item or not sense:
        return item
    if sense.get("usage"):
        item["usage"] = sense["usage"]
    if sense.get("note"):
        item["note"] = sense["note"]
    return item


_PUNCT = "。！？!?…"
_PARTICLES = ("から", "まで", "より", "って", "は", "が", "を", "に", "で", "へ", "と", "も", "や", "の", "ね", "よ", "か", "、")


def _is_kanji(ch):
    return "\u4e00" <= ch <= "\u9fff"


def _split_punct(sentence):
    end = len(sentence)
    while end and sentence[end - 1] in _PUNCT:
        end -= 1
    return sentence[:end], sentence[end:] or "。"


def _boundary_ok(prefix):
    if not prefix:
        return True
    if prefix[-1] in "、。 「」『』（）()　 ":
        return True
    return any(prefix.endswith(particle) for particle in _PARTICLES)


def _can_cut(prefix, plain):
    if plain == "" or prefix is None:
        return False
    if not prefix:
        return True
    if _is_kanji(plain[0]):
        return not _is_kanji(prefix[-1])
    return _boundary_ok(prefix)


def _polite_sentence(example, plain, polite):
    """Reuse the card's sentence only when its predicate is exactly this word."""
    sentence = (example or {}).get("ja") or ""
    chinese = (example or {}).get("zh") or ""
    if not sentence or not plain or not polite or not chinese:
        return None
    body, punct = _split_punct(sentence)
    for tail in ("ね", "よ", ""):
        if body.endswith(polite + tail):
            return sentence, chinese
    if body.endswith(plain) and _can_cut(body[:-len(plain)], plain):
        return body[:-len(plain)] + polite + punct, chinese
    for source, target in (("だね", "ですね"), ("だよ", "ですよ"), ("だ", "です")):
        ending = plain + source
        if body.endswith(ending) and polite.endswith("です") and _can_cut(body[:-len(ending)], plain):
            return body[:-len(source)] + target + punct, chinese
    if body.endswith(plain + "ね") and polite.endswith("です") and _can_cut(body[:-len(plain) - 1], plain):
        return body[:-len(plain) - 1] + polite + "ね" + punct, chinese
    return None


def _sample_aligned(segments, sentence, surface):
    if "".join(segment.get("t", "") for segment in segments) != sentence:
        return False
    if surface not in sentence:
        return False
    for segment in segments:
        text = segment.get("t") or ""
        if any(_is_kanji(ch) for ch in text) and not segment.get("r"):
            return False
        kana = any("\u3040" <= ch <= "\u30ff" or "\u30a0" <= ch <= "\u30ff" for ch in text)
        if kana and not segment.get("roma"):
            return False
    return True


def _finish_sample(item, sentence, zh, source):
    if item is None or not sentence or not zh:
        return item
    item = _sentence_sample(item, sentence, zh)
    sample = item.get("sample") if item else None
    if not sample or not _sample_aligned(sample.get("ruby") or [], sentence, item["surface"]):
        if item and "sample" in item:
            item.pop("sample", None)
        return item
    sample["source"] = source
    sample["speak"] = sentence
    return item


def _attach_examples(item, word, key, plain=None):
    if item is None:
        return None
    checked = CHECKED.get(word.get("id") or "", {}).get(key)
    if checked:
        return _finish_sample(item, checked[0], checked[1], "checked")
    if key in {"masu", "polite"}:
        pair = _polite_sentence(word.get("example") or {}, plain if plain is not None else (word.get("word") or ""), item["surface"])
        if pair:
            return _finish_sample(item, pair[0], pair[1], "predicate")
    if key == "dict":
        example = word.get("example") or {}
        sentence = example.get("ja") or ""
        chinese = example.get("zh") or ""
        body, _punct = _split_punct(sentence)
        dictionary = word.get("word") or ""
        if dictionary and body.endswith(dictionary) and _can_cut(body[:-len(dictionary)], dictionary):
            return _finish_sample(item, sentence, chinese, "dictionary")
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
        item = _ruby_item("write", "书写", "同一个词的另一种写法，读音和意思不变", alt, word["kana"])
        if item:
            items.append(item)
    for alt in word.get("kanaAlt") or []:
        if not alt or alt in seen or alt == word.get("kana"):
            continue
        seen.add(alt)
        item = _ruby_item("read", "也读", "同一个词，也可以这样读。意思不变，读音不同", alt, alt)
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
            ("masu", "礼貌", "开口先说这个", masu, masu_note, "", ""),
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
            ("masu", "礼貌", "开口先说这个", stem + "ます", "", "", ""),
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
            ("masu", "礼貌", "开口先说这个", prefix + "きます", "「来」在礼貌形里读 ki。", "", ""),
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
            ("masu", "礼貌", "开口先说这个", prefix + "します", "", "", ""),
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
            ("polite", "礼貌", "开口加です，不加ます", word + "です", kana + "です", ""),
            ("dict", "原形", "词典里的基本形", word, kana, ""),
            ("nai", "否定", "否定用よくない", surf_stem + "よくない", kana_stem + "くない", note),
            ("past", "过去", "过去用よかった", surf_stem + "よかった", kana_stem + "かった", note),
            ("te", "连接", "连接后面用よくて", surf_stem + "よくて", kana_stem + "くて", note),
        ]
    if kind == "i-adj":
        if not kana.endswith("い") or not word.endswith("い"):
            return None
        return [
            ("polite", "礼貌", "开口加です，不加ます", word + "です", kana + "です", ""),
            ("dict", "原形", "词典里的基本形", word, kana, ""),
            ("nai", "否定", "否定用くない", apply_stem(word, kana, kana[:-1] + "くない"), kana[:-1] + "くない", ""),
            ("past", "过去", "过去用かった", apply_stem(word, kana, kana[:-1] + "かった"), kana[:-1] + "かった", ""),
            ("te", "连接", "连接后面用くて", apply_stem(word, kana, kana[:-1] + "くて"), kana[:-1] + "くて", ""),
        ]
    if kind == "na-adj":
        return [
            ("polite", "礼貌", "开口加です，不加ます", word + "です", kana + "です", ""),
            ("dict", "原形", "词典里的基本形", word, kana, ""),
            ("ren", "接名词", "后面接名词的时候用这个", apply_stem(word, kana, kana + "な"), kana + "な", ""),
            ("nai", "否定", "口语里说「じゃない」", apply_stem(word, kana, kana + "じゃない"), kana + "じゃない", ""),
            ("past", "过去", "过去用だった", apply_stem(word, kana, kana + "だった"), kana + "だった", ""),
            ("te", "连接", "连接后面用で", apply_stem(word, kana, kana + "で"), kana + "で", ""),
        ]
    return None


# JMdict can mark vs on a sense this card does not teach as a verb.
# These rows replace します / する. An empty row list leaves only the note.
SENSE_NOT_SURU = {
    "j1230040": {
        "note": "这个意思是「究極の」。词典第一义也标了サ変，但没有自然的「究極する」，所以不列「します」。",
        "rows": [
            ("ren", "接名词", "后面接名词时用「の」。", "究極の", "きゅうきょくの"),
        ],
    },
    "j1135430": {
        "note": "这张卡的意思是显示器这个物件。监视的「モニターする」是另一个用法，这里不列「します」。",
        "rows": [],
    },
    "j1075820": {
        "note": "这张卡的意思是回合。转身的「ターンする」是另一个用法，这里不列「します」。",
        "rows": [],
    },
    "j1403080": {
        "note": "这张卡是骚动这件事。日常说「騒動が起きる」，也说「小さな騒動」。不把「騒動する」当常用开口。",
        "rows": [],
    },
    "j1478520": {
        "note": "日常说「判決を言い渡す」，也可以说「判決が出る」。不把「判決する」当常用开口。",
        "rows": [],
    },
    "j1396530": {
        "note": "日常说「措置を取る」，也可以说「措置を講じる」。法律文里偶见「措置する」，这里不列开口的「します」。",
        "rows": [],
    },
    "j1220450": {
        "note": "这个意思用「既存の」。几乎不说「既存する」，所以不列「します」。",
        "rows": [
            ("ren", "接名词", "后面接名词时用「の」。", "既存の", "きそんの"),
        ],
    },
    "j1406710": {
        "note": "日常说「損害が出る」，也可以说「損害を受ける」。不把「損害する」当这张卡的常用开口。",
        "rows": [],
    },
    "j1481090": {
        "note": "这张卡是叛乱这件事。日常说「反乱が起きる」，也可以说「反乱を起こす」。不把「反乱する」当常用开口。",
        "rows": [],
    },
    "j1198430": {
        "note": "这张卡是会计这份工作，例句是「会計の仕事」。结账、做账说「会計する」，那是同一个词的另一个意思，所以这里不把结账的「します」当成这个意思的开口。",
        "rows": [],
    },
    "j1238090": {
        "note": "日常说「脅威になる」，也可以说「脅威を与える」。不说「脅威する」。",
        "rows": [],
    },
    "j1333600": {
        "note": "日常说「集会を開く」，也可以说「集会が開かれる」。不把「集会する」当常用开口。",
        "rows": [],
    },
    "j1547350": {
        "note": "日常说「欲求がある」，也可以说「欲求が強い」。心理学术语里偶见「欲求する」，这里不列「します」。",
        "rows": [],
    },
    "j1350990": {
        "note": "这张卡是照明这个设备。日常说「照明を落とす」，也可以说「照明をつける」。不说「照明する」。",
        "rows": [],
    },
    "j1259890": {
        "note": "开口用动词「見直す」。这张卡是「重新审视」这个名词，不列「見直しする」。",
        "rows": [],
    },
    "j1061100": {
        "note": "这张卡是班次。换挡或改变的「シフトする」是另一个用法，这里不列「します」。",
        "rows": [],
    },
    "j1317860": {
        "note": "日常说「自主的に」。不说「自主する」。",
        "rows": [],
    },
    "j1187740": {
        "note": "这张卡是假设。开口用「仮想の」，不说「仮想する」。",
        "rows": [
            ("ren", "接名词", "后面接名词时用「の」。", "仮想の", "かそうの"),
        ],
    },
    "j1262950": {
        "note": "这张卡是幻想。开口用「幻想の」，不说「幻想する」。",
        "rows": [
            ("ren", "接名词", "后面接名词时用「の」。", "幻想の", "げんそうの"),
        ],
    },
    "j1296560": {
        "note": "这张卡是「在日」这个说法，后面接「の」。没有「在日する」。",
        "rows": [
            ("ren", "接名词", "后面接名词时用「の」。", "在日の", "ざいにちの"),
        ],
    },
    "j1116720": {
        "note": "这张卡是媒体、记者团。熨烫、按压的「プレスする」是另一个用法，这里不列「します」。",
        "rows": [],
    },
    "j1600460": {
        "note": "开口用动词「乗り換える」。不把「乗り換えする」当常用形。另一种写法仍列在下面。",
        "rows": [],
    },
    "j1598240": {
        "note": "这张卡是津贴，例句是通勤的「手当」。处理伤口的「手当する」是另一个意思，所以这里不列那个「します」。",
        "rows": [],
    },
    "j1081990": {
        "note": "这张卡是显示屏这个物件。把画面或商品展示出来的「ディスプレイする」是另一个用法，这里不列「します」。",
        "rows": [],
    },
    "j1257990": {
        "note": "这张卡是检定考试，例句是「来月、漢字の検定を受ける」。词典第一义是官方检定、检验，那个意思才说「検定する」。考试这个意思不列「します」。",
        "rows": [],
    },
    "j1410610": {
        "note": "这张卡是工作待遇，例句是「待遇のいい職場」。词典里接待、对待人的意思也可以标サ変，「客を待遇する」是那个意思。这里不把接待的「します」当成工作待遇的开口，改列「待遇の」。",
        "rows": [
            ("ren", "接名词", "后面接名词时用「の」。", "待遇の", "たいぐうの"),
        ],
    },
    "j1146920": {
        "note": "这张卡是游戏里的角色，例句是「自分のロールを選ぶ」。词典这一条的意思是卷起来、滚动，「ロールする」是那个意思。角色这个意思不列「します」。",
        "rows": [],
    },
    "j1228690": {
        "note": "这张卡是快车，例句是「次の急行に乗る」。词典第一义是赶路，那个意思才说「急行する」。快车这个意思不列「します」。",
        "rows": [],
    },
    "j1200840": {
        "note": "这张卡是检票口，例句是「改札を出るとすぐ右だ」。检票这个动作才说「改札する」。检票口不列「します」。",
        "rows": [],
    },
    "j1480310": {
        "note": "这张卡是投稿引起的反应，例句是「投稿の反響が大きかった」。词典第一义是回声，那个意思才说「反響する」。反应这个意思不列「します」。",
        "rows": [],
    },
    "j1059680": {
        "note": "这张卡是面部护罩这个物件，例句是「顔のシールドを下ろした」。挡住某物的「シールドする」不是这句教的开口，这里不列「します」。",
        "rows": [],
    },
    "j1361820": {
        "note": "这张卡是新婚，例句是「新婚の二人」。日常说「新婚の」。词典也标了サ変，但几乎不说「新婚する」，所以不列「します」，改列「新婚の」。",
        "rows": [
            ("ren", "接名词", "后面接名词时用「の」。", "新婚の", "しんこんの"),
        ],
    },
    "j1593680": {
        "note": "「先駆けする」很少当作普通开口。日常说「この分野の先駆けです」。这里列这个说法，不列「します」。",
        "rows": [
            ("polite", "礼貌", "开口说「先駆けです」。不说「先駆けします」。", "先駆けです", "さきがけです"),
        ],
    },
}


# Not an independent verb. The polite row is a complete expression, not stem+ます.
EXPRESSION_FORMS = {
    "j1605840": {
        "note": "「ようだ」是好像，也可以说做法。「ようです」是礼貌说法。这不是动词，不加ます，不说「よいます」。",
        "rows": [
            ("polite", "礼貌", "开口说「ようです」。不是「よいます」。", "ようです", "ようです"),
            ("dict", "普通", "「ようだ」。不是动词的原形。", "ようだ", "ようだ"),
        ],
    },
}


# Same sense as the card, but the する verb is written, official, or less casual
# than another everyday wording. The rows stay. The note says which wording.
SURU_REGISTER = {
    "j1386430": "这张卡的例句是寺院里的讲道，所以这句用讲道。「説教する」也可以是责备人，那是同一个词的另一个用法。",
    "j1605990": "日常更多说动词「呼び出す」，或说「呼び出しがかかる」。「呼び出しする」仍是这个传唤，所以这里照列。",
    "j1490020": "「評議する」是委员会或法庭的正式说法。日常也说「評議をする」。意思相同，所以仍列「します」。",
    "j1285060": "「合戦する」多见于历史叙述，偏书面。日常讲这件事常说「合戦が起こる」，也可以说「合戦をする」。这里仍列「します」，因为说的就是交战。",
    "j1371080": "「推移する」多用于报告和图表。日常讲变化常说「変わる」。意思相同，所以仍列「します」。",
    "j1310060": "「指令する」是公文或军队的说法。日常也说「指令を出す」。意思相同，所以仍列「します」。",
    "j1505060": "「紛争する」见于新闻。日常讲这件事多说「紛争が起きる」。意思相同，所以仍列「します」。",
    "j1207130": "「学問する」偏书面。日常多说「学問をする」。意思相同，所以仍列「します」。",
    "j1542190": "「遊戯する」偏书面。小孩日常说「遊ぶ」。意思相同，所以仍列「します」。",
    "j1309110": "「志向する」偏书面。日常也说「志向がある」。意思相同，所以仍列「します」。",
    "j1433270": "「通称する」偏书面。日常说「通称で呼ぶ」。意思相同，所以仍列「します」。",
    "j1440640": "「展望する」偏书面。日常说「景色を見る」，也说「展望がいい」。这句是从山上望出去，所以仍列「します」。",
    "j1481460": "「汎用する」很少开口。日常说「汎用の」。词典把这个意思标成サ変，所以仍列「します」，更常说的是「の」。",
    "j2841455": "「住居する」偏书面。日常说「住む」。意思相同，所以仍列「します」。",
    "j1269290": "「娯楽する」很少当作普通开口。日常说「娯楽がある」。词典把这个意思标成サ変，所以仍列「します」。",
    "j1580050": "「出生する」多用于记录。日常说「生まれる」。意思相同，所以仍列「します」。",
    "j1512410": "「便りする」偏旧、偏书面。日常说「便りを出す」。意思相同，所以仍列「します」。",
    "j1212950": "「歓喜する」偏书面。日常说「大喜びする」。意思相同，所以仍列「します」。",
    "j1477520": "「発祥する」偏书面。日常说「発祥の地」。意思相同，所以仍列「します」。",
    "j1266510": "「呼称する」偏书面。日常说「呼ぶ」。意思相同，所以仍列「します」。",
    "j1565500": "「嗜好する」偏书面。日常说「好き」。意思相同，所以仍列「します」。",
    "j1289650": "「婚姻する」是登记时的说法。日常说「結婚する」。这张卡的例句是交婚姻登记，所以仍列「します」。",
    "j1366140": "「進捗する」多用于工作报告。日常说「進む」。意思相同，所以仍列「します」。",
    "j1455100": "「特製する」少说。日常说「特製の」。词典里造这个东西的动词仍是这个意思，所以仍列「します」。",
    "j1328870": "「種別する」少说。日常说「種類に分ける」。这张卡的例句是垃圾的类别，动词是把垃圾分类，所以仍列「します」。",
    "j1343210": "「所在する」偏书面。日常说「ある」。意思是位于某处，所以仍列「します」。",
    "j1586450": "日常更多说「あだ名をつける」。「あだ名する」仍是起外号，所以仍列「します」。",
    "j1193320": "「歌唱する」偏书面。日常说「歌う」。意思相同，所以仍列「します」。",
    "j1237080": "这张卡的例句是「失敗がいい教訓になった」，名词是得到的教训。「教訓する」是用话教训人，偏书面。意思相关，所以仍列「します」。",
    "j1257280": "「嫌悪する」偏书面。日常说「嫌う」。意思相同，所以仍列「します」。",
    "j1449900": "「到来する」偏书面。日常说「来る」。意思相同，所以仍列「します」。",
    "j1159130": "「遺言する」偏书面。日常说「遺言を書く」。意思相同，所以仍列「します」。",
    "j1111060": "这张卡的例句是航班延误。「フライトする」是飞往某处。意思相关，所以仍列「します」。",
    "j1036560": "这张卡的例句是急弯这个地方。「カーブする」是道路转弯。意思相关，所以仍列「します」。",
    "j1061930": "这张卡的例句是洗发水这个东西。「シャンプーする」是用洗发水洗头。意思相关，所以仍列「します」。",
    "j1084540": "这张卡的例句是吐司这种食物。「トーストする」是把面包烤成吐司。意思相关，所以仍列「します」。",
}


def build_pack(word, pos_tags):
    """Forms for one stored entry. None when there is nothing reliable to show."""
    kind, reason = resolve_kind(word.get("pos") or "", pos_tags)
    items = []
    note = ""
    kana = word.get("kana") or ""
    surface = word.get("word") or ""
    if word.get("id") in EXPRESSION_FORMS:
        spec = EXPRESSION_FORMS[word["id"]]
        note = spec["note"]
        for key, label, usage, written, new_kana in spec["rows"]:
            item = _ruby_item(key, label, usage, written, new_kana)
            if not item:
                continue
            if key in {"masu", "polite"}:
                item["primary"] = True
            item = _attach_examples(item, word, key)
            items.append(item)
    elif kind in VERB_CLASS:
        rows = _verb_items(kind, word, kana)
        if rows is None:
            note = "读音和词典标的变化方式对不上，这里不猜。"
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
                item = _apply_sense(item, word, key)
                if key in {"masu", "polite"}:
                    item["primary"] = True
                item = _attach_examples(item, word, key)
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
                if item is None and key == "polite":
                    continue
                if item is None:
                    note = "有的形式对不上读音，这里整组不列。"
                    items = []
                    break
                if key in {"masu", "polite"}:
                    item["primary"] = True
                item = _attach_examples(item, word, key)
                items.append(item)
    elif kind == "suru-noun" and word.get("id") in SENSE_NOT_SURU:
        # The stored sense is not the する verb, even when JMdict also marks vs.
        spec = SENSE_NOT_SURU[word["id"]]
        note = spec["note"]
        for key, label, usage, written, new_kana in spec["rows"]:
            item = _ruby_item(key, label, usage, written, new_kana)
            if item:
                items.append(item)
    elif kind == "suru-noun":
        if kana and surface and not surface.endswith("する") and not kana.endswith("する"):
            polite_written = apply_stem(surface, kana, kana + "します")
            plain_written = apply_stem(surface, kana, kana + "する")
            polite = _ruby_item("polite", "礼貌", "开口说「します」。不是在名词后面加ます。", polite_written, kana + "します")
            plain = _ruby_item("suru", "普通形", "同一个搭配的普通体", plain_written, kana + "する")
            if polite:
                polite["primary"] = True
                polite = _attach_examples(polite, word, "polite", plain_written)
                items.append(polite)
            if plain:
                plain = _attach_examples(plain, word, "suru", plain_written)
                items.append(plain)
        if word.get("id") in SURU_REGISTER:
            note = SURU_REGISTER[word["id"]]
    elif kind == "plain" and (word.get("pos") or "") == "n":
        polite = _ruby_item("polite", "礼貌", "判断句说「です」，不加ます", surface + "です", kana + "です")
        polite = _attach_examples(polite, word, "polite")
        if polite and polite.get("sample"):
            polite["primary"] = True
            items.append(polite)
    elif kind is None:
        note = reason
    items.extend(_writing_items(word))
    items.sort(key=lambda item: {"polite": 0, "masu": 0, "dict": 1, "suru": 2, "nai": 3, "ren": 4, "ta": 5, "past": 5, "te": 6, "write": 7, "read": 8}.get(item["kind"], 9))
    if not items and not note:
        return None
    pack = {"items": items}
    if note:
        pack["note"] = note
    return pack
