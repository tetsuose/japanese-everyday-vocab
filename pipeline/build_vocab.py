#!/usr/bin/env python3
"""Build the 生活日语 word list.

Frequency
    Tokens and probabilities come from wordfreq (Robyn Speer, CC BY-SA 4.0),
    Japanese list, which mixes Wikipedia, OPUS OpenSubtitles 2018, web text,
    Twitter, and Reddit with the "figure skating" robust average.
    Each token is re-analyzed with MeCab + IPAdic (the same dictionary family
    wordfreq uses) to a dictionary form (原形) and reading (読み).
    Probabilities of surfaces that share a dictionary form are summed.
    A few high-frequency surfaces that MeCab misreads in isolation
    (いる, くる, たち, …) are mapped with an explicit table in this file.

Dictionary
    Headwords, readings, part of speech, antonyms, and loanword sources come
    from JMdict (EDRDG, CC BY-SA 4.0) via the jmdict-simplified JSON.
    Only entries JMdict marks as common are kept, so a segmentation accident
    cannot promote an obscure headword. Rank itself is the frequency score,
    not the JMdict priority tag.

語種
    On/kun readings come from KANJIDIC2 (CC BY-SA 4.0). Compounds are
    segmented against those readings. Irregular compounds (熟字訓, 仕事, …)
    are listed in FORCE_GOSHU.

Chinese glosses and example sentences are original teaching text
(pipeline/overrides.json and pipeline/glosses/*.jsonl), not copied from a
copyrighted dictionary.

The published lists are cutoffs of this ranking, not invented word lists:
    生活核心 = ranks 1..3000
    生活扩展 = ranks 1..8000
If fewer than 8000 lemmas survive the filters, the file records the real size
and does not invent headwords to fill the gap.
"""

from __future__ import annotations

import json
import math
import sys
import zipfile
from collections import defaultdict
from pathlib import Path
from urllib.request import urlretrieve

import MeCab
import ipadic
import pykakasi
from wordfreq import get_frequency_dict

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "pipeline" / "cache"
GLOSS_DIR = ROOT / "pipeline" / "glosses"
OUT_PATH = ROOT / "web" / "data" / "vocab.json"

JMDICT_URL = (
    "https://github.com/scriptin/jmdict-simplified/releases/download/"
    "3.6.2%2B20261102210542/jmdict-eng-3.6.2%2B20261102210542.json.zip"
)
KANJI_URL = (
    "https://github.com/scriptin/jmdict-simplified/releases/download/"
    "3.6.2%2B20261102210542/kanjidic2-en-3.6.2%2B20261102210542.json.zip"
)
JMDICT_NAME = "jmdict-eng-3.6.2+20261102210542"
KANJI_NAME = "kanjidic2-en-3.6.2+20261102210542"

CORE_N = 3000
EXT_N = 8000

# Isolated surfaces whose most likely MeCab reading is the wrong everyday word.
# lemma, reading, pos1, pos2, pos3, preferred JMdict id
SURFACE_FIX = {
    "たち": ("達", "たち", "名詞", "接尾", "一般", "1416220"),
    "くる": ("来る", "くる", "動詞", "自立", "*", "1547720"),
    "いる": ("居る", "いる", "動詞", "自立", "*", "1577980"),
    "ある": ("有る", "ある", "動詞", "自立", "*", "1296400"),
    "する": ("する", "する", "動詞", "自立", "*", "1157170"),
    "なる": ("成る", "なる", "動詞", "自立", "*", "1375610"),
    "いく": ("行く", "いく", "動詞", "自立", "*", "1578850"),
    "よう": ("様", "よう", "名詞", "非自立", "一般", "1605840"),
    "ください": ("ください", "ください", "動詞", "自立", "*", "1184270"),
    "下さい": ("ください", "ください", "動詞", "自立", "*", "1184270"),
    "あの": ("あの", "あの", "連体詞", "*", "*", "1000420"),
    "嫌い": ("嫌い", "きらい", "名詞", "形容動詞語幹", "*", "1257240"),
    "きらい": ("嫌い", "きらい", "名詞", "形容動詞語幹", "*", "1257240"),
    "たい": ("たい", "たい", "形容詞", "自立", "*", "2017560"),
    "てる": ("てる", "てる", "動詞", "自立", "*", "2831062"),
    "かも": ("かも", "かも", "副詞", "一般", "*", "2143350"),
    # MeCab's reading of ホット normalizes to ほっと and would otherwise
    # land on the adverb 「ほっと」 (relieved), not the loanword.
    "ホット": ("ホット", "ホット", "名詞", "一般", "*", "1122440"),
    # Two common entries share these katakana. The everyday spoken ones are
    # janken/worthless パー and the railway timetable ダイヤ, not golf par / diamond.
    "パー": ("パー", "パー", "名詞", "一般", "*", "2397590"),
    "ダイヤ": ("ダイヤ", "ダイヤ", "名詞", "一般", "*", "2855660"),
    # ガム on the Guam entry is an uncommon reading. The spoken word is chewing gum.
    "ガム": ("ガム", "ガム", "名詞", "一般", "*", "1040350"),
    # The only common entries are a medical fracture and the conjunction "and".
    # Everyday リス is the squirrel; everyday エンド is the noun "end".
    "リス": ("リス", "リス", "名詞", "一般", "*", "1246890"),
    "エンド": ("エンド", "エンド", "名詞", "一般", "*", "1031210"),
    # キャッシュ in speech is cash (キャッシュカード). The common entry is computer cache.
    "キャッシュ": ("キャッシュ", "キャッシュ", "名詞", "一般", "*", "2843626"),
}

# Common JMdict entries whose headword does not explain the surface frequency.
# バン's only common sense is a hairstyle; van / bang / names are separate rare
# entries, so teaching "bun" at this rank would be a false everyday word.
DROP_IDS = {"1100090"}

# When an inflected surface's lemma is one of these kana verbs, force the everyday JMdict entry.
LEMMA_PREFERRED = {
    "いる": "1577980",
    "くる": "1547720",
    "する": "1157170",
    "ある": "1296400",
    "なる": "1375610",
    "いく": "1578850",
    "ゆく": "1578850",
}

# Kanji that exist in JMdict but are not the form a learner should see as the headword.
OBSCURE_KANJI = {"為る", "有る", "在る", "居る", "成る", "彼の", "其方", "此方", "彼方", "然う", "為", "何時"}

PREFERRED_ID = {
    ("達", "たち"): "1416220",
    ("来る", "くる"): "1547720",
    ("居る", "いる"): "1577980",
    ("有る", "ある"): "1296400",
    ("する", "する"): "1157170",
    ("成る", "なる"): "1375610",
    ("行く", "いく"): "1578850",
    ("行く", "ゆく"): "1578850",
    ("様", "よう"): "1605840",
    ("ください", "ください"): "1184270",
    ("立つ", "たつ"): "1597040",
    ("言う", "いう"): "1579110",  # placeholder, corrected at runtime if missing
}

# 1579110 is 今日 in the sample dump, NOT 言う. Do not force a wrong id.
PREFERRED_ID.pop(("言う", "いう"), None)

