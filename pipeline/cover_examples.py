"""Fill one example for each displayed form that does not have one yet.

Checked, predicate, and dictionary sentences already on the item stay as they
are. This pass does not invent a single 明日 / あまり / もう / てから line.
It reuses the card's own scene when the predicate really is this word, and
otherwise writes a short sentence for this gloss. If that sentence would be
unnatural, the form stays visible and the gap is counted.
"""

import json
import re
from pathlib import Path

from forms import _can_cut, _finish_sample, _is_kanji, _split_punct

ROOT = Path(__file__).resolve().parents[1]
VOCAB_PATH = ROOT / "web" / "data" / "vocab.json"

PARTICLES = (
    "から", "まで", "より", "って", "では", "には", "とは", "へは",
    "を", "に", "で", "へ", "と", "は", "が", "も", "や", "の", "ね", "よ", "か", "、",
)
TIME_WORDS = (
    "今日", "昨日", "明日", "来年", "去年", "今年", "毎日", "毎週",
    "今朝", "今夜", "今月", "来月", "先週", "来週", "今度", "最近", "いつも",
)
SOFT_REST = {"", "ね", "よ", "か", "かな", "よな"}
SHORT_DANGER = {"ない", "て", "た", "だ", "な", "る", "い"}
BANNED_ZH = (
    "明天这么说", "不太这样", "已经这样了", "这样之后", "这样，然后",
    "修饰后面的人", "每天这么做", "昨天是这样",
)
UNPLEASANT = ("冷", "热", "痛", "吵", "脏", "难", "累", "忙", "贵", "危险", "远", "慢", "苦", "臭", "暗", "窄", "重", "硬", "咸", "辣", "酸", "饿", "烦", "怕", "差", "坏", "严", "苦")
PLEASANT = ("好", "安静", "方便", "开心", "漂亮", "干净", "近", "快", "亮", "甜", "暖和", "凉快", "简单", "安全", "舒服", "美", "香", "软", "轻", "新", "强")
STATIVE = ("有", "在", "需要", "知道", "懂", "会", "能", "像", "是", "存在", "要", "属于", "符合", "合适", "值")
CHANGE = ("变成", "变", "成为", "成", "开始", "结束", "消失")
MOVE = ("去", "来", "回", "到", "返回", "出发")
GIVE = ("给", "送", "借", "教", "传")
# する nouns whose gloss does not make a natural 「今天要X」 sentence.
SURU_SKIP = {
    "关系", "意思", "结果", "存在", "战争", "预定", "功能", "计划", "限定", "纪念",
    "相关", "印象", "希望", "教育", "服务", "设计", "经验", "合同", "代表", "选举",
    "设施", "意识", "可能", "必要", "问题", "理由", "原因", "影响", "目的", "状态",
    "情况", "事实", "感觉", "形象", "机会", "条件", "效果", "诞生", "代表", "权利",
    "义务", "责任", "意味", "资格", "立场", "态度", "性格", "性质", "能力", "价值",
    "价格", "费用", "利益", "损害", "危险", "安全", "自由", "和平", "文化", "历史",
    "政治", "经济", "社会", "自然", "科学", "技术", "艺术", "文学", "音乐", "体育",
}

# Sentences written for a specific form. source "reviewed" — a person wrote these.
# They are not a review of the other generated lines.
HAND = {
    ("j1529520", "nai"): ("今日は時間がなくない。", "今天不是没有时间。"),
    ("j1529520", "past"): ("昨日は時間がなかった。", "昨天没有时间。"),
    ("j1529520", "te"): ("時間がなくて、今日は行けません。", "没有时间，所以今天去不成。"),
    ("j1529520", "write"): ("今日は時間が無い。", "今天没有时间。"),
}

# Readings that are real in a set phrase, and wrong if pasted onto 三時 / 四時.
READING_FIXED = {
    ("三", "み"): ("みっか休みます。", "休息三天。"),
    ("四", "し"): ("しがつは暖かいです。", "四月很暖和。"),
    ("九", "く"): ("くがつに学校が始まります。", "九月开学。"),
    ("七", "しち"): ("しちがつに海へ行きます。", "七月去海边。"),
    ("十", "とお"): ("りんごがとおあります。", "有十个苹果。"),
    ("てる", "でる"): ("今、水を飲んでる。", "现在正在喝水。"),
    ("ねえ", "ね"): ("ね、ちょっと聞いて。", "呐，听我说一下。"),
    ("ああ", "あー"): ("あー、そうなんですね。", "啊，是这样啊。"),
    ("まあ", "まー"): ("まー、それでいいです。", "好了，那就这样吧。"),
    ("さぁ", "さあ"): ("さあ、行こう。", "来吧，走吧。"),
    ("さぁ", "さー"): ("さー、始めるよ。", "来，开始了。"),
    ("今日", "こんにち"): ("こんにち、学校は休みです。", "今天学校放假。"),
}

