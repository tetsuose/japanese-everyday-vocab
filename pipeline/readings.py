"""Offline furigana and learner romaji for the study list.

Headwords use the dictionary kana already stored on each entry. Example
sentences use MeCab + IPAdic, then a small set of overrides where that
dictionary is wrong for everyday speech: 一人/二人, day counters from 二日,
二十歳, 夜中, じゅう after 今日/一日, and the minute and 一本/一杯/一回 series.
A missing MeCab reading stays missing. Nothing is filled from a per-kanji map.

Romaji is one mora per kana, for beginners checking the furigana:

- おう stays ou, おお stays oo, えい stays ei. A choonpu repeats the vowel.
- っ doubles the next romaji consonant. A trailing っ is an apostrophe.
- ん is n, and n' before a vowel or y. It is not rewritten as m.
- は/へ/を as particles are wa / e / o. Elsewhere は is ha and へ is he.
- A frozen topic は inside a conjunction, interjection, or adverb is also wa:
  こんにちは, こんばんは, では, または, 実は. Nouns such as 制覇 stay ha.
- づ and ぢ are zu and ji.
"""

from __future__ import annotations

import json
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

import MeCab
import ipadic

ROOT = Path(__file__).resolve().parents[1]
VOCAB_PATH = ROOT / "web" / "data" / "vocab.json"

TAGGER = MeCab.Tagger(ipadic.MECAB_ARGS)

DAY_READING = {
    2: "ふつか",
    3: "みっか",
    4: "よっか",
    5: "いつか",
    6: "むいか",
    7: "なのか",
    8: "ようか",
    9: "ここのか",
    10: "とおか",
    14: "じゅうよっか",
    20: "はつか",
    24: "にじゅうよっか",
}

MINUTE_READING = {
    1: "いっぷん",
    2: "にふん",
    3: "さんぷん",
    4: "よんぷん",
    5: "ごふん",
    6: "ろっぷん",
    7: "ななふん",
    8: "はっぷん",
    9: "きゅうふん",
    10: "じっぷん",
    20: "にじっぷん",
    30: "さんじっぷん",
}

# 1, 6, 8, 10 change the counter; other values keep MeCab.
HON_READING = {1: "いっぽん", 3: "さんぼん", 6: "ろっぽん", 8: "はっぽん", 10: "じっぽん"}
KAI_READING = {1: "いっかい", 6: "ろっかい", 8: "はっかい", 10: "じゅっかい"}
PAI_READING = {1: "いっぱい", 3: "さんばい", 6: "ろっぱい", 8: "はっぱい", 10: "じっぱい"}
HIKI_READING = {1: "いっぴき", 3: "さんびき", 6: "ろっぴき", 8: "はっぴき", 10: "じっぴき"}
HYAKU_READING = {300: "さんびゃく", 600: "ろっぴゃく", 800: "はっぴゃく"}
PERSON_READING = {1: "ひとり", 2: "ふたり", 4: "よにん"}

JU_PREV = {"今日", "今月", "今週", "今年", "来月", "来週"}

MONO = {
    "あ": "a", "い": "i", "う": "u", "え": "e", "お": "o",
    "か": "ka", "き": "ki", "く": "ku", "け": "ke", "こ": "ko",
    "さ": "sa", "し": "shi", "す": "su", "せ": "se", "そ": "so",
    "た": "ta", "ち": "chi", "つ": "tsu", "て": "te", "と": "to",
    "な": "na", "に": "ni", "ぬ": "nu", "ね": "ne", "の": "no",
    "は": "ha", "ひ": "hi", "ふ": "fu", "へ": "he", "ほ": "ho",
    "ま": "ma", "み": "mi", "む": "mu", "め": "me", "も": "mo",
    "や": "ya", "ゆ": "yu", "よ": "yo",
    "ら": "ra", "り": "ri", "る": "ru", "れ": "re", "ろ": "ro",
    "わ": "wa", "を": "o", "ん": "n",
    "が": "ga", "ぎ": "gi", "ぐ": "gu", "げ": "ge", "ご": "go",
    "ざ": "za", "じ": "ji", "ず": "zu", "ぜ": "ze", "ぞ": "zo",
    "だ": "da", "ぢ": "ji", "づ": "zu", "で": "de", "ど": "do",
    "ば": "ba", "び": "bi", "ぶ": "bu", "べ": "be", "ぼ": "bo",
    "ぱ": "pa", "ぴ": "pi", "ぷ": "pu", "ぺ": "pe", "ぽ": "po",
    "ぁ": "a", "ぃ": "i", "ぅ": "u", "ぇ": "e", "ぉ": "o",
    "ゃ": "ya", "ゅ": "yu", "ょ": "yo",
    "ゔ": "vu",
}

DIGRAPH = {
    "きゃ": "kya", "きゅ": "kyu", "きょ": "kyo",
    "しゃ": "sha", "しゅ": "shu", "しょ": "sho",
    "ちゃ": "cha", "ちゅ": "chu", "ちょ": "cho",
    "にゃ": "nya", "にゅ": "nyu", "にょ": "nyo",
    "ひゃ": "hya", "ひゅ": "hyu", "ひょ": "hyo",
    "みゃ": "mya", "みゅ": "myu", "みょ": "myo",
    "りゃ": "rya", "りゅ": "ryu", "りょ": "ryo",
    "ぎゃ": "gya", "ぎゅ": "gyu", "ぎょ": "gyo",
    "じゃ": "ja", "じゅ": "ju", "じょ": "jo",
    "びゃ": "bya", "びゅ": "byu", "びょ": "byo",
    "ぴゃ": "pya", "ぴゅ": "pyu", "ぴょ": "pyo",
    "ぢゃ": "ja", "ぢゅ": "ju", "ぢょ": "jo",
    "ふぁ": "fa", "ふぃ": "fi", "ふぇ": "fe", "ふぉ": "fo", "ふゅ": "fyu",
    "てぃ": "ti", "とぅ": "tu", "てゅ": "tyu",
    "でぃ": "di", "どぅ": "du", "でゅ": "dyu",
    "うぃ": "wi", "うぇ": "we", "うぉ": "wo",
    "ゔぁ": "va", "ゔぃ": "vi", "ゔぇ": "ve", "ゔぉ": "vo",
    "ちぇ": "che", "しぇ": "she", "じぇ": "je",
    "つぁ": "tsa", "つぃ": "tsi", "つぇ": "tse", "つぉ": "tso",
    "くぁ": "kwa", "ぐぁ": "gwa",
    "すぃ": "si", "ずぃ": "zi",
    "いぇ": "ye",
}