PLACE_OK = {"日本", "中国", "アメリカ", "イギリス", "英国", "フランス", "ドイツ", "韓国", "東京", "大阪", "京都"}
SUFFIX_OK = {"さん", "くん", "ちゃん", "さま", "様", "たち", "達"}
DIGIT = {"0": "零", "1": "一", "2": "二", "3": "三", "4": "四", "5": "五", "6": "六", "7": "七", "8": "八", "9": "九"}

# (display-independent) irregular 語種. Keyed by the dictionary spelling MeCab emits
# and its hiragana reading, before display overrides.
FORCE_GOSHU = {
    ("仕事", "しごと"): "和語",
    ("大人", "おとな"): "和語",
    ("今日", "きょう"): "和語",
    ("明日", "あした"): "和語",
    ("明日", "あす"): "和語",
    ("昨日", "きのう"): "和語",
    ("子供", "こども"): "和語",
    ("子ども", "こども"): "和語",
    ("手紙", "てがみ"): "和語",
    ("友達", "ともだち"): "和語",
    ("友だち", "ともだち"): "和語",
    ("下手", "へた"): "和語",
    ("果物", "くだもの"): "和語",
    ("眼鏡", "めがね"): "和語",
    ("メガネ", "めがね"): "外来語",
    ("今朝", "けさ"): "和語",
    ("お土産", "おみやげ"): "混種語",
    ("お茶", "おちゃ"): "混種語",
    ("ご飯", "ごはん"): "混種語",
    ("上手", "じょうず"): "漢語",
    ("二十歳", "はたち"): "和語",
    ("田舎", "いなか"): "和語",
    ("一日", "ついたち"): "和語",
    ("一日", "いちにち"): "漢語",
    ("二人", "ふたり"): "和語",
    ("貴方", "あなた"): "和語",
    ("あなた", "あなた"): "和語",
}

RENDAKU = {
    "か": "が", "き": "ぎ", "く": "ぐ", "け": "げ", "こ": "ご",
    "さ": "ざ", "し": "じ", "す": "ず", "せ": "ぜ", "そ": "ぞ",
    "た": "だ", "ち": "ぢ", "つ": "づ", "て": "で", "と": "ど",
    "は": "ば", "ひ": "び", "ふ": "ぶ", "へ": "べ", "ほ": "ぼ",
}
HANDAKU = {"は": "ぱ", "ひ": "ぴ", "ふ": "ぷ", "へ": "ぺ", "ほ": "ぽ"}

KAKASI = pykakasi.kakasi()


def kata_to_hira(text: str) -> str:
    out = []
    for ch in text:
        code = ord(ch)
        if 0x30A1 <= code <= 0x30F6:
            out.append(chr(code - 0x60))
        else:
            out.append(ch)
    return "".join(out)


def is_hira(ch: str) -> bool:
    return 0x3040 <= ord(ch) <= 0x309F


def is_kata(ch: str) -> bool:
    return 0x30A0 <= ord(ch) <= 0x30FF or ch == "ー"


def is_kana(ch: str) -> bool:
    return is_hira(ch) or is_kata(ch)


def is_kanji(ch: str) -> bool:
    code = ord(ch)
    return (
        0x4E00 <= code <= 0x9FFF
        or 0x3400 <= code <= 0x4DBF
        or ch == "々"
    )


def norm_kana(text: str) -> str:
    return kata_to_hira(text)


def hepburn(text: str) -> str:
    parts = KAKASI.convert(text)
    return "".join(p["hepburn"] for p in parts)


def mora_count(hira: str) -> int:
    n = 0
    i = 0
    while i < len(hira):
        n += 1
        if i + 1 < len(hira) and hira[i + 1] in "ゃゅょぁぃぅぇぉ":
            i += 2
        else:
            i += 1
    return n


def voice_first(reading: str, table: dict[str, str]) -> str:
    if not reading or reading[0] not in table:
        return reading
    return table[reading[0]] + reading[1:]


def piece_variants(reading: str, rendaku: bool) -> list[str]:
    variants = [reading]
    if rendaku:
        variants.append(voice_first(reading, RENDAKU))
        variants.append(voice_first(reading, HANDAKU))
    extra = []
    for v in variants:
        if v and v[-1] in "くつきち":
            extra.append(v[:-1] + "っ")
    variants.extend(extra)
    seen = []
    for v in variants:
        if v and v not in seen:
            seen.append(v)
    return seen


def segment_kinds(hira: str, kanjis: list[str], reading_map: dict[str, list[tuple[str, str]]]) -> list[str] | None:
    if not kanjis or len(kanjis) > 8:
        return None
    cache: dict[tuple[int, int, str], list[str] | None] = {}

    def score(path: list[str] | None) -> int:
        if not path:
            return -1
        return 2 if all(x == path[0] for x in path) else 1

    def rec(ki: int, hi: int, prev: str) -> list[str] | None:
        key = (ki, hi, prev)
        if key in cache:
            return cache[key]
        if ki == len(kanjis):
            cache[key] = [] if hi == len(hira) else None
            return cache[key]
        if hi > len(hira):
            cache[key] = None
            return None
        ch = kanjis[ki]
        use = prev if ch == "々" and prev else ch
        options = reading_map.get(use) or []
        best: list[str] | None = None
        for reading, kind in options:
            for variant in piece_variants(reading, rendaku=ki > 0):
                if hira.startswith(variant, hi):
                    nxt = prev if ch == "々" else use
                    rest = rec(ki + 1, hi + len(variant), nxt if nxt != "々" else prev)
                    if rest is not None:
                        path = [kind, *rest]
                        if score(path) > score(best):
                            best = path
                            if score(best) == 2:
                                cache[key] = best
                                return best
        cache[key] = best
        return best

    return rec(0, 0, "")


def load_json_maybe_zip(urls_and_names: list[tuple[str, str]], kind: str) -> dict:
    CACHE.mkdir(parents=True, exist_ok=True)
    for name in urls_and_names:
        path = CACHE / name
        if path.exists():
            print(f"using cached {path.name}")
            with path.open(encoding="utf-8") as fh:
                return json.load(fh)
    # known local extracts from a previous download
    local = {
        "jmdict": Path("/tmp/jpbuild/jmdict-eng-3.6.2.json"),
        "kanji": Path("/tmp/jpbuild/kanjidic2-en-3.6.2.json"),
    }[kind]
    if local.exists():
        print(f"using {local}")
        with local.open(encoding="utf-8") as fh:
            return json.load(fh)
    url = JMDICT_URL if kind == "jmdict" else KANJI_URL
    zip_path = CACHE / ("jmdict.zip" if kind == "jmdict" else "kanji.zip")
    print(f"downloading {url}")
    urlretrieve(url, zip_path)
    with zipfile.ZipFile(zip_path) as zf:
        member = zf.namelist()[0]
        with zf.open(member) as raw:
            return json.loads(raw.read().decode("utf-8"))


def texts(field) -> list[str]:
    out = []
    for item in field or []:
        if isinstance(item, str):
            out.append(item)
        elif isinstance(item, list) and item and isinstance(item[0], str):
            out.append(item[0])
        elif isinstance(item, dict):
            value = item.get("text") or item.get("word")
            if value:
                out.append(value)
    return out