# Frequent する nouns whose card sentence is not already 「する」.
SURU_HAND = {
    ("j1304970", "polite"): ("今日も仕事します。", "今天也工作。"),
    ("j1304970", "suru"): ("今日も仕事する。", "今天也工作。"),
    ("j2036870", "polite"): ("一つお願いします。", "有一件事想拜托。"),
    ("j2036870", "suru"): ("一つお願いする。", "有一件事想拜托。"),
    ("j1306200", "polite"): ("この部屋を使用します。", "使用这个房间。"),
    ("j1306200", "suru"): ("この部屋を使用する。", "使用这个房间。"),
    ("j1406150", "polite"): ("その店はまだ存在します。", "那家店还在。"),
    ("j1406150", "suru"): ("その店はまだ存在する。", "那家店还在。"),
    ("j1156800", "polite"): ("この言葉は何を意味しますか。", "这个词是什么意思？"),
    ("j1156800", "suru"): ("この言葉は何を意味するのか。", "这个词是什么意思？"),
    ("j1215810", "polite"): ("この話は前の話と関係します。", "这件事和之前的事有关联。"),
    ("j1215810", "suru"): ("この話は前の話と関係する。", "这件事和之前的事有关联。"),
}

INDEX = {}
SKIPS = []


def sense_of(gloss):
    text = (gloss or "").strip()
    for sep in ("；", ";", "（", "(", "，"):
        if sep in text:
            text = text.split(sep, 1)[0]
    text = text.strip()
    return text[:12]


def prepare(words):
    """Build the gloss index used to name objects in a reused scene."""
    global INDEX, SKIPS
    SKIPS = []
    index = {}
    for word in words:
        sense = sense_of(word.get("gloss") or "")
        if not sense:
            continue
        surface = word.get("word") or ""
        if surface and surface not in index:
            index[surface] = sense
        kana = word.get("kana") or ""
        if kana and kana == surface and kana not in index:
            index[kana] = sense
    INDEX = index


def _skip(word, item, reason):
    SKIPS.append({
        "id": word.get("id") or "",
        "word": word.get("word") or "",
        "rank": word.get("rank") or 0,
        "pos": word.get("pos") or "",
        "kind": item.get("kind") or "",
        "surface": item.get("surface") or "",
        "reason": reason,
    })


def _bare(text):
    return (text or "").rstrip("。！？!?…").strip()


def _stative(sense, pos):
    if pos in {"i-adj", "na-adj", "n"}:
        return True
    if not sense:
        return False
    if sense.startswith(("不", "没")):
        return True
    return any(sense == item or sense.startswith(item) for item in STATIVE)


def _change(sense):
    return any(sense == item or sense.startswith(item) for item in CHANGE)


def can_cut_scene(prefix, surface):
    if surface in SHORT_DANGER and prefix.endswith(("か", "っ", "ん")):
        return False
    if _can_cut(prefix, surface):
        return True
    if not prefix:
        return True
    if any(prefix.endswith(token) for token in TIME_WORDS) and surface and _is_kanji(surface[0]):
        return True
    if prefix.endswith("く") and surface in {
        "なる", "する", "なります", "します", "なった", "した", "なって", "して",
        "ならない", "しない", "ならないです", "なったり",
    }:
        return True
    return False


def _find_span(text, surface):
    start = 0
    while True:
        index = text.find(surface, start)
        if index < 0:
            return -1
        if can_cut_scene(text[:index], surface):
            return index
        start = index + 1


def _shapes(word, pack):
    shapes = []
    seen = set()

    def add(text):
        if text and text not in seen:
            seen.add(text)
            shapes.append(text)

    for item in pack.get("items") or []:
        if item.get("kind") in {"write", "read"}:
            continue
        add(item.get("surface"))
        add(item.get("kana"))
    add(word.get("word"))
    add(word.get("kana"))
    for item in pack.get("items") or []:
        kana = item.get("kana") or ""
        surface = item.get("surface") or ""
        if item.get("kind") in {"masu", "polite"} and kana.endswith("ます"):
            stem = kana[:-2]
            written = surface[:-2] if surface.endswith("ます") else ""
            for tail in ("ました", "ません", "ましょう", "ましたね", "ませんでした"):
                add(stem + tail)
                if written:
                    add(written + tail)
        if item.get("kind") == "te":
            for tail in ("ください", "下さい", "から", "います", "いる", "いた"):
                add(kana + tail)
                if surface != kana:
                    add(surface + tail)
    if (word.get("pos") == "suru") and not (word.get("word") or "").endswith("する"):
        head = word.get("word") or ""
        for tail in ("する", "します", "した", "して", "しない", "している", "してる", "しません", "しました"):
            add(head + tail)
    shapes.sort(key=len, reverse=True)
    return shapes


def _shape_class(shape):
    if shape.endswith(("ください", "下さい", "なさい", "ましょう")):
        return "request"
    if shape.endswith(("ませんでした", "なかった", "くない", "じゃない", "ません", "ない")):
        return "neg"
    if shape.endswith(("ました", "でした", "だった", "かった")) or (
        shape.endswith(("った", "いた", "いだ", "した", "んだ", "た")) and not shape.endswith("です")
    ):
        return "past"
    if shape.endswith(("て", "で")) and not shape.endswith("です"):
        return "te"
    return "aff"


def _morphology_neg(sentence, surface):
    for ending in ("ませんでした", "なかった", "くない", "じゃない", "ません", "ない"):
        if ending in sentence and ending not in (surface or ""):
            return True
    return False


def _candidate_texts(word, pack):
    rows = []
    for kind in ("masu", "polite", "dict", "suru"):
        for item in pack.get("items") or []:
            sample = item.get("sample")
            if item.get("kind") == kind and sample and sample.get("speak") and sample.get("zh"):
                rows.append((sample["speak"], sample["zh"]))
    example = word.get("example") or {}
    if example.get("ja") and example.get("zh"):
        rows.append((example["ja"], example["zh"]))
    return rows