NUM = {"零": 0, "〇": 0, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
MAG = {"十": 10, "百": 100, "千": 1000}


def kata_to_hira(text: str) -> str:
    out = []
    for ch in text:
        code = ord(ch)
        if 0x30A1 <= code <= 0x30F6:
            out.append(chr(code - 0x60))
        elif ch == "ヴ":
            out.append("ゔ")
        else:
            out.append(ch)
    return "".join(out)


def is_kanji(ch: str) -> bool:
    if ch in {"々", "〆", "ヶ", "ヵ"}:
        return True
    return "CJK UNIFIED" in unicodedata.name(ch, "")


def has_kanji(text: str) -> bool:
    return any(is_kanji(ch) for ch in text)


def has_kana(text: str) -> bool:
    return any("\u3040" <= ch <= "\u30ff" or ch == "ー" for ch in text)


def align(surface: str, reading: str):
    """Split surface into ruby pieces using kana anchors. None if that split is not exact."""
    reading = kata_to_hira(reading)
    if not surface or not reading or "*" in reading:
        return None
    segments = []
    si = 0
    ri = 0
    while si < len(surface):
        if is_kanji(surface[si]):
            end = si + 1
            while end < len(surface) and is_kanji(surface[end]):
                end += 1
            if end == len(surface):
                if ri >= len(reading):
                    return None
                segments.append({"t": surface[si:], "r": reading[ri:]})
                return segments
            anchor = kata_to_hira(surface[end])
            found = reading.find(anchor, ri)
            if found <= ri:
                return None
            segments.append({"t": surface[si:end], "r": reading[ri:found]})
            si = end
            ri = found
            continue
        piece = []
        while si < len(surface) and not is_kanji(surface[si]):
            ch = surface[si]
            if ch.strip() == "" or unicodedata.category(ch).startswith("P") or ch in "、。？！?！…・「」『』（）()":
                piece.append(ch)
                si += 1
                continue
            expect = kata_to_hira(ch)
            if ri >= len(reading) or reading[ri] != expect:
                return None
            piece.append(ch)
            si += 1
            ri += 1
        if piece:
            segments.append({"t": "".join(piece)})
    if ri != len(reading):
        return None
    return segments


def ruby_for(surface: str, reading: str | None):
    """Whole-token ruby when the kana anchors do not split cleanly. No reading means no ruby."""
    if not surface:
        return [{"t": ""}]
    hira = kata_to_hira(reading or "")
    if not hira or hira == "*":
        return [{"t": surface}]
    aligned = align(surface, hira)
    if aligned:
        return aligned
    literal = kata_to_hira(surface)
    if literal == hira and not has_kanji(surface):
        return [{"t": surface}]
    return [{"t": surface, "r": hira}]


def _double(roma: str) -> str | None:
    for index, ch in enumerate(roma):
        if ch.isalpha():
            return roma[:index] + ch + roma[index:]
    return None


def _last_vowel(roma: str) -> str | None:
    for ch in reversed(roma):
        if ch in "aiueo":
            return ch
    return None


def romaji(hira: str) -> str | None:
    """Return learner romaji, or None if a mora is not in the table."""
    text = kata_to_hira(hira)
    out = []
    index = 0
    while index < len(text):
        ch = text[index]
        if ch in "、。？！?!…・「」『』（）()　 ":
            out.append(ch)
            index += 1
            continue
        if ch == "っ":
            rest = romaji(text[index + 1 :])
            if rest is None:
                return None
            if rest == "":
                out.append("'")
                break
            doubled = _double(rest)
            if doubled is None:
                return None
            out.append(doubled)
            break
        if ch == "ー":
            vowel = _last_vowel("".join(out))
            if vowel is None:
                return None
            out.append(vowel)
            index += 1
            continue
        pair = text[index : index + 2]
        mora = None
        step = 1
        if pair in DIGRAPH:
            mora = DIGRAPH[pair]
            step = 2
        elif ch in MONO:
            mora = MONO[ch]
        else:
            return None
        if out and out[-1] == "n" and mora[0] in "aiueoy":
            out[-1] = "n'"
        out.append(mora)
        index += step
    return "".join(out)


@dataclass
class Token:
    surface: str
    pos: str = ""
    pos2: str = ""
    pos3: str = ""
    reading: str = ""
    features: list[str] = field(default_factory=list)

    @property
    def hira(self) -> str:
        if not self.reading or self.reading == "*":
            return ""
        return kata_to_hira(self.reading)


def parse(text: str) -> list[Token]:
    node = TAGGER.parseToNode(text)
    tokens = []
    while node:
        if node.surface:
            features = node.feature.split(",")
            tokens.append(Token(
                surface=node.surface,
                pos=features[0] if features else "",
                pos2=features[1] if len(features) > 1 else "",
                pos3=features[2] if len(features) > 2 else "",
                reading=features[7] if len(features) > 7 else "",
                features=features,
            ))
        node = node.next
    return spoken_reading(tokens)


# IPAdic keeps ハ on these parts of speech. Speech uses ワ. 制覇 is a noun and stays ha.
LEXICAL_HA_POS = {"接続詞", "感動詞", "副詞"}


def spoken_hira(surface: str, hira: str, pos: str = "") -> str:
    if not surface or not hira or pos not in LEXICAL_HA_POS:
        return hira
    if surface.endswith("は") and hira.endswith("は"):
        return hira[:-1] + "わ"
    return hira


def spoken_reading(tokens: list[Token]) -> list[Token]:
    for token in tokens:
        if token.pos != "助詞":
            continue
        pron = token.features[8] if len(token.features) > 8 else ""
        if token.surface == "は":
            token.reading = "ワ"
        elif token.surface == "へ":
            token.reading = "エ"
        elif token.surface == "を":
            token.reading = "オ"
        elif pron and pron != "*":
            token.reading = pron
    return tokens


def _is_counter(token: Token) -> bool:
    return "助数詞" in token.pos3 or "助数詞" in token.pos2


def _parse_number(tokens: list[Token], index: int):
    total = 0
    current = 0
    cursor = index
    used = False
    while cursor < len(tokens):
        surface = tokens[cursor].surface
        if surface in NUM and tokens[cursor].pos2 == "数":
            current = NUM[surface]
            used = True
            cursor += 1
        elif surface in MAG and tokens[cursor].pos2 == "数":
            magnitude = MAG[surface]
            total += (current or 1) * magnitude
            current = 0
            used = True
            cursor += 1
        else:
            break
    if not used:
        return None
    return total + current, cursor


def _replace(tokens: list[Token], start: int, end: int, surface: str, reading: str) -> list[Token]:
    return tokens[:start] + [Token(surface, "名詞", "合成", "助数詞", kata_to_hira(reading))] + tokens[end:]


def _span_surface(tokens: list[Token], start: int, end: int) -> str:
    return "".join(item.surface for item in tokens[start:end])


def apply_overrides(tokens: list[Token]) -> list[Token]:
    tokens = list(tokens)
    index = 0
    while index < len(tokens):
        token = tokens[index]
        nxt = tokens[index + 1] if index + 1 < len(tokens) else None
        third = tokens[index + 2] if index + 2 < len(tokens) else None
        replaced = False

        if token.surface == "一" and nxt and nxt.surface == "日" and third and third.surface == "中" and _is_counter(nxt):
            tokens = _replace(tokens, index, index + 3, "一日中", "いちにちじゅう")
            replaced = True
        elif token.surface in {"一", "二"} and token.pos2 == "数" and nxt and nxt.surface == "人" and _is_counter(nxt):
            reading = "ひとり" if token.surface == "一" else "ふたり"
            tokens = _replace(tokens, index, index + 2, token.surface + "人", reading)
            replaced = True
        elif token.surface in NUM and token.pos2 == "数" and nxt and nxt.surface == "十分" and _juppun(tokens, index + 1):
            value = NUM[token.surface] * 10
            if value in MINUTE_READING:
                tokens = _replace(tokens, index, index + 2, token.surface + "十分", MINUTE_READING[value])
                replaced = True

        if not replaced:
            number = _parse_number(tokens, index)
            if number and number[1] <= len(tokens):
                value, end = number
                if end > index and tokens[end - 1].surface == "百" and value in HYAKU_READING:
                    tokens = _replace(tokens, index, end, _span_surface(tokens, index, end), HYAKU_READING[value])
                    replaced = True
                elif end < len(tokens):
                    counter = tokens[end]
                    reading = _counter_reading(value, counter)
                    if reading:
                        tokens = _replace(tokens, index, end + 1, _span_surface(tokens, index, end + 1), reading)
                        replaced = True

        if replaced:
            continue

        if token.surface == "夜中":
            token.reading = "よなか"
        elif token.surface == "格好いい":
            token.reading = "かっこいい"
        elif token.surface == "十分":
            token.reading = "じっぷん" if _juppun(tokens, index) else "じゅうぶん"
        elif token.surface == "試着" and not token.hira:
            # IPAdic has no entry. The example uses the ordinary compound しちゃく.
            token.reading = "しちゃく"
        elif token.surface == "淹" and nxt and nxt.surface in {"れ", "れる"}:
            # 淹れる, to brew. IPAdic does not know the kanji, so keep the okurigana on one token.
            tokens = _replace(tokens, index, index + 2, "淹" + nxt.surface, "い" + kata_to_hira(nxt.surface))
            continue
        if nxt and nxt.surface == "中" and token.surface in JU_PREV:
            nxt.reading = "ジュウ"
        index += 1
    return tokens


def _counter_reading(value: int, counter: Token) -> str | None:
    if counter.surface == "日" and _is_counter(counter):
        return DAY_READING.get(value)
    if counter.surface == "人" and _is_counter(counter):
        return PERSON_READING.get(value)
    if counter.surface == "歳" and value == 20:
        return "はたち"
    if counter.surface == "分" and _is_counter(counter):
        return MINUTE_READING.get(value)
    tables = {
        "本": HON_READING,
        "回": KAI_READING,
        "階": KAI_READING,
        "杯": PAI_READING,
        "匹": HIKI_READING,
    }
    table = tables.get(counter.surface)
    if table and _is_counter(counter):
        return table.get(value)
    return None


def _juppun(tokens: list[Token], index: int) -> bool:
    """十分 is 10 minutes unless the neighbors are the word 'enough'."""
    prev = tokens[index - 1] if index else None
    nxt = tokens[index + 1] if index + 1 < len(tokens) else None
    if nxt and nxt.surface == "な":
        return False
    if nxt and nxt.surface == "に" and nxt.pos == "助詞":
        return False
    if prev and prev.surface in {"で", "は"} and nxt and nxt.surface in {"だ", "です"}:
        return False
    return True


def _is_punct(text: str) -> bool:
    return bool(text) and all(
        unicodedata.category(ch).startswith("P") or ch in "、。？！?!…・「」『』（）()　 "
        for ch in text
    )


def _katakana_word(text: str) -> bool:
    return bool(text) and any(0x30A1 <= ord(ch) <= 0x30F6 or ch == "ヴ" for ch in text) and not has_kanji(text)


def _attach_roma(segments: list[dict]) -> list[dict]:
    for segment in segments:
        text = segment.get("t") or ""
        if not segment.get("r") and _katakana_word(text):
            hira = kata_to_hira(text)
            if hira and hira != text:
                segment["r"] = hira
        if segment.get("roma") or _is_punct(text):
            continue
        source = segment.get("r") or ("" if has_kanji(text) else kata_to_hira(text))
        if not source:
            continue
        piece = romaji(source)
        if piece and any(ch.isalpha() for ch in piece):
            segment["roma"] = piece
    return segments


def annotate_surface(surface: str, written: str, pos: str = "") -> list[dict]:
    """One ruby/romaji unit per word. Lexicalized は stays one word and uses wa."""
    written = kata_to_hira(written) if written else ""
    if not surface:
        return [{"t": ""}]
    if _is_punct(surface) and not has_kanji(surface):
        return [{"t": surface}]
    # MeCab often has no reading for a kana token. The letters are the reading.
    if not written and not has_kanji(surface) and has_kana(surface) and surface != "ー":
        return _attach_roma(_bridge_sokuon_segments([{"t": surface}]))
    spoken = spoken_hira(surface, written, pos) if written else ""
    if spoken and written and spoken != written:
        segment = {"t": surface}
        if has_kanji(surface):
            segment["r"] = spoken
        piece = romaji(spoken)
        if piece:
            segment["roma"] = piece
        return [segment]
    if not written:
        return [{"t": surface}]
    return _attach_roma(_bridge_sokuon_segments(ruby_for(surface, written)))


def _bridge_sokuon_segments(segments: list[dict]) -> list[dict]:
    """Keep っ with the following kana so 込 is kko, not a bare っ plus ko."""
    bridged = []
    index = 0
    while index < len(segments):
        segment = segments[index]
        nxt = segments[index + 1] if index + 1 < len(segments) else None
        if segment.get("t") == "っ" and not segment.get("r") and nxt is not None:
            merged = {"t": "っ" + nxt["t"]}
            if nxt.get("r"):
                merged["r"] = "っ" + nxt["r"]
            bridged.append(merged)
            index += 2
            continue
        bridged.append(segment)
        index += 1
    return bridged


def _reading_of(token: Token) -> str:
    hira = token.hira
    if not hira or any(is_kanji(ch) for ch in hira):
        return ""
    return hira


def place_tokens(text: str, tokens: list[Token]):
    """Put back spaces and other characters MeCab does not emit."""
    cursor = 0
    placed = []
    for token in tokens:
        pos = text.find(token.surface, cursor)
        if pos < 0:
            return None
        if pos > cursor:
            placed.append((cursor, pos, Token(text[cursor:pos])))
        placed.append((pos, pos + len(token.surface), token))
        cursor = pos + len(token.surface)
    if cursor < len(text):
        placed.append((cursor, len(text), Token(text[cursor:])))
    return placed


def rescue_spans(text: str, spanned, lexicon: dict[str, str]):
    """Replace MeCab failures with one dictionary reading when the surface matches exactly."""
    if not spanned:
        return []
    bad = set()
    for start, end, token in spanned:
        if not token.hira and has_kanji(token.surface):
            bad.update(range(start, end))
        if token.surface == "々" or "々" in token.surface:
            bad.update(range(start, end))
    if not bad or not lexicon:
        return [token for _, _, token in spanned]
    starts = {start for start, _, _ in spanned}
    ends = {end for _, end, _ in spanned}
    chosen = []
    index = 0
    while index < len(text):
        if index not in starts:
            index += 1
            continue
        best = None
        for length in range(min(12, len(text) - index), 0, -1):
            if index + length not in ends:
                continue
            key = text[index : index + length]
            if key in lexicon and any(pos in bad for pos in range(index, index + length)):
                best = (length, key)
                break
        if not best:
            index += 1
            continue
        length, key = best
        chosen.append((index, index + length, key))
        index += length
    if not chosen:
        return [token for _, _, token in spanned]
    result = []
    cursor = 0
    spanned_left = list(spanned)
    for start, end, key in chosen:
        for span_start, span_end, token in spanned_left:
            if span_end <= cursor or span_start < cursor:
                continue
            if span_start >= start:
                break
            result.append(token)
        result.append(Token(key, "名詞", "辞書", "*", kata_to_hira(lexicon[key])))
        cursor = end
    for span_start, _, token in spanned_left:
        if span_start >= cursor:
            result.append(token)
    return result


def _segment_spoken(segment: dict) -> str:
    if segment.get("r"):
        return kata_to_hira(segment["r"])
    text = segment.get("t") or ""
    if has_kanji(text):
        return ""
    return kata_to_hira(text)


def _kana_only(segment: dict) -> bool:
    text = segment.get("t") or ""
    return bool(text) and all(_is_kana_char(ch) for ch in text)


def _geminate_head(segment: dict) -> bool:
    """っ doubles the next consonant. It does not attach to a vowel or は/へ/を."""
    if (segment.get("t") or "") in {"は", "へ", "を"}:
        return False
    spoken = _segment_spoken(segment)
    head = spoken[:1]
    return bool(head) and head not in "あいうえおんっ"


def _merge_sokuon_tokens(segments: list[dict]) -> list[dict]:
    """やっ + て is yatte, not ya' beside te. A final っ with nothing after it stays a'."""
    out = []
    index = 0
    while index < len(segments):
        segment = segments[index]
        nxt = segments[index + 1] if index + 1 < len(segments) else None
        if (
            _segment_spoken(segment).endswith("っ")
            and nxt is not None
            and _kana_only(segment)
            and _kana_only(nxt)
            and not _is_punct(nxt.get("t") or "")
            and _geminate_head(nxt)
        ):
            out.append({"t": (segment.get("t") or "") + (nxt.get("t") or "")})
            index += 2
            continue
        out.append(segment)
        index += 1
    return _attach_roma(out)


def annotate_tokens(tokens: list[Token]):
    segments = []
    romaji_parts = []
    gaps = []
    for token in tokens:
        # A choonpu is its own token when the long vowel was written with ー.
        # The vowel is the one on the previous mora: め + ー → me + e.
        if token.surface == "ー":
            vowel = _last_vowel(romaji_parts[-1]) if romaji_parts else None
            if vowel:
                segments.append({"t": "ー", "roma": vowel})
                romaji_parts.append(vowel)
            else:
                segments.append({"t": "ー"})
                gaps.append("roma:ー")
            continue
        reading = _reading_of(token)
        if has_kanji(token.surface) and not reading:
            gaps.append(token.surface)
        pieces = annotate_surface(token.surface, reading, token.pos)
        segments.extend(pieces)
        if _is_punct(token.surface) and not has_kanji(token.surface):
            romaji_parts.append(token.surface)
            continue
        spoken = spoken_hira(token.surface, reading, token.pos) if reading else ""
        token_roma = romaji(spoken or reading) if (spoken or reading) else None
        if token_roma is None and has_kana(token.surface) and not has_kanji(token.surface):
            token_roma = romaji(kata_to_hira(token.surface))
        if token_roma:
            romaji_parts.append(token_roma)
        elif reading or (has_kana(token.surface) and not has_kanji(token.surface)):
            gaps.append("roma:" + token.surface)
    segments = _merge_sokuon_tokens(_attach_roma(_bridge_sokuon_segments(segments)))
    return segments, _join_romaji(romaji_parts), gaps


def _bridge_sokuon(parts: list[str]) -> list[str]:
    """A stem-final っ and the next token's consonant are one geminate: 待っ+て → matte."""
    bridged = []
    for part in parts:
        if not part:
            continue
        if bridged and bridged[-1].endswith("'") and part[:1].isalpha() and part[:1] not in "aiueo":
            doubled = _double(part)
            bridged[-1] = bridged[-1][:-1] + (doubled or part)
        else:
            bridged.append(part)
    return bridged


def _join_romaji(parts: list[str]) -> str:
    out = []
    for part in _bridge_sokuon(parts):
        if not part:
            continue
        if part in "、。？！?!…」』）)":
            out.append(part)
            continue
        if part in "「『（(":
            if out and not out[-1].endswith(" "):
                out.append(" ")
            out.append(part)
            continue
        if out and out[-1] not in "「『（(" and not out[-1].endswith(" "):
            out.append(" ")
        out.append(part)
    return "".join(out).strip()


_SMALL_KANA = set("ぁぃぅぇぉゃゅょゎァィゥェォャュョヮ")
_FORM_LEXICON = None


def form_lexicon() -> dict[str, str]:
    """Headwords and alternate kanji, so 中々 / 適確 keep one reading in an example."""
    global _FORM_LEXICON
    if _FORM_LEXICON is None:
        data = json.loads(VOCAB_PATH.read_text(encoding="utf-8"))
        lex = {}
        for word in data.get("words") or []:
            kana = word.get("kana") or ""
            surface = word.get("word") or ""
            if surface and kana:
                lex.setdefault(surface, kana)
            for alt in word.get("kanjiAlt") or []:
                if alt and kana:
                    lex.setdefault(alt, kana)
        _FORM_LEXICON = lex
    return _FORM_LEXICON


def _merge_small_kana(tokens: list[Token]) -> list[Token]:
    """MeCab splits ちぇいん into ち + ぇいん. Join a small kana back onto the previous kana."""
    merged = []
    index = 0
    while index < len(tokens):
        token = tokens[index]
        nxt = tokens[index + 1] if index + 1 < len(tokens) else None
        if (
            nxt
            and token.surface
            and nxt.surface
            and nxt.surface[0] in _SMALL_KANA
            and not has_kanji(token.surface)
            and not has_kanji(nxt.surface)
        ):
            merged.append(Token(token.surface + nxt.surface))
            index += 2
            continue
        merged.append(token)
        index += 1
    return merged


def annotate_japanese(text: str, lexicon: dict[str, str] | None = None):
    tokens = _merge_small_kana(apply_overrides(parse(text)))
    spanned = place_tokens(text, tokens)
    if spanned is None:
        return [{"t": text}], "", [text]
    tokens = rescue_spans(text, spanned, lexicon or {})
    return annotate_tokens(tokens)


def _peel_cited_word(surface: str, lexicon: set[str]):
    """Split Chinese 用/比 off a cited word MeCab glued on. Keep real words like 見る."""
    if not has_kanji(surface) or not has_kana(surface):
        return None
    for index in range(1, len(surface)):
        prefix, suffix = surface[:index], surface[index:]
        if not has_kanji(prefix) or has_kanji(suffix) or suffix not in lexicon:
            continue
        if surface not in lexicon or prefix == "用":
            return prefix, suffix
    return None


def _trusted_note_token(token: Token, lexicon: set[str]) -> bool:
    """In mixed notes, keep a reading only for kana or a real dictionary word."""
    if token.pos2 == "辞書":
        return True
    if token.surface and all("\u3040" <= ch <= "\u30ff" or ch == "ー" for ch in token.surface):
        return True
    if not has_kana(token.surface):
        return False
    if token.surface in lexicon:
        return True
    lemma = token.features[6] if len(token.features) > 6 else ""
    if lemma and lemma in lexicon:
        return True
    return _okurigana_word(token)


def _okurigana_word(token: Token) -> bool:
    """Keep 暖かい even when it is not a headword. 比さ has only one trailing kana."""
    if token.pos not in {"形容詞", "動詞", "名詞", "副詞"} or not token.hira:
        return False
    surface = token.surface
    end = len(surface)
    while end and ("\u3040" <= surface[end - 1] <= "\u30ff" or surface[end - 1] == "ー"):
        end -= 1
    if len(surface) - end < 2 or end == 0 or not has_kanji(surface[:end]):
        return False
    return align(surface, token.hira) is not None


# Cited words that are not headwords. Romaji is stored when は would otherwise
# be read ha. These are not applied to Chinese.
NOTE_EXTRA = {
    "穿く": ("はく", "haku"),
    "憎い": ("にくい", "nikui"),
    "お冷": ("おひや", "ohiya"),
    "お盆": ("おぼん", "obon"),
    "お祖母さん": ("おばあさん", "obaasan"),
    "生みの親": ("うみのおや", "uminooya"),
    "または": ("または", "matawa"),
}

# Pure-kanji Japanese inside a Chinese note is read only when this exact
# context names it. 「最中」 on the さいちゅう card is the sweet もなか here,
# and is not given the headword reading.
CONTEXT_CITATIONS = [
    ("点心「最中」", "最中", "もなか"),
    ("不是动物「鴨」", "鴨", "かも"),
    ("与「社内」同音", "社内", "しゃない"),
    ("与「車内」同音", "車内", "しゃない"),
    ("读音与「鹿」相同", "鹿", "しか"),
    ("不是「内臓」", "内臓", "ないぞう"),
    ("读音与「普通」相同", "普通", "ふつう"),
    ("比「天気」正式", "天気", "てんき"),
    ("生态习性是「生態」", "生態", "せいたい"),
    ("活的身体是「生体」", "生体", "せいたい"),
    ("常和「豪雨」连用", "豪雨", "ごうう"),
    ("「喫茶店」是咖啡馆", "喫茶店", "きっさてん"),
    ("把压力「発散」出去", "発散", "はっさん"),
    ("翘曲是反る", "反る", "そる"),
    ("その通り是", "通り", "とおり"),
    ("比如英語", "英語", "えいご"),
]

_NOTE_PARTICLE = {"は": ("わ", "wa"), "へ": ("え", "e"), "を": ("お", "o")}


def _is_kana_char(ch: str) -> bool:
    return bool(ch) and ("\u3040" <= ch <= "\u30ff" or ch == "ー")


def _cited_segment(surface: str, kana: str, roma: str = "") -> dict:
    hira = kata_to_hira(kana)
    segment = {"t": surface}
    if hira and hira != kata_to_hira(surface):
        segment["r"] = hira
    piece = roma or (romaji(hira) if hira else "")
    if piece:
        segment["roma"] = piece
    return segment


def _kana_run_segment(run: str, recovered: bool = False) -> dict:
    if run in _NOTE_PARTICLE:
        reading, piece = _NOTE_PARTICLE[run]
        segment = {"t": run, "r": reading, "roma": piece, "particle": True}
        return segment
    segment = _cited_segment(run, kata_to_hira(run))
    if recovered:
        segment["recovered"] = True
    return segment


def _longest_note_word(chars: list[str], index: int, lexicon: dict[str, str]):
    limit = min(len(chars), index + 12)
    for end in range(limit, index, -1):
        surface = "".join(chars[index:end])
        extra = NOTE_EXTRA.get(surface)
        kana = extra[0] if extra else lexicon.get(surface)
        roma = extra[1] if extra else ""
        if not kana:
            continue
        nxt = chars[end] if end < len(chars) else ""
        prev = chars[index - 1] if index else ""
        if not has_kana(surface):
            if len(surface) < 2 or not _is_kana_char(nxt):
                continue
            if prev in "「『" or nxt in "」』":
                continue
        return surface, kana, roma
    return None


def _split_plain(text: str, lexicon: dict[str, str]) -> list[dict]:
    """Pull kana and real cited words out of a MeCab token that swallowed Chinese."""
    chars = list(text)
    segments = []
    index = 0
    while index < len(chars):
        if _is_kana_char(chars[index]):
            end = index + 1
            while end < len(chars) and _is_kana_char(chars[end]):
                end += 1
            segments.append(_kana_run_segment("".join(chars[index:end]), recovered=True))
            index = end
            continue
        found = _longest_note_word(chars, index, lexicon)
        if found:
            surface, kana, piece = found
            segments.append(_cited_segment(surface, kana, piece))
            index += len(surface)
            continue
        previous = segments[-1] if segments else None
        bare = previous is not None and "r" not in previous and "roma" not in previous and not has_kana(previous.get("t") or "")
        if bare:
            previous["t"] += chars[index]
        else:
            segments.append({"t": chars[index]})
        index += 1
    return segments


def _kana_only_segment(segment: dict) -> bool:
    text = segment.get("t") or ""
    return bool(text) and all(_is_kana_char(ch) for ch in text)


def _merge_recovered(segments: list[dict]) -> list[dict]:
    """Join kana that was peeled out of a Chinese note with the kana beside it.
    し and じょう stay apart: both already had readings, so neither is recovered."""
    out = []
    for segment in segments:
        previous = out[-1] if out else None
        join = (
            previous is not None
            and not previous.get("particle")
            and not segment.get("particle")
            and _kana_only_segment(previous)
            and _kana_only_segment(segment)
            and (previous.get("recovered") or segment.get("recovered"))
        )
        if join:
            previous["t"] += segment.get("t") or ""
            previous.pop("r", None)
            previous.pop("roma", None)
            previous["recovered"] = True
            continue
        out.append(segment)
    return out


def _strip_note_flags(segments: list[dict]) -> list[dict]:
    for segment in segments:
        segment.pop("recovered", None)
        segment.pop("particle", None)
    return segments


def _expand_plain_notes(segments: list[dict], lexicon: dict[str, str]) -> list[dict]:
    out = []
    for segment in segments:
        text = segment.get("t") or ""
        if segment.get("r") or segment.get("roma") or not text:
            out.append(segment)
            continue
        pieces = _split_plain(text, lexicon)
        if "".join(piece.get("t") or "" for piece in pieces) != text:
            out.append(segment)
            continue
        out.extend(pieces)
    return out


def _spoken_of(segment: dict) -> str:
    if segment.get("r"):
        return kata_to_hira(segment["r"])
    text = segment.get("t") or ""
    if has_kanji(text):
        return ""
    return kata_to_hira(text)


def _prefer_lexicon_reading(segments: list[dict], lexicon: dict[str, str]) -> list[dict]:
    """被る from MeCab is こうむる. The only headword reading is かぶる."""
    out = []
    index = 0
    while index < len(segments):
        best = None
        acc = ""
        for end in range(index, min(len(segments), index + 6)):
            acc += segments[end].get("t") or ""
            if len(acc) > 12:
                break
            extra = NOTE_EXTRA.get(acc)
            kana = extra[0] if extra else lexicon.get(acc)
            if not kana or not has_kana(acc):
                continue
            spoken = "".join(_spoken_of(segment) for segment in segments[index:end + 1])
            if kata_to_hira(spoken) == kata_to_hira(kana):
                continue
            best = (end, acc, kana, extra[1] if extra else "")
        if best and best[0] > index:
            end, surface, kana, piece = best
            out.append(_cited_segment(surface, kana, piece))
            index = end + 1
            continue
        if best and best[0] == index:
            _end, surface, kana, piece = best
            out.append(_cited_segment(surface, kana, piece))
            index += 1
            continue
        out.append(segments[index])
        index += 1
    return out


def _stamp_citations(note: str, segments: list[dict]) -> list[dict]:
    spans = []
    for anchor, surface, kana in CONTEXT_CITATIONS:
        start = 0
        while True:
            at = note.find(anchor, start)
            if at < 0:
                break
            local = anchor.find(surface)
            if local >= 0:
                spans.append((at + local, at + local + len(surface), surface, kana))
            start = at + len(anchor)
    if not spans:
        return segments
    placed = []
    cursor = 0
    for segment in segments:
        text = segment.get("t") or ""
        placed.append((cursor, cursor + len(text), segment))
        cursor += len(text)
    if "".join(segment.get("t") or "" for _start, _end, segment in placed) != note:
        return segments
    points = {0, len(note)}
    span_map = {}
    for start, end, surface, kana in spans:
        points.add(start)
        points.add(end)
        span_map[start] = (end, surface, kana)
    ordered = sorted(points)
    out = []
    for left, right in zip(ordered, ordered[1:]):
        if left in span_map and span_map[left][0] == right:
            _end, surface, kana = span_map[left]
            out.append(_cited_segment(surface, kana))
            continue
        for start, end, segment in placed:
            if end <= left or start >= right:
                continue
            text = segment.get("t") or ""
            cut_left = max(left, start) - start
            cut_right = min(right, end) - start
            if cut_left == 0 and cut_right == len(text):
                out.append(segment)
            else:
                out.append({"t": text[cut_left:cut_right]})
    return out


def _coalesce_kana_runs(segments: list[dict]) -> list[dict]:
    """A kana citation in a Chinese note is one run: どうやって is douyatte, うしろ is ushiro.

    MeCab splits those runs into どう + やっ + て and うし + ろ. The joined
    romaji then hides the doubled consonant, while each run still shows ya'.
    Chinese, kanji, and punctuation stay on their own segments.
    """
    out = []
    index = 0
    while index < len(segments):
        segment = segments[index]
        text = segment.get("t") or ""
        if not _kana_only(segment) or _is_punct(text):
            out.append(segment)
            index += 1
            continue
        end = index + 1
        while end < len(segments):
            nxt = segments[end].get("t") or ""
            if not _kana_only(segments[end]) or _is_punct(nxt):
                break
            end += 1
        if end == index + 1:
            out.append(segment)
            index = end
            continue
        merged = "".join((segments[i].get("t") or "") for i in range(index, end))
        _pieces, roma, _gaps = annotate_japanese(merged)
        compact = (roma or "").replace(" ", "") or romaji(merged) or ""
        piece = {"t": merged}
        if compact:
            piece["roma"] = compact
        out.append(piece)
        index = end
    return out


def _segment_romaji(segments: list[dict]) -> str:
    """Join a note's readings. Chinese between two citations must not turn そっ + そう into sossou."""
    chunks = []
    buf = []

    def flush() -> None:
        if buf:
            chunks.append(_join_romaji(buf))
            buf.clear()

    for segment in segments:
        text = segment.get("t") or ""
        if segment.get("roma"):
            buf.append(segment["roma"])
        elif _is_punct(text):
            buf.append(text)
        else:
            flush()
    flush()
    return " ".join(chunk for chunk in chunks if chunk).strip()


def annotate_mixed(text: str, lexicon: set[str], readings: dict[str, str] | None = None):
    """Annotate Japanese inside Chinese notes. Chinese kanji are left bare."""
    if not text:
        return [], "", []
    raw = apply_overrides(parse(text))
    spanned = place_tokens(text, raw)
    if spanned is None:
        return [{"t": text}], "", [text]
    tokens = rescue_spans(text, spanned, readings or {})
    flags = [_trusted_note_token(token, lexicon) for token in tokens]
    # 勉強する: the kanji word is its own token and する is entirely kana.
    # Do not attach across 話す, or Chinese 多用 gets the reading たよう.
    for index, token in enumerate(tokens):
        if flags[index] or token.surface not in lexicon or len(token.surface) < 2 or has_kana(token.surface):
            continue
        nxt = tokens[index + 1] if index + 1 < len(tokens) else None
        suru = {"する", "した", "して", "しない", "できる", "します", "させる", "される"}
        glued = bool(nxt) and (nxt.surface in suru or (token.surface + nxt.surface) in lexicon)
        if nxt and flags[index + 1] and glued:
            flags[index] = True
    # Isolated lexicon hits that were marked only by length still include 電話 with no kana neighbor.
    # Keep those; Chinese two-character words are not in the Japanese lexicon often, and coverage
    # review samples the notes. Single kanji stay unmarked.
    segments = []
    romaji_parts = []
    gaps = []
    for token, flag in zip(tokens, flags):
        if not flag:
            if token.surface:
                segments.append({"t": token.surface})
            continue
        # Chinese 用ある / 比さん gets glued to the cited word. If the whole
        # surface is not itself a dictionary word, keep the kanji prefix bare.
        if token.surface.startswith("用") and len(token.surface) > 1 and has_kana(token.surface[1:]) and not has_kanji(token.surface[1:]):
            segments.append({"t": "用"})
            suffix = token.surface[1:]
            segments.append({"t": suffix})
            suffix_roma = romaji(kata_to_hira(suffix))
            if suffix_roma:
                romaji_parts.append(suffix_roma)
            continue
        peeled = _peel_cited_word(token.surface, lexicon)
        if peeled:
            prefix, suffix = peeled
            segments.append({"t": prefix})
            suffix_segments, suffix_roma, suffix_gaps = annotate_japanese(suffix, readings or {})
            segments.extend(suffix_segments)
            if suffix_roma:
                romaji_parts.append(suffix_roma)
            gaps.extend(suffix_gaps)
            continue
        reading = token.hira
        if has_kanji(token.surface) and not reading:
            gaps.append(token.surface)
            segments.append({"t": token.surface})
            continue
        pieces = annotate_surface(token.surface, reading, token.pos)
        segments.extend(pieces)
        spoken = spoken_hira(token.surface, reading, token.pos) if reading else ""
        token_roma = romaji(spoken or reading) if (spoken or reading) else None
        if token_roma:
            romaji_parts.append(token_roma)
        elif _is_punct(token.surface):
            romaji_parts.append(token.surface)
    segments = _merge_plain(segments)
    segments = _merge_recovered(_expand_plain_notes(segments, readings or {}))
    segments = _prefer_lexicon_reading(segments, readings or {})
    segments = _stamp_citations(text, segments)
    segments = _coalesce_kana_runs(_strip_note_flags(_attach_roma(_bridge_sokuon_segments(segments))))
    if "".join(segment.get("t") or "" for segment in segments) != text:
        return _merge_plain(segments), _join_romaji(romaji_parts), gaps
    return segments, _segment_romaji(segments) or _join_romaji(romaji_parts), gaps


def _merge_plain(segments: list[dict]) -> list[dict]:
    merged = []
    for segment in segments:
        plain = "r" not in segment and "roma" not in segment
        previous = merged[-1] if merged else None
        previous_plain = previous is not None and "r" not in previous and "roma" not in previous
        if plain and previous_plain:
            merged[-1] = {"t": previous["t"] + segment["t"]}
        else:
            merged.append(segment)
    return merged


def reading_ok(surface: str, segments: list[dict], expected_hira: str | None = None) -> bool:
    if "".join(segment["t"] for segment in segments) != surface:
        return False
    if expected_hira is None:
        return True
    built = []
    for segment in segments:
        if segment.get("r"):
            built.append(segment["r"])
        else:
            built.append(kata_to_hira(segment["t"]))
    expected = kata_to_hira(expected_hira)
    built_text = "".join(built)
    if built_text == expected:
        return True
    return expected.endswith("は") and built_text == expected[:-1] + "わ"


def _reading_lexicon(data: dict) -> dict[str, str]:
    readings = {}
    blocked = set()

    def add(surface: str, kana: str) -> None:
        if not surface or surface in blocked:
            return
        if surface in readings and readings[surface] != kana:
            blocked.add(surface)
            readings.pop(surface, None)
            return
        readings[surface] = kana

    for word in data["words"]:
        add(word["word"], word["kana"])
        for alt in word.get("kanjiAlt") or []:
            add(alt, word["kana"])
    add("試着", "しちゃく")
    return readings


def annotate_vocab(data: dict) -> list[str]:
    readings = _reading_lexicon(data)
    lexicon = set(readings)
    gaps = []
    for word in data["words"]:
        hira = kata_to_hira(word["kana"])
        head_tokens = parse(word["word"])
        head_pos = head_tokens[0].pos if len(head_tokens) == 1 and head_tokens[0].surface == word["word"] else ""
        word["ruby"] = annotate_surface(word["word"], hira, head_pos)
        word["romaji"] = romaji(spoken_hira(word["word"], hira, head_pos)) or romaji(hira) or word.get("romaji") or ""
        if not reading_ok(word["word"], word["ruby"], hira) or not word["romaji"]:
            gaps.append(f"word:{word['id']}:{word['word']}")
        if has_kanji(word["word"]) and not any(segment.get("r") for segment in word["ruby"]):
            gaps.append(f"word-ruby:{word['id']}:{word['word']}")
        alts = []
        for alt in word.get("kanaAlt") or []:
            alt_tokens = parse(alt)
            alt_pos = alt_tokens[0].pos if len(alt_tokens) == 1 and alt_tokens[0].surface == alt else ""
            alts.append(romaji(spoken_hira(alt, kata_to_hira(alt), alt_pos)) or "")
        if alts:
            word["kanaAltRomaji"] = alts
            if any(not item for item in alts):
                gaps.append(f"kanaAlt:{word['id']}")
        kanji_ruby = []
        for alt in word.get("kanjiAlt") or []:
            alt_tokens = parse(alt)
            alt_pos = alt_tokens[0].pos if len(alt_tokens) == 1 and alt_tokens[0].surface == alt else ""
            pieces = annotate_surface(alt, hira, alt_pos)
            if not reading_ok(alt, pieces, hira):
                pieces = [{"t": alt}]
                gaps.append(f"kanjiAlt:{word['id']}:{alt}")
            kanji_ruby.append(pieces)
        if kanji_ruby:
            word["kanjiAltRuby"] = kanji_ruby
        segments, roma, sentence_gaps = annotate_japanese(word["example"]["ja"], readings)
        word["example"]["ruby"] = segments
        word["example"]["romaji"] = roma
        if "".join(segment["t"] for segment in segments) != word["example"]["ja"]:
            gaps.append(f"example-surface:{word['id']}")
        if sentence_gaps:
            gaps.append(f"example:{word['id']}:{','.join(sentence_gaps)}")
        if word.get("note"):
            note_segments, note_roma, note_gaps = annotate_mixed(word["note"], lexicon, readings)
            word["noteRuby"] = note_segments
            word["noteRomaji"] = note_roma
            if "".join(segment["t"] for segment in note_segments) != word["note"]:
                gaps.append(f"note-surface:{word['id']}")
            gaps.extend(f"note:{word['id']}:{item}" for item in note_gaps)
    for group in data["groups"]:
        title_segments, title_roma, title_gaps = annotate_mixed(group.get("title") or "", lexicon, readings)
        group["titleRuby"] = title_segments
        group["titleRomaji"] = title_roma
        note_segments, note_roma, note_gaps = annotate_mixed(group.get("note") or "", lexicon, readings)
        group["noteRuby"] = note_segments
        group["noteRomaji"] = note_roma
        gaps.extend(f"group:{group['id']}:{item}" for item in title_gaps + note_gaps)
        if "".join(segment["t"] for segment in title_segments) != (group.get("title") or ""):
            gaps.append(f"group-title:{group['id']}")
        if "".join(segment["t"] for segment in note_segments) != (group.get("note") or ""):
            gaps.append(f"group-note:{group['id']}")
    data["meta"]["reading"] = {
        "furigana": "dictionary kana for headwords; MeCab IPAdic for sentences, with spoken overrides",
        "romaji": "mora Hepburn: ou/oo/ei stay split, choonpu repeats a vowel, sokuon doubles, ん is n or n'",
        "particles": {"は": "わ", "へ": "え", "を": "お"},
        "lexicalWa": "こんにちは、こんばんは、では、または、実は and the same part-of-speech pattern",
    }
    return gaps


def main() -> None:
    data = json.loads(VOCAB_PATH.read_text())
    before = [(word["id"], word["rank"], word["gloss"], word["example"]["ja"], word["example"]["zh"]) for word in data["words"]]
    group_ids = [(group["id"], list(group["wordIds"])) for group in data["groups"]]
    gaps = annotate_vocab(data)
    after = [(word["id"], word["rank"], word["gloss"], word["example"]["ja"], word["example"]["zh"]) for word in data["words"]]
    if before != after or group_ids != [(group["id"], list(group["wordIds"])) for group in data["groups"]]:
        raise SystemExit("annotate_vocab changed a preserved field")
    VOCAB_PATH.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"words {len(data['words'])} gaps {len(gaps)}")
    for gap in gaps[:80]:
        print(gap)
    if gaps:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