def slim_jmdict(data: dict) -> tuple[dict, dict, dict]:
    by_id = {}
    kanji_index = defaultdict(list)
    kana_index = defaultdict(list)
    for word in data["words"]:
        senses = []
        for sense in word.get("sense") or []:
            glosses = [g["text"] for g in sense.get("gloss") or [] if g.get("lang") == "eng" and g.get("text")]
            if not glosses:
                continue
            senses.append({
                "pos": sense.get("partOfSpeech") or [],
                "misc": sense.get("misc") or [],
                "gloss": glosses,
                "antonym": texts(sense.get("antonym")),
                "related": texts(sense.get("related")),
                "lsource": [
                    {
                        "lang": src.get("lang") or "",
                        "wasei": bool(src.get("wasei")),
                        "text": src.get("text") or "",
                    }
                    for src in (sense.get("languageSource") or [])
                ],
            })
        if not senses:
            continue
        entry = {
            "id": word["id"],
            "kanji": [(k["text"], bool(k.get("common"))) for k in word.get("kanji") or []],
            "kana": [(k["text"], bool(k.get("common"))) for k in word.get("kana") or []],
            "senses": senses,
            "common": any(k.get("common") for k in word.get("kanji") or [])
            or any(k.get("common") for k in word.get("kana") or []),
        }
        by_id[entry["id"]] = entry
        for text, _flag in entry["kanji"]:
            kanji_index[text].append(entry["id"])
        for text, _flag in entry["kana"]:
            kana_index[text].append(entry["id"])
            kana_index[norm_kana(text)].append(entry["id"])
    return by_id, kanji_index, kana_index


def load_kanji_map(data: dict) -> dict[str, list[tuple[str, str]]]:
    mapping = {}
    for char in data["characters"]:
        literal = char.get("literal")
        groups = (char.get("readingMeaning") or {}).get("groups") or []
        items = []
        for group in groups:
            for reading in group.get("readings") or []:
                kind = reading.get("type")
                value = reading.get("value") or ""
                if not value:
                    continue
                if kind == "ja_on":
                    items.append((norm_kana(value), "on"))
                elif kind == "ja_kun":
                    value = value.lstrip("-")
                    value = value.replace("-", "")
                    if "." in value:
                        stem, tail = value.split(".", 1)
                        if stem:
                            items.append((stem, "kun"))
                        if stem or tail:
                            items.append((stem + tail, "kun"))
                    else:
                        items.append((value, "kun"))
        uniq = []
        seen = set()
        for item in sorted(items, key=lambda pair: -len(pair[0])):
            if item[0] and item not in seen:
                seen.add(item)
                uniq.append(item)
        mapping[literal] = uniq
    return mapping


def nameish(gloss: str) -> bool:
    text = gloss.lower()
    return (
        text.startswith("surname")
        or text.startswith("given name")
        or text.startswith("place name")
        or "family name" in text
        or text.startswith("female given")
        or text.startswith("male given")
    )


def usable_senses(entry: dict) -> list[dict]:
    kept = []
    for sense in entry["senses"]:
        misc = set(sense["misc"])
        if misc & {"arch", "obsc"}:
            continue
        if sense["gloss"] and nameish(sense["gloss"][0]):
            continue
        kept.append(sense)
    return kept or entry["senses"]


def entry_has_reading(entry: dict, reading: str) -> bool:
    target = norm_kana(reading)
    return any(norm_kana(text) == target for text, _flag in entry["kana"])


def all_kana(text: str) -> bool:
    return bool(text) and all(is_kana(ch) or ch in "ー・" for ch in text)


def score_entry(entry: dict, lemma: str, reading: str) -> int:
    score = 100 if entry["common"] else 0
    if any(text == lemma and common for text, common in entry["kanji"]):
        score += 30
    elif any(text == lemma for text, _flag in entry["kanji"]):
        score += 12
    if any(norm_kana(text) == norm_kana(reading) and common for text, common in entry["kana"]):
        score += 24
    elif entry_has_reading(entry, reading):
        score += 8
    senses = usable_senses(entry)
    if senses and nameish(senses[0]["gloss"][0]):
        score -= 40
    poses = set(senses[0]["pos"]) if senses else set()
    if poses <= {"arch", "obs"}:
        score -= 30
    # Kana surfaces must not land on an unrelated kanji homophone or a katakana loan.
    if all_kana(lemma):
        uk = any("uk" in sense["misc"] for sense in entry["senses"])
        if uk:
            score += 36
        if poses & {"adv", "conj", "pn", "prt", "exp", "int", "adj-i", "adj-ix", "aux", "aux-v", "aux-adj"}:
            score += 18
        kana_forms = [text for text, _flag in entry["kana"]]
        if kana_forms and all(any(is_kata(ch) for ch in text) for text in kana_forms) and any(is_hira(ch) for ch in lemma):
            score -= 45
        if any(text in OBSCURE_KANJI for text, _flag in entry["kanji"]) and uk:
            score += 8
    return score


def candidate_ids(lemma: str, reading: str, kanji_index, kana_index) -> list[str]:
    found = []
    seen = set()
    for key in (lemma, norm_kana(lemma), reading, norm_kana(reading)):
        for idx in kanji_index.get(key, []) + kana_index.get(key, []):
            if idx not in seen:
                seen.add(idx)
                found.append(idx)
    return found


def match_entry(lemma: str, reading: str, preferred: str | None, by_id, kanji_index, kana_index):
    lemma_is_kanji = any(is_kanji(ch) for ch in lemma)

    def has_lemma_kanji(entry: dict) -> bool:
        return any(text == lemma for text, _flag in entry["kanji"])

    if preferred and preferred in by_id:
        entry = by_id[preferred]
        reading_ok = entry_has_reading(entry, reading) or any(
            text == lemma for text, _flag in entry["kanji"] + entry["kana"]
        )
        if reading_ok and (not lemma_is_kanji or has_lemma_kanji(entry)):
            return entry
    best = None
    best_score = -10**9
    for idx in candidate_ids(lemma, reading, kanji_index, kana_index):
        entry = by_id[idx]
        # A kanji token must stay on an entry that actually contains that kanji.
        # Otherwise 杯・廃・配 collapse into the interjection はい.
        if lemma_is_kanji and not has_lemma_kanji(entry):
            continue
        if not entry_has_reading(entry, reading) and not has_lemma_kanji(entry):
            continue
        if not entry_has_reading(entry, reading) and norm_kana(lemma) != norm_kana(reading):
            if not any(norm_kana(text) == norm_kana(lemma) for text, _flag in entry["kana"]):
                continue
        value = score_entry(entry, lemma, reading)
        if value > best_score:
            best_score = value
            best = entry
    if best is None or best_score < 100:
        return None
    return best