def _match_shape(sentence, shapes):
    """Prefer the predicate at the end of the sentence over an earlier shorter hit."""
    body, punct = _split_punct(sentence)
    best = None
    for shape in shapes:
        start = 0
        while True:
            index = body.find(shape, start)
            if index < 0:
                break
            start = index + 1
            if not can_cut_scene(body[:index], shape):
                continue
            rest = body[index + len(shape):]
            final = 1 if rest in SOFT_REST or (rest.startswith(("ね", "よ", "か")) and len(rest) <= 2) else 0
            score = (final, len(shape), index)
            if best is None or score > best[0]:
                best = (score, index, shape, rest, punct)
    if not best:
        return None
    _score, index, shape, rest, punct = best
    return {
        "prefix": body[:index],
        "shape": shape,
        "rest": rest,
        "punct": punct or "。",
        "class": _shape_class(shape),
    }


def _following_noun(rest):
    if rest.startswith("な"):
        rest = rest[1:]
    noun = []
    for char in rest:
        if char in "。、！？!?ねよかをにでへがはもやとだの":
            break
        if char == "で" or char == "す":
            break
        noun.append(char)
    text = "".join(noun).strip()
    if not text or len(text) > 12:
        return ""
    return text


def _salvage_prefix(sentence):
    body, _punct = _split_punct(sentence)
    index = body.rfind("を")
    if index < 0:
        return ""
    start = max(body.rfind("、", 0, index), body.rfind("。", 0, index), body.rfind(" ", 0, index))
    chunk = body[start + 1:index + 1]
    if not (1 < len(chunk) <= 16):
        return ""
    if not can_cut_scene("", chunk[:1]):
        return ""
    return chunk


def find_scene(word, pack, texts=None):
    shapes = _shapes(word, pack)
    texts = texts if texts is not None else _candidate_texts(word, pack)
    head = word.get("word") or ""
    for sentence, chinese in texts:
        matched = _match_shape(sentence, shapes)
        if not matched:
            continue
        matched["zh"] = chinese
        matched["sentence"] = sentence
        rest = matched["rest"]
        if rest in SOFT_REST or rest == "":
            matched["mode"] = "predicate"
            return matched
        if rest.startswith(("ね", "よ", "か")) and len(rest) <= 2:
            matched["mode"] = "predicate"
            return matched
        noun = _following_noun(rest)
        if noun in {"いい", "よい", "ない"} or (noun.endswith("い") and not any(_is_kanji(ch) for ch in noun) and len(noun) <= 4):
            noun = ""
        if noun and rest[0] not in "ねよかをにでへがはもやと、。":
            adjective = word.get("pos") in {"i-adj", "na-adj"}
            if adjective:
                matched["mode"] = "modifier"
                matched["noun"] = noun
                return matched
    for sentence, chinese in texts:
        prefix = _salvage_prefix(sentence)
        if prefix and head and head in prefix:
            continue
        if prefix:
            return {
                "mode": "object",
                "prefix": prefix,
                "shape": "",
                "rest": "",
                "punct": "。",
                "class": "aff",
                "zh": chinese,
                "sentence": sentence,
            }
    return None


def _longest_word(text, skip):
    best = ""
    best_zh = ""
    limit = min(len(text), 12)
    for size in range(limit, 0, -1):
        piece = text[:size]
        if piece in skip or piece in PARTICLES:
            continue
        gloss = INDEX.get(piece)
        if gloss:
            return piece, gloss
    return best, best_zh


def gloss_parts(text, skip):
    """Turn a short Japanese prefix into content words and particles."""
    skip = set(skip or ())
    parts = []
    index = 0
    while index < len(text):
        if text[index] in " 「」『』（）()　":
            index += 1
            continue
        particle = ""
        for item in PARTICLES:
            if text.startswith(item, index):
                particle = item
                break
        word, gloss = _longest_word(text[index:], skip)
        if word and (not particle or len(word) >= len(particle)):
            parts.append(("w", word, gloss))
            index += len(word)
            continue
        if particle:
            parts.append(("p", particle, ""))
            index += len(particle)
            continue
        return None
    return _join_words(_fold_no(parts))


def _join_words(parts):
    """その店 is one noun phrase, not two slots."""
    joined = []
    pending = None
    for part in parts:
        if part[0] == "w":
            if pending:
                pending = ("w", pending[1] + part[1], pending[2] + part[2])
            else:
                pending = part
            continue
        if pending:
            joined.append(pending)
            pending = None
        joined.append(part)
    if pending:
        joined.append(pending)
    return joined


def _fold_no(parts):
    folded = []
    index = 0
    while index < len(parts):
        if (
            index + 2 < len(parts)
            and parts[index][0] == "w"
            and parts[index + 1][0] == "p"
            and parts[index + 1][1] == "の"
            and parts[index + 2][0] == "w"
        ):
            folded.append(("w", parts[index][1] + "の" + parts[index + 2][1], parts[index][2] + "的" + parts[index + 2][2]))
            index += 3
            continue
        folded.append(parts[index])
        index += 1
    return folded


def _slots(parts):
    slots = {"obj": "", "target": "", "place": "", "subject": ""}
    for index, part in enumerate(parts):
        if part[0] != "p" or index == 0 or parts[index - 1][0] != "w":
            continue
        noun = parts[index - 1][2]
        particle = part[1]
        if particle == "を":
            slots["obj"] = noun
        elif particle in {"に", "へ"}:
            slots["target"] = noun
        elif particle == "で":
            slots["place"] = noun
        elif particle in {"が", "は"}:
            slots["subject"] = noun
    return slots