def pos_of(entry: dict) -> tuple[str, str]:
    senses = usable_senses(entry)
    # First sense only. Later senses often add aux/adj-no and would mislabel 来る or 一.
    p = set(senses[0]["pos"]) if senses else set()
    if "adj-i" in p or "adj-ix" in p:
        return "i-adj", "い形容词"
    if "aux-adj" in p:
        return "aux", "语法（たい）"
    if "num" in p or "ctr" in p:
        return "num", "数词"
    if "adj-pn" in p:
        return "adj-pn", "连体词"
    if "aux-v" in p or "aux" in p:
        return "aux", "语法"
    if "prt" in p and "n" not in p:
        return "prt", "语法"
    if "adj-na" in p or ("adj-no" in p and "n" not in p and "adv" not in p and "pn" not in p):
        return "na-adj", "な形容词"
    verbish = [x for x in p if x.startswith("v") or x in {"vk", "vn", "vr", "vs-i", "vs-s"}]
    nouns = "n" in p or "n-adv" in p or "n-t" in p
    if any(x in p for x in ("vs", "vs-i", "vs-s")) and nouns and "adj-i" not in p:
        # 勉強する nouns, not the verb する itself when it has no noun tag
        if not any(x in p for x in ("v1", "v5u", "v5k", "v5g", "v5s", "v5t", "v5n", "v5b", "v5m", "v5r", "vk")):
            return "suru", "名词（可+する）"
    if verbish and not (nouns and "vs" not in p and "vs-i" not in p and "vs-s" not in p):
        if any(x.startswith("v") for x in p):
            return "verb", "动词"
    if "adv" in p and not nouns:
        return "adv", "副词"
    if "pn" in p:
        return "pn", "代词"
    if "conj" in p:
        return "conj", "连词"
    if "int" in p:
        return "int", "感叹词"
    if "exp" in p and not nouns:
        return "exp", "惯用表达"
    if "num" in p or "ctr" in p:
        return "num", "数词"
    if "n-suf" in p or "suf" in p:
        return "suf", "后缀"
    if nouns or "n-suf" in p:
        if any(x in p for x in ("vs", "vs-i", "vs-s")):
            return "suru", "名词（可+する）"
        return "n", "名词"
    if any(x.startswith("v") for x in p):
        return "verb", "动词"
    return "other", "其他"


def classify(word: str, kana: str, entry: dict, pos: str, reading_map) -> str:
    forced = FORCE_GOSHU.get((word, norm_kana(kana)))
    if forced:
        return forced
    if any("on-mim" in sense["misc"] for sense in entry["senses"]):
        return "和語"
    kanjis = [ch for ch in word if is_kanji(ch)]
    katas = [ch for ch in word if is_kata(ch)]
    hiras = [ch for ch in word if is_hira(ch)]
    if katas and not kanjis and not hiras:
        return "外来語"
    if katas and kanjis:
        return "混種語"
    if not kanjis:
        return "和語"
    if pos == "i-adj":
        return "和語"
    if pos == "verb":
        if word.endswith("じる") or word.endswith("ずる"):
            return "漢語"
        return "和語"
    if word and word[0] in "おご" and is_hira(word[0]) and all(is_kanji(ch) for ch in word[1:]):
        rest_word = word[1:]
        rest_kana = kana[1:] if norm_kana(kana).startswith(word[0]) else kana
        rest_entry = {"senses": [{"misc": [], "lsource": [], "pos": [], "gloss": ["x"], "antonym": [], "related": []}]}
        rest = classify(rest_word, rest_kana, rest_entry, "n", reading_map)
        if rest == "漢語":
            return "混種語"
        return rest
    if hiras and kanjis:
        return "和語"
    kinds = segment_kinds(norm_kana(kana), kanjis, reading_map)
    if kinds:
        if all(kind == "on" for kind in kinds):
            return "漢語"
        if all(kind == "kun" for kind in kinds):
            return "和語"
        return "混種語"
    if mora_count(norm_kana(kana)) <= 2 * max(1, len([c for c in kanjis if c != "々"])) + 1:
        return "漢語"
    return "和語"


def _consonants(text: str) -> str:
    value = text.lower()
    for src, dst in (("ph", "f"), ("ck", "k"), ("ch", "c"), ("sh", "s"), ("th", "s"), ("wh", "w")):
        value = value.replace(src, dst)
    return "".join(ch for ch in value if ch.isalpha() and ch not in "aeiou")


def loan_flags(entry: dict, goshu: str, word: str, gloss: str) -> tuple[bool, bool]:
    if goshu not in {"外来語", "混種語"}:
        return False, False
    sources = [src for sense in entry["senses"] for src in sense["lsource"]]
    langs = {src["lang"] for src in sources}
    wasei = any(src["wasei"] for src in sources if src["lang"] == "eng")
    if "eng" in langs:
        return True, wasei
    foreign = langs & {"por", "ger", "fre", "dut", "ita", "spa", "rus", "ara", "chi", "kor", "lat", "gre", "san", "hin"}
    if foreign:
        return False, False
    if not word or not all(is_kata(ch) or ch in "・＝" for ch in word):
        return False, False
    # JMdict often has no languageSource on obvious English loans. Compare consonant
    # skeletons (ゲーム/game, バス/bus) and abbreviations (テレビ is the start of television's skeleton only when it matches).
    import re
    english_words = re.findall(r"[A-Za-z][A-Za-z'-]{2,}", gloss)
    reading_cons = _consonants(hepburn(word))
    for english in english_words[:3]:
        gloss_cons = _consonants(english)
        if len(word) >= 3 and len(reading_cons) >= 2 and (
            reading_cons == gloss_cons or gloss_cons.startswith(reading_cons) or reading_cons.startswith(gloss_cons)
        ):
            return True, False
    if word in {"テレビ", "エアコン", "デパート", "スーパー", "アパート", "パソコン", "アニメ", "ラジオ", "アイス", "コーヒー", "ホット", "バス", "ガス"}:
        return True, False
    return False, False


def choose_display(entry: dict, lemma: str, reading: str) -> tuple[str, str, list[str]]:
    common_kanji = [text for text, common in entry["kanji"] if common and text not in OBSCURE_KANJI]
    display_kana = norm_kana(reading)
    for text, _flag in entry["kana"]:
        if norm_kana(text) == norm_kana(reading) and not any(is_kata(ch) for ch in text):
            display_kana = text
            break
    else:
        for text, _flag in entry["kana"]:
            if norm_kana(text) == norm_kana(reading):
                display_kana = text
                break
    if any(is_kanji(ch) for ch in lemma) and any(text == lemma and text not in OBSCURE_KANJI for text, _flag in entry["kanji"]):
        word = lemma
    elif common_kanji:
        word = common_kanji[0]
    else:
        word = display_kana
    kanji_alt = [text for text in common_kanji if text != word][:2]
    return word, display_kana, kanji_alt


def keep_token(info: dict) -> bool:
    pos1, pos2, lemma = info["pos1"], info["pos2"], info["lemma"]
    if pos1 in {"助詞", "助動詞", "記号", "接頭詞", "フィラー"}:
        return False
    if pos1 == "名詞" and pos2 == "固有名詞":
        return lemma in PLACE_OK
    if pos2 == "接尾" and lemma not in SUFFIX_OK:
        return False
    if pos1 in {"動詞", "形容詞"} and pos2 == "非自立":
        return False
    if pos1 not in {"名詞", "動詞", "形容詞", "副詞", "接続詞", "連体詞", "感動詞"}:
        return False
    if len(lemma) == 1 and all(is_kana(ch) for ch in lemma):
        return False
    if lemma.isascii():
        return False
    if not any(is_kanji(ch) or (is_kana(ch) and ch not in "ーっん") for ch in lemma):
        return False
    return True