def _core(sense, slots, polarity):
    place = f"在{slots['place']}" if slots["place"] else ""
    subject = slots["subject"]
    obj = slots["obj"]
    if sense in {"有", "在"} and (slots["subject"] or slots["place"] or slots["target"]):
        loc = slots["target"] or slots["place"]
        thing = slots["subject"] or obj
        if sense == "有":
            base = f"{loc}有{thing}" if loc else f"有{thing}"
        else:
            base = f"{thing}在{loc}" if loc and thing else (f"{thing}在" if thing else f"在{loc}")
    elif obj:
        verb = sense
        if polarity == "neg" and sense.endswith("到") and len(sense) >= 2:
            verb = sense[:-1] + "不到"
        if subject:
            base = f"{subject}{verb}{obj}"
        else:
            base = place + f"{verb}{obj}"
        if subject:
            base = place + base
    elif slots["target"]:
        if sense in MOVE or sense.startswith(("去", "来", "回")):
            base = place + f"{sense}{slots['target']}"
        elif sense in {"见", "见面", "说", "问", "聊", "商量"} or sense.startswith("见"):
            who = f"{subject}和{slots['target']}" if subject else f"和{slots['target']}"
            base = place + f"{who}{sense}"
        else:
            return ""
    elif subject:
        base = f"{place}{subject}{sense}"
    elif place:
        base = f"{place}{sense}"
    else:
        return ""
    if polarity == "neg":
        if sense.endswith("到") and len(sense) >= 2 and "不到" in base:
            return base
        if sense and sense in base and not sense.startswith(("不", "没")):
            return base.replace(sense, "不" + sense, 1)
        return ""
    if polarity == "past":
        if _stative(sense, "") or sense.startswith(("不", "没")):
            return "当时" + base
        if sense and sense in base and f"{sense}了" not in base and not sense.startswith(("不", "没")):
            return base.replace(sense, sense + "了", 1)
        if "了" not in base:
            return base + "了"
        return base
    return base


def compose_zh(prefix, sense, polarity, skip):
    parts = gloss_parts(prefix, skip)
    if not parts:
        return ""
    text = _core(sense, _slots(parts), polarity)
    if not text:
        return ""
    return text + "。"


def _degree(sense):
    if not sense or sense.startswith(("很", "太", "真", "不", "没", "非常", "比较", "有点", "挺")):
        return sense
    return "很" + sense


def _as_statement(zh):
    """A request's Chinese should not stay on a statement."""
    if not zh:
        return zh
    text = zh.replace("请", "").replace("一下", "")
    text = text.replace("。。", "。")
    return text


def _shift_prefix(prefix):
    if any(token in prefix for token in ("明日", "あした", "あす", "来月", "来年", "来週", "来周")):
        return None
    changed = False
    for src, dst in (("今日", "昨日"), ("きょう", "きのう")):
        if src in prefix:
            prefix = prefix.replace(src, dst)
            changed = True
    return prefix, changed


def _te_tail(sense, pos, prefix=""):
    if pos in {"i-adj", "na-adj"}:
        if any(item in (sense or "") for item in UNPLEASANT):
            return "、家にいます。", "，所以先待在家里。"
        if any(item in (sense or "") for item in PLEASANT):
            return "、出かけます。", "，所以出门。"
        return "、予定を変えます。", "，所以改一下安排。"
    if any(item in (sense or "") for item in ("吃", "喝", "食", "饮", "飲")):
        return "、片付けます。", "，然后收拾一下。"
    if any(item in (sense or "") for item in MOVE):
        return "、連絡します。", "，再联系。"
    if any(item in (sense or "") for item in ("说", "写", "读", "看", "听", "问", "話", "書")):
        return "、確認します。", "，再确认一下。"
    if any(item in (sense or "") for item in GIVE):
        return "、礼を言います。", "，然后道谢。"
    if any(item in (sense or "") for item in ("死", "杀", "殺", "亡", "失败", "失敗", "壊", "忘")):
        return "、そこで終わりです。", "，到这里就结束了。"
    if "变" in (sense or "") or (sense or "").startswith("成"):
        return "、過ごしやすくなります。", "，就舒服多了。"
    if "を" in (prefix or ""):
        return "、終わります。", "，就做完了。"
    return "、次へ進みます。", "，然后继续。"


def _negate(zh, sense):
    if not zh:
        return ""
    if sense.startswith(("不", "没")):
        if f"很{sense}" in zh:
            return zh.replace(f"很{sense}", f"并不是{sense}", 1)
        if sense in zh:
            index = zh.find(sense)
            return zh[:index] + "并不是" + zh[index:]
        return f"并不是{sense}。"
    if sense.startswith("非常") and sense in zh:
        return zh.replace(sense, "不是" + sense, 1)
    if ("不" in sense[1:] or "没" in sense[1:] or sense.endswith("不到")) and sense:
        if sense in zh:
            return zh.replace(sense, "并不是" + sense, 1)
        return f"并不是{sense}。"
    if sense and sense in zh:
        index = zh.find(sense)
        prev = zh[index - 1] if index else ""
        if prev in "请請":
            return ""
        if prev in "不没别未":
            return zh
        for marker in ("真的很", "真的", "有点", "有点儿", "比较", "太", "很", "真"):
            if zh[index - len(marker):index] == marker:
                return zh[:index - len(marker)] + "不" + zh[index:]
        return zh[:index] + "不" + zh[index:]
    if "就" in zh:
        index = zh.find("就")
        if zh.startswith("不会", index + 1) or zh.startswith("不", index + 1):
            return zh
        return zh[:index + 1] + "不会" + zh[index + 1:]
    return ""