_BASE_READING: dict[str, str | None] = {}


def raw_mecab(tagger, token: str):
    parsed = tagger.parse(token)
    lines = [line for line in parsed.splitlines() if line and line != "EOS"]
    if len(lines) != 1 or "\t" not in lines[0]:
        return None
    surface, feat = lines[0].split("\t", 1)
    if surface != token:
        return None
    parts = feat.split(",")
    if len(parts) < 8:
        return None
    lemma, reading = parts[6], parts[7]
    if lemma in {"*", ""} or reading in {"*", ""}:
        return None
    return {
        "lemma": lemma,
        "reading": norm_kana(reading),
        "conj": parts[5] if len(parts) > 5 else "*",
        "pos1": parts[0],
        "pos2": parts[1],
        "pos3": parts[2] if len(parts) > 2 else "*",
    }


def dictionary_reading(tagger, lemma: str) -> str | None:
    if lemma in _BASE_READING:
        return _BASE_READING[lemma]
    feat = raw_mecab(tagger, lemma)
    if feat is None:
        _BASE_READING[lemma] = None
        return None
    # Use the reading of the dictionary form itself. If MeCab rewrites the
    # string (嫌い → 嫌う), keep the surface reading; SURFACE_FIX handles those tokens.
    if feat["lemma"] == lemma or feat["conj"] in {"*", "基本形"}:
        _BASE_READING[lemma] = feat["reading"]
    else:
        _BASE_READING[lemma] = feat["reading"]
    return _BASE_READING[lemma]


def parse_mecab(tagger, token: str):
    if token in DIGIT:
        kanji = DIGIT[token]
        return {"lemma": kanji, "reading": None, "pos1": "名詞", "pos2": "数", "pos3": "*", "preferred": None, "digit": kanji}
    if token in SURFACE_FIX:
        lemma, reading, pos1, pos2, pos3, preferred = SURFACE_FIX[token]
        return {
            "lemma": lemma,
            "reading": reading,
            "pos1": pos1,
            "pos2": pos2,
            "pos3": pos3,
            "preferred": preferred,
            "digit": None,
        }
    feat = raw_mecab(tagger, token)
    if feat is None:
        return None
    reading = feat["reading"]
    # Inflected surfaces carry the reading of the surface (し, いっ), not the
    # dictionary form (する, いう). Reattach them to the dictionary reading so
    # they are not matched to a different word that happens to be pronounced し.
    if feat["conj"] not in {"*", "基本形"}:
        base = dictionary_reading(tagger, feat["lemma"])
        if base:
            reading = base
    preferred = PREFERRED_ID.get((feat["lemma"], reading)) or LEMMA_PREFERRED.get(feat["lemma"])
    return {
        "lemma": feat["lemma"],
        "reading": reading,
        "pos1": feat["pos1"],
        "pos2": feat["pos2"],
        "pos3": feat["pos3"],
        "preferred": preferred,
        "digit": None,
    }


def analyze(freq_dict: dict) -> dict:
    tagger = MeCab.Tagger(ipadic.MECAB_ARGS)
    grouped = {}
    skipped = defaultdict(int)
    for token, freq in freq_dict.items():
        if not token or freq <= 0:
            continue
        if any(ch.isspace() for ch in token):
            skipped["space"] += 1
            continue
        info = parse_mecab(tagger, token)
        if info is None:
            skipped["unparsed"] += 1
            continue
        if info["digit"]:
            # Attach the digit's probability to the kanji numeral.
            # The reading is filled from the kanji token if we see it; otherwise いち-style later.
            key = (info["lemma"], f"digit:{info['lemma']}")
            bucket = grouped.setdefault(key, {"freq": 0.0, "count": 0, "pos1": "名詞", "pos2": "数", "pos3": "*", "preferred": None, "lemma": info["lemma"], "reading": None, "digit": True})
            bucket["freq"] += freq
            bucket["count"] += 1
            continue
        if not keep_token(info):
            skipped[info["pos1"] + "/" + info["pos2"]] += 1
            continue
        preferred = info["preferred"] or PREFERRED_ID.get((info["lemma"], info["reading"]))
        key = (info["lemma"], info["reading"])
        bucket = grouped.setdefault(key, {
            "freq": 0.0,
            "count": 0,
            "pos1": info["pos1"],
            "pos2": info["pos2"],
            "pos3": info["pos3"],
            "preferred": preferred,
            "lemma": info["lemma"],
            "reading": info["reading"],
            "digit": False,
        })
        if freq > bucket["freq"]:
            bucket["pos1"] = info["pos1"]
            bucket["pos2"] = info["pos2"]
            bucket["pos3"] = info["pos3"]
        if preferred and not bucket["preferred"]:
            bucket["preferred"] = preferred
        bucket["freq"] += freq
        bucket["count"] += 1
    # Fold digit mass onto the kanji reading with the largest existing frequency, else drop it
    # until a real reading shows up. Done by the caller once kanji readings exist.
    print("tokens grouped", len(grouped), "skip kinds", len(skipped))
    return grouped


def build_records(grouped, by_id, kanji_index, kana_index, reading_map):
    merged = {}
    dropped_uncommon = []
    for bucket in grouped.values():
        if bucket["digit"]:
            continue
        entry = match_entry(bucket["lemma"], bucket["reading"], bucket["preferred"], by_id, kanji_index, kana_index)
        if entry is None:
            if bucket["freq"] > 0:
                dropped_uncommon.append((bucket["freq"], bucket["lemma"], bucket["reading"]))
            continue
        slot = merged.setdefault(entry["id"], {"entry": entry, "freq": 0.0, "count": 0, "readings": defaultdict(float), "lemmas": defaultdict(float)})
        slot["freq"] += bucket["freq"]
        slot["count"] += bucket["count"]
        slot["readings"][bucket["reading"]] += bucket["freq"]
        slot["lemmas"][bucket["lemma"]] += bucket["freq"]
    # digits
    for (lemma, _key), bucket in ((k, v) for k, v in grouped.items() if v["digit"]):
        if lemma in merged or True:
            # find the most frequent existing entry whose kanji is this numeral
            target = None
            best_freq = -1
            for slot in merged.values():
                if any(text == lemma for text, _flag in slot["entry"]["kanji"]) and slot["freq"] > best_freq:
                    # prefer the reading that is a single on/kun of a number word: shortest common
                    target = slot
                    best_freq = slot["freq"]
            if target is not None:
                target["freq"] += bucket["freq"]
                target["count"] += bucket["count"]
    dropped_uncommon.sort(reverse=True)
    return merged, dropped_uncommon


def reading_choice(slot: dict) -> tuple[str, str]:
    reading, _freq = max(slot["readings"].items(), key=lambda item: item[1])
    lemma, _freq = max(slot["lemmas"].items(), key=lambda item: item[1])
    return lemma, reading


def gloss_en(entry: dict) -> str:
    senses = usable_senses(entry)
    glosses = senses[0]["gloss"][:2]
    text = "; ".join(glosses)
    return text[:180]


def collect_links(entry: dict) -> tuple[list[str], list[str]]:
    antonyms = []
    related = []
    for sense in usable_senses(entry)[:3]:
        for text in sense["antonym"]:
            if text not in antonyms:
                antonyms.append(text)
        for text in sense["related"]:
            if text not in related and text not in antonyms:
                related.append(text)
    return antonyms, related


def load_overrides() -> list[dict]:
    path = ROOT / "pipeline" / "overrides.json"
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def load_gloss_files() -> dict[str, dict]:
    found = {}
    if not GLOSS_DIR.exists():
        return found
    for path in sorted(GLOSS_DIR.glob("*.jsonl")):
        with path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                found[str(row["id"])] = row
    return found


def apply_override(record: dict, overrides: list[dict]) -> None:
    chosen = None
    rank = 99
    labels = set(record["labels"])
    for ov in overrides:
        # An override that names an id belongs only to that entry.
        # Otherwise よう / そう / たい steal the auxiliary onto a different word.
        if ov.get("id"):
            if ov["id"] == record["jmdictId"] and 0 < rank:
                chosen, rank = ov, 0
            continue
        # Match the displayed headword or reading only. Alternate readings that
        # merely sit on the entry (五 also lists いつ) must not steal an override.
        shown = {record["word"], record["kana"], *(record.get("kanaAlt") or [])}
        keys = {ov.get("word") or "", ov.get("kana") or "", *(ov.get("match") or [])}
        keys.discard("")
        if keys & shown and (not ov.get("word") or ov["word"] in labels or ov["word"] in shown):
            if rank > 1:
                chosen, rank = ov, 1
    if not chosen:
        return
    for key in ("word", "kana", "gloss", "note", "speak"):
        if key in chosen and chosen[key] != "":
            record[key] = chosen[key]
    if "kanaAlt" in chosen:
        record["kanaAlt"] = chosen["kanaAlt"]
    if "kanjiAlt" in chosen:
        record["kanjiAlt"] = chosen["kanjiAlt"]
    if "exampleJa" in chosen and "exampleZh" in chosen:
        record["exampleJa"] = chosen["exampleJa"]
        record["exampleZh"] = chosen["exampleZh"]
        record["exampleSource"] = "original"
    if "englishLoan" in chosen:
        record["englishLoan"] = bool(chosen["englishLoan"])
    record["romaji"] = hepburn(record.get("speak") or record["kana"])


def example_ok(example: str, word: str, kana: str) -> bool:
    if not example:
        return False
    if word and word in example:
        return True
    if kana and kana in example:
        return True
    kanji = [ch for ch in word if is_kanji(ch)]
    if kanji:
        cursor = 0
        for ch in kanji:
            found = example.find(ch, cursor)
            if found < 0:
                return False
            cursor = found + 1
        return True
    if kana and len(kana) >= 3 and kana[:-1] in example:
        return True
    return False


def resolve_groups(words: list[dict], groups_spec: list[dict]) -> list[dict]:
    resolved = []
    for spec in groups_spec:
        ids = []
        missing = []
        for member in spec["members"]:
            # どちら and どっち are one entry. Match either the headword or the reading,
            # not only the single most frequent spelling.
            wanted = {member["word"], norm_kana(member["kana"])}
            hits = [
                word for word in words
                if wanted & {word["word"], word["kana"], *word["kanaAlt"], *word["labels"]}
                or norm_kana(member["kana"]) in {norm_kana(word["kana"]), *[norm_kana(x) for x in word["labels"]]}
            ]
            if hits:
                # ここ must not land on 九, and きのう must prefer 昨日 over 機能.
                # Keep a hit only when the headword or the reading really matches.
                member_kana = norm_kana(member["kana"])
                strict = []
                for word in hits:
                    kana_ok = member_kana == norm_kana(word["kana"]) or member_kana in {
                        norm_kana(item) for item in word.get("kanaAlt") or []
                    }
                    word_ok = word["word"] == member["word"] or member["word"] in (word.get("labels") or [])
                    if kana_ok or word_ok:
                        strict.append(word)
                if strict:
                    hits = strict
                # いる matches 居る、要る and 射る. When one headword is exactly
                # the member, keep that entry. どっち stays a reading of どちら.
                exact = [word for word in hits if word["word"] == member["word"]]
                if exact:
                    hits = exact
                hits.sort(key=lambda word: word["rank"])
                if hits[0]["id"] not in ids:
                    ids.append(hits[0]["id"])
            else:
                missing.append(member["word"])
        if missing:
            print(f"group {spec['id']} missing: {', '.join(missing)}")
        if len(ids) >= 2:
            resolved.append({
                "id": spec["id"],
                "title": spec["title"],
                "note": spec["note"],
                "curated": True,
                "wordIds": ids,
            })
    return resolved


def find_word_by_label(words: list[dict], text: str) -> list[dict]:
    return [word for word in words if text in word["labels"]]