def _to_present(zh, sense, from_past):
    if sense and f"{sense}了" in zh:
        zh = zh.replace(f"{sense}了", sense, 1)
    if from_past and zh.endswith("了。"):
        zh = zh[:-2] + "。"
    return zh


def _invert_existence(zh):
    """A negative existence line flipped back to the affirmative."""
    for src, dst in (("已经不在了", "还在"), ("已经不在", "还在"), ("不在了", "还在")):
        if src in zh:
            return zh.replace(src, dst, 1)
    return ""


def _to_positive(zh, sense):
    if sense and f"不{sense}" in zh:
        return zh.replace(f"不{sense}", sense, 1)
    if sense and f"没{sense}" in zh:
        return zh.replace(f"没{sense}", sense, 1)
    if sense and f"并不是{sense}" in zh:
        return zh.replace(f"并不是{sense}", sense, 1)
    return ""


def _to_past(zh, sense, pos, shifted):
    if shifted:
        zh = zh.replace("今天", "昨天").replace("今日", "昨天").replace("明天", "昨天")
    stative = _stative(sense, pos)
    if stative or pos in {"i-adj", "na-adj"}:
        if shifted and "昨天" not in zh and "当时" not in zh:
            zh = "昨天" + _bare(zh) + "。"
        elif not shifted and "昨天" not in zh and "当时" not in zh and "刚才" not in zh and pos in {"i-adj", "na-adj"}:
            zh = "昨天" + _bare(zh) + "。"
        return zh
    if sense and len(sense) >= 2 and sense in zh and f"{sense}了" not in zh:
        index = zh.find(sense)
        if index == 0 or zh[index - 1] not in "不没":
            return zh[:index] + sense + "了" + zh[index + len(sense):]
    if "了" in zh:
        return zh
    if zh:
        return _bare(zh) + "了。"
    return ""


def _polarity_zh(scene, item, sense, pos, skip):
    kind = item["kind"]
    source = scene.get("class") or "aff"
    base = scene.get("zh") or ""
    reuse = scene.get("mode") == "predicate" and source != "request"
    if kind in {"masu", "polite", "dict", "suru"}:
        if reuse and source == "aff":
            return base
        if reuse and source == "past":
            text = _to_present(base, sense, True)
            return text if "了" not in text or (sense and f"{sense}了" not in text) else _to_present(base, sense, True)
        if reuse and source == "neg":
            turned = _to_positive(base, sense) or _invert_existence(base)
            if turned:
                return _to_present(turned, sense, False)
        if reuse and source == "te":
            return _as_statement(_to_present(base, sense, False))
        return compose_zh(scene.get("prefix") or "", sense, "aff", skip)
    if kind == "nai":
        if reuse and source == "neg":
            return base
        if reuse:
            present = base if source == "aff" else _to_present(base, sense, source == "past")
            if source == "neg":
                present = _to_positive(base, sense) or present
            text = _negate(present, sense)
            if text:
                return text
        return compose_zh(scene.get("prefix") or "", sense, "neg", skip)
    if kind in {"ta", "past"}:
        shifted = bool(scene.get("time_shifted"))
        if reuse and source == "past" and not shifted:
            return base
        if reuse:
            present = base
            if source == "past" and shifted:
                present = _to_present(base, sense, True)
            if source == "neg":
                present = _to_positive(base, sense) or _invert_existence(base) or present
            text = _to_past(present if not (source == "past" and not shifted) else base, sense, pos, shifted)
            if text:
                return text
        return compose_zh(scene.get("prefix") or "", sense, "past", skip)
    if kind == "te":
        present = base if source == "aff" and reuse else ""
        if not present and reuse and source == "past":
            present = _to_present(base, sense, True)
        if not present and reuse and source == "neg":
            present = _to_positive(_to_present(base, sense, False), sense)
        if not present:
            present = compose_zh(scene.get("prefix") or "", sense, "aff", skip)
        return present
    if kind == "ren":
        if sense.startswith(("不", "没")):
            return f"还是{sense}的好。"
        return f"还是{sense}一些好。"
    return ""


def word_negation(sense):
    return sense in {"不", "没", "没有"}


def _accept(ja, zh, item, aff_zh):
    surface = item.get("surface") or ""
    if not ja or not zh or surface not in ja:
        return False
    if zh == ja or len(ja) > 80 or len(zh) > 70:
        return False
    surface = item.get("surface") or ""
    if surface and re.search(r"[むるくすつぬぶぐ]は" + re.escape(surface), ja or ""):
        return False
    if any(piece in zh for piece in ("很很", "不非常", "不难以", "难以了", "可是电", "和突然", "不到底", "要不变", "不找到", "电不", "好很", "不做不到")):
        return False
    if "昨天" in zh and "昨日" not in ja and "きのう" not in ja:
        return False
    if "明天" in zh and "明日" not in ja and "あした" not in ja and "あす" not in ja:
        return False
    if "要不变" in zh or "今天要不变" in zh:
        return False
    for phrase in BANNED_ZH:
        if phrase in zh:
            return False
    kind = item["kind"]
    if kind == "nai":
        if not any(mark in zh for mark in ("不", "没", "别", "未", "并非")):
            return False
    if kind in {"ta", "past"} and item.get("kind") == "past":
        # Adjective past is not the change reading 「了」 pasted onto the present line.
        if aff_zh and _bare(zh) == _bare(aff_zh) + "了":
            return False
    return True


def _aff_zh(pack):
    for kind in ("masu", "polite", "dict", "suru"):
        for item in pack.get("items") or []:
            sample = item.get("sample")
            if item.get("kind") == kind and sample and sample.get("zh"):
                return sample["zh"]
    return ""


def _hand(word, item):
    row = HAND.get((word.get("id"), item.get("kind"), item.get("surface")))
    if row is None:
        row = SURU_HAND.get((word.get("id"), item.get("kind")))
    if row is None:
        row = HAND.get((word.get("id"), item.get("kind")))
    if not row:
        return None
    ja, zh = row
    if item.get("surface") not in ja:
        return None
    return ja, zh, "reviewed"


def _fresh(word, item, sense, pos):
    surface = item.get("surface") or ""
    kind = item.get("kind") or ""
    gloss = word.get("gloss") or ""
    if not surface or not sense:
        return None
    if pos in {"aux", "suf", "prt", "conj", "exp", "int"}:
        return None
    if "…" in gloss or "..." in gloss:
        return None
    if kind == "nai" and len(sense) >= 4 and pos not in {"verb", "suru"}:
        return None
    if pos == "suru" and sense in SURU_SKIP:
        return None
    if pos == "n" or (kind == "polite" and surface.endswith("です") and pos == "n"):
        return f"{word.get('word')}です。", f"是{sense}。"
    if kind == "ren":
        if sense.startswith(("不", "没")):
            return f"{surface}ほうがいいです。", f"还是{sense}的好。"
        return f"{surface}ほうがいいです。", f"还是{sense}一些好。"
    if pos in {"i-adj", "na-adj"}:
        if kind in {"polite", "dict"}:
            if pos == "na-adj" and kind == "dict":
                ja = f"ここは{surface}だ。"
            elif kind == "dict":
                ja = f"今日は{surface}。"
            else:
                ja = f"今日は{surface}。"
            if sense.startswith(("不", "没")):
                return ja, f"今天{sense}。"
            return ja, f"今天{_degree(sense)}。"
        if kind == "nai":
            if sense.startswith(("不", "没")) or sense in {"不", "没有", "没"}:
                return f"今日は{surface}。", f"今天并不是{sense}。"
            return f"今日は{surface}。", f"今天不{sense}。"
        if kind == "past":
            if sense.startswith(("不", "没")):
                return f"昨日は{surface}。", f"昨天{sense}。"
            return f"昨日は{surface}。", f"昨天{_degree(sense)}。"
        if kind == "te":
            tail_ja, tail_zh = _te_tail(sense, pos)
            base = sense if sense.startswith(("不", "没")) else _degree(sense)
            return f"{surface}{tail_ja}", f"{base}{tail_zh}"
    if pos == "verb" or kind in {"masu", "nai", "ta", "te", "dict"}:
        if kind in {"masu", "dict", "polite"}:
            return f"今日は{surface}。", f"今天要{sense}。"
        if kind == "nai":
            if sense.startswith(("不", "没")):
                return f"今日は{surface}。", f"今天并不是{sense}。"
            return f"今日は{surface}。", f"今天不{sense}。"
        if kind in {"ta", "past"}:
            if _stative(sense, pos):
                return f"昨日は{surface}。", f"昨天{sense}。"
            return f"昨日は{surface}。", f"昨天{sense}了。"
        if kind == "te":
            tail_ja, tail_zh = _te_tail(sense, pos)
            return f"{surface}{tail_ja}", f"{sense}{tail_zh}"
    if pos == "suru":
        return f"今日、{surface}。", f"今天要{sense}。"
    if kind == "polite" and surface.endswith("です"):
        return f"{surface}。", f"是{sense}。"
    return None


def _extends_form(rest):
    """The shorter surface is only the stem of a longer form in this sentence."""
    return rest.startswith((
        "です", "ます", "ました", "ません", "だ", "だった", "じゃない",
        "ない", "かった", "くない", "くて", "ました", "て", "た", "で",
    ))


def _reuse_whole(sentence, chinese, item):
    surface = item.get("surface") or ""
    body, _punct = _split_punct(sentence)
    index = _find_span(body, surface)
    if index < 0:
        return False
    if _extends_form(body[index + len(surface):]):
        return False
    if item["kind"] in {"masu", "polite", "dict", "suru", "ren"} and _morphology_neg(sentence, surface):
        return False
    if item["kind"] in {"ta", "past"} and _shape_class(surface) not in {"past"} and not surface.endswith(("た", "だ")):
        return False
    if item["kind"] == "nai" and surface not in sentence:
        return False
    if not chinese:
        return False
    return True