def main() -> int:
    print("loading frequency dictionary")
    freq_dict = get_frequency_dict("ja")
    print("surfaces", len(freq_dict))
    print("loading dictionaries")
    jmdict = load_json_maybe_zip([f"{JMDICT_NAME}.json"], "jmdict")
    kanji = load_json_maybe_zip([f"{KANJI_NAME}.json"], "kanji")
    by_id, kanji_index, kana_index = slim_jmdict(jmdict)
    reading_map = load_kanji_map(kanji)
    print("jmdict entries", len(by_id), "kanji", len(reading_map))
    run_gold(reading_map)

    grouped = analyze(freq_dict)
    merged, dropped = build_records(grouped, by_id, kanji_index, kana_index, reading_map)
    print("matched entries", len(merged))
    CACHE.mkdir(parents=True, exist_ok=True)
    with (CACHE / "dropped.txt").open("w", encoding="utf-8") as fh:
        for freq, lemma, reading in dropped[:80]:
            fh.write(f"{freq*1e6:.2f}\t{lemma}\t{reading}\n")

    rows = []
    for slot in merged.values():
        entry = slot["entry"]
        if entry["id"] in DROP_IDS:
            continue
        lemma, reading = reading_choice(slot)
        pos, pos_label = pos_of(entry)
        word, kana, kanji_alt = choose_display(entry, lemma, reading)
        kana_alt = []
        for text, common in entry["kana"]:
            if not common:
                continue
            shown = text if not any(is_kata(ch) for ch in text) else norm_kana(text)
            if norm_kana(shown) == norm_kana(kana) or shown in kana_alt:
                continue
            kana_alt.append(shown)
        kana_alt = kana_alt[:3]
        goshu_word = word if any(is_kanji(ch) or is_kata(ch) for ch in word) else lemma
        goshu = classify(goshu_word, reading, entry, pos, reading_map)
        english, wasei = loan_flags(entry, goshu, word if all(is_kata(ch) or ch in "・" for ch in word) else "", gloss_en(entry))
        senses = usable_senses(entry)
        if senses and set(senses[0]["pos"]) <= {"pref"}:
            continue
        antonyms, related = collect_links(entry)
        labels = {word, kana, lemma, reading}
        labels.update(text for text, _flag in entry["kanji"])
        labels.update(text for text, _flag in entry["kana"])
        labels.discard("")
        per_million = slot["freq"] * 1_000_000
        rows.append({
            "jmdictId": entry["id"],
            "perMillion": round(per_million, 3),
            "word": word,
            "kana": kana,
            "kanjiAlt": kanji_alt,
            "kanaAlt": kana_alt,
            "pos": pos,
            "posLabel": pos_label,
            "goshu": goshu,
            "englishLoan": english,
            "wasei": wasei,
            "glossEn": gloss_en(entry),
            "gloss": "",
            "exampleJa": "",
            "exampleZh": "",
            "exampleSource": "",
            "note": "",
            "speak": "",
            "antonymTexts": antonyms,
            "relatedTexts": related,
            "labels": labels,
            "forms": slot["count"],
        })
    rows.sort(key=lambda row: (-row["perMillion"], row["kana"], row["word"]))
    for index, row in enumerate(rows, start=1):
        row["rank"] = index
        row["id"] = "j" + row["jmdictId"]
    # Contrast-set members keep their real rank even if they fall outside 8000.
    # They are not invented headwords; the rank number stays the frequency rank.
    with (ROOT / "pipeline" / "curated_groups.json").open(encoding="utf-8") as fh:
        group_spec_early = json.load(fh)
    keep_ids = set()
    for spec in group_spec_early:
        for member in spec["members"]:
            wanted_kana = norm_kana(member["kana"])
            hits = [
                row for row in rows
                if member["word"] in row["labels"] or wanted_kana in {norm_kana(x) for x in row["labels"]}
            ]
            if hits:
                hits.sort(key=lambda row: row["rank"])
                keep_ids.add(hits[0]["jmdictId"])
    outside = [row["word"] for row in rows if row["jmdictId"] in keep_ids and row["rank"] > EXT_N]
    if outside:
        print("contrast words outside top", EXT_N, ":", ", ".join(outside))
    rows = [row for row in rows if row["rank"] <= EXT_N or row["jmdictId"] in keep_ids]

    glosses = load_gloss_files()
    for row in rows:
        gloss = glosses.get(row["jmdictId"])
        if not gloss:
            continue
        row["gloss"] = (gloss.get("gloss") or "").strip()
        row["exampleJa"] = (gloss.get("exampleJa") or "").strip()
        row["exampleZh"] = (gloss.get("exampleZh") or "").strip()
        row["note"] = row["note"] or (gloss.get("note") or "").strip()
        row["exampleSource"] = "original"

    overrides = load_overrides()
    for row in rows:
        apply_override(row, overrides)
        if not row["romaji"] if False else True:
            row["romaji"] = hepburn(row.get("speak") or row["kana"])

    # refresh labels after display overrides so groups can find ください, たち, にほん
    for row in rows:
        row["labels"].update({row["word"], row["kana"], *row["kanjiAlt"], *row["kanaAlt"]})

    missing_path = CACHE / "need_gloss.jsonl"
    missing = [row for row in rows if not row["gloss"] or not row["exampleJa"] or not row["exampleZh"]]
    with missing_path.open("w", encoding="utf-8") as fh:
        for row in missing:
            fh.write(json.dumps({
                "id": row["jmdictId"],
                "rank": row["rank"],
                "word": row["word"],
                "kana": row["kana"],
                "pos": row["posLabel"],
                "goshu": row["goshu"],
                "en": row["glossEn"],
                "loan": row["englishLoan"],
            }, ensure_ascii=False) + "\n")
    print(f"missing glosses: {len(missing)} -> {missing_path}")

    bad_examples = []
    for row in rows:
        if row["exampleJa"] and not example_ok(row["exampleJa"], row["word"], row["kana"]):
            bad_examples.append(f"{row['word']}[{row['kana']}] {row['exampleJa']}")
    if bad_examples:
        print("example check failed:")
        print("\n".join(bad_examples[:30]))

    with (ROOT / "pipeline" / "curated_groups.json").open(encoding="utf-8") as fh:
        group_spec = json.load(fh)
    groups = resolve_groups(rows, group_spec)

    # antonym ids and automatic pairs
    auto = []
    seen_pairs = set()
    grouped_ids = {}
    for group in groups:
        for wid in group["wordIds"]:
            grouped_ids.setdefault(wid, set()).update(group["wordIds"])
    for row in rows:
        ant_ids = []
        for text in row["antonymTexts"]:
            hits = find_word_by_label(rows, text)
            hits = [hit for hit in hits if hit["id"] != row["id"]]
            if not hits:
                continue
            hits.sort(key=lambda hit: hit["rank"])
            ant_ids.append(hits[0]["id"])
        row["antonymIds"] = []
        for aid in ant_ids:
            if aid not in row["antonymIds"]:
                row["antonymIds"].append(aid)
        for aid in row["antonymIds"]:
            pair = tuple(sorted((row["id"], aid)))
            if pair in seen_pairs:
                continue
            seen_pairs.add(pair)
            if aid in grouped_ids.get(row["id"], ()):
                continue
            other = next(item for item in rows if item["id"] == aid)
            if row["rank"] > CORE_N and other["rank"] > CORE_N:
                continue
            auto.append({
                "id": "ant-" + pair[0] + "-" + pair[1],
                "title": f"反义：{row['word']} / {other['word']}",
                "note": "词典里标为反义。具体怎么用，看各自的例句。",
                "curated": False,
                "wordIds": [row["id"], other["id"]],
            })
    groups.extend(auto)
    from group_lessons import apply_group_lessons

    groups, lesson_gaps = apply_group_lessons(groups, rows)
    if lesson_gaps:
        print("group lesson gaps", len(lesson_gaps))
        print("\n".join(lesson_gaps[:40]))

    group_of = defaultdict(list)
    for group in groups:
        for wid in group["wordIds"]:
            group_of[wid].append(group["id"])
    for row in rows:
        related = list(row["antonymIds"])
        for gid in group_of[row["id"]]:
            group = next(item for item in groups if item["id"] == gid)
            for wid in group["wordIds"]:
                if wid != row["id"] and wid not in related:
                    related.append(wid)
        row["related"] = related[:8]
        row["groups"] = group_of[row["id"]]

    must = ["人", "私", "行く", "来る", "食べる", "寒い", "冷たい", "暑い", "熱い", "これ", "ある", "いる", "勉強", "コーヒー", "日本", "今日", "大きい"]
    have = {row["word"] for row in rows} | {label for row in rows for label in row["labels"]}
    absent = [word for word in must if word not in have]
    if absent:
        print("MISSING critical words:", ", ".join(absent))

    write_review(rows)
    if missing or absent:
        print("vocab.json not written yet")
        return 2

    words_out = []
    for row in rows:
        words_out.append({
            "id": row["id"],
            "rank": row["rank"],
            "perMillion": row["perMillion"],
            "word": row["word"],
            "kana": row["kana"],
            "romaji": row["romaji"],
            "kanaAlt": row["kanaAlt"],
            "kanjiAlt": [alt for alt in row["kanjiAlt"] if alt != row["word"]],
            "pos": row["pos"],
            "posLabel": row["posLabel"],
            "goshu": row["goshu"],
            "englishLoan": row["englishLoan"],
            "wasei": row["wasei"],
            "gloss": row["gloss"],
            "glossEn": row["glossEn"],
            "example": {"ja": row["exampleJa"], "zh": row["exampleZh"], "source": "original"},
            "note": row["note"],
            "speak": row["speak"] or row["kana"],
            "related": row["related"],
            "groups": row["groups"],
        })
    goshu_counts = defaultdict(int)
    loans = 0
    for word in words_out:
        goshu_counts[word["goshu"]] += 1
        if word["englishLoan"]:
            loans += 1
    meta = {
        "title": "生活日语",
        "generated": "2026-11-06",
        "coreSize": min(CORE_N, len(words_out)),
        "extendedSize": len(words_out),
        "license": "CC BY-SA 4.0",
        "counts": {
            "words": len(words_out),
            "core": min(CORE_N, len(words_out)),
            "和語": goshu_counts["和語"],
            "漢語": goshu_counts["漢語"],
            "外来語": goshu_counts["外来語"],
            "混種語": goshu_counts["混種語"],
            "englishLoan": loans,
            "curatedGroups": sum(1 for group in groups if group["curated"]),
        },
        "frequency": {
            "source": "wordfreq 3.1.1 Japanese list (Robyn Speer), CC BY-SA 4.0",
            "url": "https://github.com/rspeer/wordfreq",
            "corpora": [
                "Wikipedia (CC BY-SA)",
                "OPUS OpenSubtitles 2018 (attribute OpenSubtitles)",
                "Web text",
                "Twitter word statistics (no tweet text is republished)",
                "Reddit",
            ],
            "combination": "wordfreq figure-skating average: per word, drop the highest and lowest source frequency, average the rest, then rescale.",
            "lemmatization": "MeCab + IPAdic 原形. Surface probabilities that share a 原形 and reading are summed. See SURFACE_FIX in pipeline/build_vocab.py for isolated tokens that would otherwise be lemmatized to the wrong everyday word.",
            "cutoff": "After particles, symbols, person names, and non-common JMdict entries are removed, 生活核心 is ranks 1–3000 and 生活扩展 is ranks 1–8000 of the remaining lemmas. 扩展包含核心. A few contrast-set members past rank 8000 are kept with their real rank so pairs can still be studied; they are not padded headwords.",
        },
        "dictionary": {
            "source": "JMdict, Electronic Dictionary Research and Development Group, CC BY-SA 4.0",
            "url": "https://www.edrdg.org/jmdict/j_jmdict.html",
            "file": "jmdict-simplified jmdict-eng 3.6.2+20261102210542 (2026-11-02)",
            "kanjidic": "KANJIDIC2 via jmdict-simplified kanjidic2-en 3.6.2+20261102210542, CC BY-SA 4.0",
        },
        "pedagogy": "Chinese glosses, example sentences, and contrast-group notes are original text written for this project and released under CC BY-SA 4.0.",
        "attribution": "本词表派生自 wordfreq（Robyn Speer，CC BY-SA 4.0）、JMdict / KANJIDIC2（EDRDG，CC BY-SA 4.0）。频率综合了 Wikipedia、OpenSubtitles 2018、网页文本、Twitter 与 Reddit。中文释义、例句和对比说明为本书原创，与派生词表同以 CC BY-SA 4.0 发布。",
    }
    payload = {"meta": meta, "groups": groups, "words": words_out}
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, separators=(",", ":"))
    print(f"wrote {OUT_PATH} words={len(words_out)} groups={len(groups)}")
    return 0