def _render(scene, item, sense, pos, skip):
    kind = item["kind"]
    surface = item["surface"]
    if scene.get("mode") == "modifier":
        noun = scene.get("noun") or ""
        noun_zh = INDEX.get(noun) or ""
        if kind == "ren":
            return f"{surface}ほうがいいです。", (f"还是{sense}的好。" if sense.startswith(("不", "没")) else f"还是{sense}一些好。")
        if pos == "na-adj" and kind == "dict":
            ja = f"{noun}は{surface}だ。"
        elif kind in {"ta", "past"}:
            ja = f"昨日は{noun}が{surface}。" if pos == "i-adj" else f"昨日、{noun}は{surface}。"
        elif kind == "te":
            tail_ja, _tail_zh = _te_tail(sense, pos)
            ja = f"{noun}が{surface}{tail_ja}" if pos == "i-adj" else f"{noun}は{surface}{tail_ja}"
        else:
            ja = f"{noun}が{surface}。" if pos == "i-adj" else f"{noun}は{surface}。"
        if noun_zh:
            if kind == "nai":
                zh = f"{noun_zh}并不是{sense}。" if sense.startswith(("不", "没")) or sense in {"不", "没有"} else f"{noun_zh}不{sense}。"
            elif kind in {"ta", "past"}:
                zh = f"昨天{noun_zh}{sense}。" if sense.startswith(("不", "没", "很", "非常")) else f"昨天{noun_zh}{_degree(sense)}。"
            elif kind == "te":
                _tail_ja, tail_zh = _te_tail(sense, pos)
                base = f"{noun_zh}{sense}" if sense.startswith(("不", "没", "很", "非常")) else f"{noun_zh}{_degree(sense)}"
                zh = f"{base}{tail_zh}"
            else:
                zh = f"{noun_zh}{sense}。" if sense.startswith(("不", "没", "很", "非常")) else f"{noun_zh}{_degree(sense)}。"
            return ja, zh
        return None
    prefix = scene.get("prefix") or ""
    if scene.get("class") == "neg" and kind in {"masu", "polite", "dict", "suru"}:
        prefix = prefix.replace("もう", "まだ")
        scene = dict(scene)
        scene["prefix"] = prefix
    if kind in {"ta", "past"}:
        shifted = _shift_prefix(prefix)
        if shifted is None:
            return None
        prefix, changed = shifted
        scene = dict(scene)
        scene["prefix_original"] = scene.get("prefix") or ""
        scene["prefix"] = prefix
        scene["time_shifted"] = changed
    if kind == "te":
        tail_ja, tail_zh = _te_tail(sense, pos, prefix)
        zh = _polarity_zh(scene, item, sense, pos, skip)
        zh = _bare(zh)
        if not zh:
            return None
        return f"{prefix}{surface}{tail_ja}", zh + tail_zh
    if kind == "ren":
        return f"{surface}ほうがいいです。", (f"还是{sense}的好。" if sense.startswith(("不", "没")) else f"还是{sense}一些好。")
    zh = _polarity_zh(scene, item, sense, pos, skip)
    if not zh:
        return None
    if not zh.endswith(("。", "？", "！")):
        zh += "。"
    return f"{prefix}{surface}。", zh


def _from_genitive(word, item, sense, texts):
    """本当の話 -> 話は本当です。 The noun after の is the real topic."""
    if (word.get("pos") or "") not in {"na-adj", "n"}:
        return None
    head = word.get("word") or ""
    if not head:
        return None
    marker = head + "の"
    for sentence, _chinese in texts or []:
        body, _punct = _split_punct(sentence)
        index = body.find(marker)
        if index < 0 or not can_cut_scene(body[:index], head):
            continue
        rest = body[index + len(marker):]
        noun = []
        for char in rest:
            if char in "をはがにでへと、。ねよ":
                break
            noun.append(char)
        noun = "".join(noun)
        if not noun or len(noun) > 8:
            continue
        noun_zh = INDEX.get(noun) or ""
        surface = item.get("surface") or ""
        kind = item.get("kind") or ""
        label = f"{noun_zh}是{sense}的" if noun_zh else f"是{sense}的"
        if kind in {"polite", "masu"} or surface.endswith("です"):
            ja = f"{noun}は{surface}。" if surface.endswith("です") else f"{noun}は{surface}です。"
            return ja, label + "。"
        if kind == "dict":
            return f"{noun}は{surface}だ。", label + "。"
        if kind == "nai":
            return f"{noun}は{surface}。", (f"{noun_zh}不是{sense}的。" if noun_zh else f"不是{sense}的。")
        if kind in {"ta", "past"}:
            return f"昨日、{noun}は{surface}。", f"昨天{label}。"
        if kind == "te":
            tail_ja, tail_zh = _te_tail(sense, word.get("pos") or "")
            return f"{noun}は{surface}{tail_ja}", label + tail_zh
        if kind == "ren":
            if sense.startswith(("不", "没")):
                return f"{surface}ほうがいいです。", f"还是{sense}的好。"
            return f"{surface}ほうがいいです。", f"还是{sense}一些好。"
    return None


def plan_inflection(word, item, texts, scene):
    handed = _hand(word, item)
    if handed:
        return handed
    sense = sense_of(word.get("gloss") or "")
    pos = word.get("pos") or ""
    skip = {word.get("word") or "", word.get("kana") or ""}
    for sentence, chinese in texts or []:
        if _reuse_whole(sentence, chinese, item):
            if _accept(sentence, chinese, item, "" if item["kind"] in {"masu", "polite", "dict", "suru"} else _aff_zh_from_texts(texts)):
                return sentence, chinese, "scene"
    if scene:
        rendered = _render(scene, item, sense, pos, skip)
        if rendered and _accept(rendered[0], rendered[1], item, _aff_zh_from_texts(texts)):
            return rendered[0], rendered[1], "scene"
    genitive = _from_genitive(word, item, sense, texts)
    if genitive and _accept(genitive[0], genitive[1], item, _aff_zh_from_texts(texts)):
        return genitive[0], genitive[1], "scene"
    fresh = _fresh(word, item, sense, pos)
    if fresh and _accept(fresh[0], fresh[1], item, _aff_zh_from_texts(texts)):
        return fresh[0], fresh[1], "fresh"
    return None


def _aff_zh_from_texts(texts):
    for _sentence, chinese in texts or []:
        if chinese:
            return chinese
    return ""


def _free_replace(sentence, source, target):
    start = 0
    while True:
        index = sentence.find(source, start)
        if index < 0:
            return ""
        rest = sentence[index + len(source):]
        if can_cut_scene(sentence[:index], source) and (not rest or rest[0] in "。、！？!?はがをにでへとのもやねよか "):
            return sentence[:index] + target + rest
        start = index + 1


def _ordered_texts(texts, word, pack):
    rows = []
    seen = set()
    for row in list(texts or []) + _candidate_texts(word, pack):
        if row in seen:
            continue
        seen.add(row)
        rows.append(row)
    return rows


def plan_write(word, item, pack, texts=None):
    handed = _hand(word, item)
    if handed:
        return handed
    alt = item.get("surface") or ""
    if not alt:
        return None
    for sentence, chinese in _ordered_texts(texts, word, pack):
        for source in (word.get("word") or "", word.get("kana") or ""):
            if not source or source == alt:
                continue
            replaced = _free_replace(sentence, source, alt)
            if replaced and alt in replaced and _accept(replaced, chinese, item, ""):
                return replaced, chinese, "scene"
    scene = find_scene(word, pack, texts)
    if scene and scene.get("mode") in {"predicate", "object"}:
        ja = f"{scene.get('prefix') or ''}{alt}。"
        zh = scene.get("zh") or ""
        if scene.get("class") == "request":
            zh = compose_zh(scene.get("prefix") or "", sense_of(word.get("gloss") or ""), "aff", {word.get("word"), word.get("kana")}) or zh
        if _accept(ja, zh, item, ""):
            return ja, zh, "scene"
    return None


def plan_read(word, item, pack, texts=None):
    alt = item.get("surface") or ""
    fixed = READING_FIXED.get((word.get("word") or "", alt))
    if fixed and alt in fixed[0]:
        return fixed[0], fixed[1], "reviewed"
    for sentence, chinese in _ordered_texts(texts, word, pack):
        source = word.get("word") or ""
        replaced = _free_replace(sentence, source, alt) if source and source != alt else ""
        if replaced and _accept(replaced, chinese, item, ""):
            return replaced, chinese, "scene"
    scene = find_scene(word, pack, texts)
    if scene and scene.get("mode") in {"predicate", "object"} and len(alt) >= 2:
        ja = f"{scene.get('prefix') or ''}{alt}。"
        zh = scene.get("zh") or ""
        if scene.get("class") in {"request", "neg", "past", "te"}:
            zh = compose_zh(scene.get("prefix") or "", sense_of(word.get("gloss") or ""), "aff", {word.get("word"), word.get("kana")}) or ""
        if zh and _accept(ja, zh, item, ""):
            return ja, zh, "scene"
    return None


def _attach(word, item, planned):
    if not planned:
        _skip(word, item, "no-sentence")
        return
    ja, zh, source = planned
    _finish_sample(item, ja, zh, source)
    if not item.get("sample"):
        _skip(word, item, "alignment")
        if SKIPS:
            SKIPS[-1]["ja"] = ja
            SKIPS[-1]["zh"] = zh


def cover_pack(word, pack):
    """Add examples for displayed forms that do not have one. Existing ones stay."""
    if not pack:
        return pack
    items = pack.get("items") or []
    texts = _candidate_texts(word, pack)
    scene = find_scene(word, pack, texts)
    first = [item for item in items if item.get("kind") not in {"write", "read"}]
    first.sort(key=lambda item: {"polite": 0, "masu": 0, "dict": 1, "suru": 2, "ren": 3, "nai": 4, "ta": 5, "past": 5, "te": 6}.get(item.get("kind"), 9))
    for item in first:
        if item.get("sample"):
            continue
        _attach(word, item, plan_inflection(word, item, texts, scene))
    for item in items:
        if item.get("kind") not in {"write", "read"} or item.get("sample"):
            continue
        planned = plan_write(word, item, pack, texts) if item["kind"] == "write" else plan_read(word, item, pack, texts)
        _attach(word, item, planned)
    _drop_same_line(word, pack)
    return pack


def _drop_same_line(word, pack):
    """Negation, past, and te must not repeat the polite line's Chinese."""
    aff = ""
    for item in pack.get("items") or []:
        sample = item.get("sample")
        if item.get("kind") in {"masu", "polite"} and sample and sample.get("zh"):
            aff = sample["zh"]
            break
    if not aff:
        return
    for item in pack.get("items") or []:
        sample = item.get("sample")
        if item.get("kind") in {"nai", "ta", "te", "past"} and sample and _bare(sample.get("zh") or "") == _bare(aff):
            item.pop("sample", None)
            _skip(word, item, "same-as-polite")


def summarize(packs):
    total = 0
    with_sample = 0
    sources = {}
    by_kind_missing = {}
    for pack in packs.values():
        for item in pack.get("items") or []:
            total += 1
            sample = item.get("sample")
            if not sample:
                by_kind_missing[item["kind"]] = by_kind_missing.get(item["kind"], 0) + 1
                continue
            with_sample += 1
            sources[sample.get("source") or "?"] = sources.get(sample.get("source") or "?", 0) + 1
    reasons = {}
    for row in SKIPS:
        reasons[row["reason"]] = reasons.get(row["reason"], 0) + 1
    return {
        "forms": total,
        "withSample": with_sample,
        "remaining": total - with_sample,
        "sources": sources,
        "missingByKind": by_kind_missing,
        "skips": len(SKIPS),
        "skipReasons": reasons,
    }