def write_review(rows: list[dict]) -> None:
    path = CACHE / "review.txt"
    with path.open("w", encoding="utf-8") as fh:
        fh.write("rank\tperM\tword\tkana\tgoshu\tpos\tloan\ten\n")
        for row in rows[:120]:
            fh.write(
                f"{row['rank']}\t{row['perMillion']:.2f}\t{row['word']}\t{row['kana']}\t{row['goshu']}\t{row['posLabel']}\t{int(row['englishLoan'])}\t{row['glossEn']}\n"
            )
        loans = [row for row in rows if row["englishLoan"]]
        fh.write(f"\nenglish loans in list: {len(loans)}\n")
        fh.write("sample loans: " + "、".join(row["word"] for row in loans[:40]) + "\n")
        gairaigo = [row["word"] for row in rows if row["goshu"] == "外来語" and not row["englishLoan"]]
        fh.write("gairaigo not flagged english: " + "、".join(gairaigo[:40]) + "\n")
    print(f"review {path}")


def run_gold(reading_map) -> None:
    cases = [
        ("人", "ひと", "和語", "n", None),
        ("水", "みず", "和語", "n", None),
        ("本", "ほん", "漢語", "n", None),
        ("食べる", "たべる", "和語", "verb", None),
        ("大きい", "おおきい", "和語", "i-adj", None),
        ("寒い", "さむい", "和語", "i-adj", None),
        ("勉強", "べんきょう", "漢語", "suru", None),
        ("電話", "でんわ", "漢語", "n", None),
        ("会社", "かいしゃ", "漢語", "n", None),
        ("簡単", "かんたん", "漢語", "na-adj", None),
        ("学校", "がっこう", "漢語", "n", None),
        ("友達", "ともだち", "和語", "n", None),
        ("子供", "こども", "和語", "n", None),
        ("手紙", "てがみ", "和語", "n", None),
        ("仕事", "しごと", "和語", "n", None),
        ("大人", "おとな", "和語", "n", None),
        ("今日", "きょう", "和語", "n", None),
        ("後ろ", "うしろ", "和語", "n", None),
        ("コーヒー", "コーヒー", "外来語", "n", None),
        ("メニュー", "メニュー", "外来語", "n", None),
        ("パン", "パン", "外来語", "n", None),
        ("元気", "げんき", "漢語", "na-adj", None),
        ("大丈夫", "だいじょうぶ", "漢語", "n", None),
        ("世界", "せかい", "漢語", "n", None),
        ("時間", "じかん", "漢語", "n", None),
        ("自分", "じぶん", "漢語", "n", None),
        ("お茶", "おちゃ", "混種語", "n", None),
        ("ご飯", "ごはん", "混種語", "n", None),
        ("食べ物", "たべもの", "和語", "n", None),
        ("入り口", "いりぐち", "和語", "n", None),
        ("来る", "くる", "和語", "verb", None),
        ("する", "する", "和語", "verb", None),
        ("私", "わたし", "和語", "pn", None),
        ("ちょっと", "ちょっと", "和語", "adv", None),
        ("びっくり", "びっくり", "和語", "n", ["on-mim"]),
        ("本物", "ほんもの", "混種語", "n", None),
    ]
    failed = []
    for word, kana, expected, pos, misc in cases:
        entry = {"senses": [{"misc": misc or [], "lsource": [], "pos": [], "gloss": ["x"], "antonym": [], "related": []}]}
        got = classify(word, kana, entry, pos, reading_map)
        if got != expected:
            failed.append(f"{word}/{kana} expected {expected} got {got}")
    if failed:
        print("GOSHU GOLD FAILURES:")
        print("\n".join(failed))
    else:
        print(f"goshu gold ok ({len(cases)})")


if __name__ == "__main__":
    sys.exit(main())
