"""Comparison table for numbers, dates, and the counters a beginner mixes up.

Readings are the fixed ones, not a generated 数字 + counter. Months follow NHK
WORLD and the Tokyo University of Foreign Studies chart: 四月しがつ, 七月しちがつ,
九月くがつ. Dates follow that same TUFS chart, including 一日ついたち, 十四日
じゅうよっか, 十七日じゅうしちにち, 十九日じゅうくにち, 二十日はつか.
A span of twenty days is also はつか, and 二十日間 is はつかかん
(Kyoto University duration chart). Only 一日 splits: the date is ついたち
and a one-day span is いちにち.
People and age follow the usual learner table: 一人ひとり, 二人ふたり,
四人よにん, 七人しちにん (ななにん is also said), 四歳よんさい, 七歳ななさい,
二十歳はたち.
"""

from __future__ import annotations

import json
from pathlib import Path

from readings import kata_to_hira, romaji

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "web" / "data" / "compare.json"


def word_ruby(surface: str, reading: str) -> list[dict]:
    """One word, one reading block. Split ruby turns みっ+つ into mi'tsu."""
    if not reading:
        return [{"t": surface}]
    spoken = romaji(reading)
    if not spoken:
        raise ValueError(f"no romaji for {surface} / {reading}")
    segment = {"t": surface, "roma": spoken}
    if kata_to_hira(surface) != kata_to_hira(reading):
        segment["r"] = reading
    return [segment]


def cell(
    surface: str,
    reading: str,
    zh: str = "",
    alt: str | None = None,
    alt_note: str = "",
    special: bool = False,
    en: str = "",
    role: str = "",
    example: dict | None = None,
    write: tuple[str, str] | None = None,
) -> dict:
    item = {
        "surface": surface,
        "reading": reading,
        "speak": reading,
        "zh": zh,
        "ruby": word_ruby(surface, reading),
        "special": special,
    }
    if alt:
        item["alt"] = alt
        item["altSpeak"] = alt
        item["altRuby"] = word_ruby(surface, alt)
        item["altNote"] = alt_note
    if en:
        item["en"] = en
    if role:
        item["role"] = role
    if example:
        item["example"] = example
    if write:
        written, written_reading = write
        item["write"] = written
        item["writeRuby"] = word_ruby(written, written_reading)
        item["writeNote"] = "也写"
    return item


def sentence(parts: list[tuple[str, str]], zh: str, speak: str) -> dict:
    ruby = []
    for surface, reading in parts:
        ruby.extend(word_ruby(surface, reading))
    return {
        "ja": "".join(surface for surface, _reading in parts),
        "zh": zh,
        "speak": speak,
        "ruby": ruby,
    }


def _row(cells: list[dict | None], note: str = "", special: bool = False) -> dict:
    return {"cells": cells, "note": note, "special": special}


def document() -> dict:
    digits = [
        _row([cell("0", "ゼロ", "零"), cell("零", "れい"), cell("ゼロ", "ゼロ")], "数数和电话号码里，零常说ゼロ，也说れい。"),
        _row([cell("1", "いち"), cell("一", "いち"), None]),
        _row([cell("2", "に"), cell("二", "に"), None]),
        _row([cell("3", "さん"), cell("三", "さん"), None]),
        _row(
            [cell("4", "よん"), cell("四", "よん", special=True), cell("四", "し", special=True)],
            "数数先说よん。し留给四月、四点这类固定词，不要逢四就读し。",
            True,
        ),
        _row([cell("5", "ご"), cell("五", "ご"), None]),
        _row([cell("6", "ろく"), cell("六", "ろく"), None]),
        _row(
            [cell("7", "なな"), cell("七", "なな", special=True), cell("七", "しち", special=True)],
            "数数先说なな。七月、七点用しち。",
            True,
        ),
        _row([cell("8", "はち"), cell("八", "はち"), None]),
        _row(
            [cell("9", "きゅう"), cell("九", "きゅう", special=True), cell("九", "く", special=True)],
            "数数先说きゅう。九月、十九号用く。",
            True,
        ),
        _row([cell("10", "じゅう"), cell("十", "じゅう"), None]),
    ]

    scale_headers = ["", "十", "百", "千"]
    scale = [
        _row([cell("1", "いち"), cell("十", "じゅう"), cell("百", "ひゃく"), cell("千", "せん")]),
        _row([cell("2", "に"), cell("二十", "にじゅう"), cell("二百", "にひゃく"), cell("二千", "にせん")]),
        _row(
            [cell("3", "さん"), cell("三十", "さんじゅう"), cell("三百", "さんびゃく", special=True), cell("三千", "さんぜん", special=True)],
            "三百是さんびゃく，三千是さんぜん。百和千的头音会变。",
            True,
        ),
        _row(
            [cell("4", "よん"), cell("四十", "よんじゅう", special=True), cell("四百", "よんひゃく"), cell("四千", "よんせん")],
            "四十、四百、四千都用よん，不读しじゅう。",
            True,
        ),
        _row([cell("5", "ご"), cell("五十", "ごじゅう"), cell("五百", "ごひゃく"), cell("五千", "ごせん")]),
        _row(
            [cell("6", "ろく"), cell("六十", "ろくじゅう"), cell("六百", "ろっぴゃく", special=True), cell("六千", "ろくせん")],
            "六百是ろっぴゃく。",
            True,
        ),
        _row(
            [cell("7", "なな"), cell("七十", "ななじゅう", special=True), cell("七百", "ななひゃく"), cell("七千", "ななせん")],
            "七十、七百、七千用なな，不读しちひゃく。",
            True,
        ),
        _row(
            [cell("8", "はち"), cell("八十", "はちじゅう"), cell("八百", "はっぴゃく", special=True), cell("八千", "はっせん", special=True)],
            "八百是はっぴゃく，八千是はっせん。",
            True,
        ),
        _row(
            [cell("9", "きゅう"), cell("九十", "きゅうじゅう", special=True), cell("九百", "きゅうひゃく"), cell("九千", "きゅうせん")],
            "九十用きゅう，不读くじゅう。",
            True,
        ),
        _row([cell("万", "まん"), cell("一万", "いちまん", zh="一万"), None, None], "再往上先记一万いちまん。"),
    ]

    parallel_headers = ["数", "人", "东西（つ）", "小件（個）", "岁"]
    parallel = [
        _row(
            [
                cell("1", "いち"),
                cell("一人", "ひとり", special=True),
                cell("一つ", "ひとつ", special=True),
                cell("一個", "いっこ", special=True),
                cell("一歳", "いっさい", special=True),
            ],
            "一个人ひとり，一个东西ひとつ，一个小件いっこ，一岁いっさい。都不是「いち」直接加上去。",
            True,
        ),
        _row(
            [
                cell("2", "に"),
                cell("二人", "ふたり", special=True),
                cell("二つ", "ふたつ", special=True),
                cell("二個", "にこ"),
                cell("二歳", "にさい"),
            ],
            "两个人ふたり，两个东西ふたつ。二個才是にこ。",
            True,
        ),
        _row([
            cell("3", "さん"),
            cell("三人", "さんにん"),
            cell("三つ", "みっつ", special=True),
            cell("三個", "さんこ"),
            cell("三歳", "さんさい"),
        ], "三个东西是みっつ。"),
        _row(
            [
                cell("4", "よん"),
                cell("四人", "よにん", special=True),
                cell("四つ", "よっつ", special=True),
                cell("四個", "よんこ"),
                cell("四歳", "よんさい"),
            ],
            "岁和個用よん。四个人是よにん，不要读しにん（和「死人」同音），也不读よんにん。四个东西是よっつ。",
            True,
        ),
        _row([
            cell("5", "ご"),
            cell("五人", "ごにん"),
            cell("五つ", "いつつ", special=True),
            cell("五個", "ごこ"),
            cell("五歳", "ごさい"),
        ]),
        _row(
            [
                cell("6", "ろく"),
                cell("六人", "ろくにん"),
                cell("六つ", "むっつ", special=True),
                cell("六個", "ろっこ", special=True),
                cell("六歳", "ろくさい"),
            ],
            "六个小件是ろっこ。",
            True,
        ),
        _row(
            [
                cell("7", "なな"),
                cell("七人", "しちにん", alt="ななにん", alt_note="口语也说", special=True),
                cell("七つ", "ななつ"),
                cell("七個", "ななこ"),
                cell("七歳", "ななさい"),
            ],
            "岁、东西、個跟数数一样用なな。七人表记常作しちにん，口语也说ななにん，免得听混。",
            True,
        ),
        _row(
            [
                cell("8", "はち"),
                cell("八人", "はちにん"),
                cell("八つ", "やっつ", special=True),
                cell("八個", "はっこ", special=True),
                cell("八歳", "はっさい", special=True),
            ],
            "八个东西やっつ，八个小件はっこ，八岁はっさい。",
            True,
        ),
        _row(
            [
                cell("9", "きゅう"),
                cell("九人", "きゅうにん"),
                cell("九つ", "ここのつ", special=True),
                cell("九個", "きゅうこ"),
                cell("九歳", "きゅうさい"),
            ],
            "人和岁、個用きゅう。九个东西是ここのつ，不读きゅうつ。",
            True,
        ),
        _row(
            [
                cell("10", "じゅう"),
                cell("十人", "じゅうにん"),
                cell("十", "とお", special=True),
                cell("十個", "じゅっこ", alt="じっこ", alt_note="也说", special=True),
                cell("十歳", "じゅっさい", alt="じっさい", alt_note="也说", special=True),
            ],
            "つ只到十，说とお，没有とおつ，也没有十一个的つ。再往上改用個或别的量词。十岁じゅっさい，十个小件じゅっこ。",
            True,
        ),
        _row(
            [
                cell("20", "にじゅう"),
                None,
                None,
                None,
                cell("二十歳", "はたち", alt="にじゅっさい", alt_note="也说", special=True),
            ],
            "二十岁单独记はたち。にじゅっさい听得到，先记はたち。",
            True,
        ),
        _row(
            [
                cell("问", "なん"),
                cell("何人", "なんにん", zh="几个人"),
                cell("いくつ", "いくつ", zh="几个"),
                cell("何個", "なんこ", zh="几个小件"),
                cell("何歳", "なんさい", zh="几岁"),
            ],
            "问东西有几个，用いくつ，不是何つ。问岁数也可以更客气地说おいくつですか。",
        ),
    ]

    weekdays = [
        cell("日曜日", "にちようび", "星期日"),
        cell("月曜日", "げつようび", "星期一"),
        cell("火曜日", "かようび", "星期二"),
        cell("水曜日", "すいようび", "星期三"),
        cell("木曜日", "もくようび", "星期四"),
        cell("金曜日", "きんようび", "星期五"),
        cell("土曜日", "どようび", "星期六"),
        cell("何曜日", "なんようび", "星期几", special=True),
    ]
    months = [
        cell("一月", "いちがつ", "一月"),
        cell("二月", "にがつ", "二月"),
        cell("三月", "さんがつ", "三月"),
        cell("四月", "しがつ", "四月", special=True),
        cell("五月", "ごがつ", "五月"),
        cell("六月", "ろくがつ", "六月"),
        cell("七月", "しちがつ", "七月", special=True),
        cell("八月", "はちがつ", "八月"),
        cell("九月", "くがつ", "九月", special=True),
        cell("十月", "じゅうがつ", "十月"),
        cell("十一月", "じゅういちがつ", "十一月"),
        cell("十二月", "じゅうにがつ", "十二月"),
        cell("何月", "なんがつ", "几月", special=True),
    ]
    dates = [
        cell("一日", "ついたち", "一号", special=True),
        cell("二日", "ふつか", "二号", special=True),
        cell("三日", "みっか", "三号", special=True),
        cell("四日", "よっか", "四号", special=True),
        cell("五日", "いつか", "五号", special=True),
        cell("六日", "むいか", "六号", special=True),
        cell("七日", "なのか", "七号", special=True),
        cell("八日", "ようか", "八号", special=True),
        cell("九日", "ここのか", "九号", special=True),
        cell("十日", "とおか", "十号", special=True),
        cell("十四日", "じゅうよっか", "十四号", special=True),
        cell("十七日", "じゅうしちにち", "十七号", special=True),
        cell("十九日", "じゅうくにち", "十九号", special=True),
        cell("二十日", "はつか", "二十号", special=True),
        cell("二十四日", "にじゅうよっか", "二十四号", special=True),
        cell("何日", "なんにち", "几号", special=True),
    ]
    contrasts = [
        cell("一日", "ついたち", "一号", special=True),
        cell("一日", "いちにち", "一天"),
        cell("二十日", "はつか", "二十号，也是二十天", special=True),
        cell("二十日間", "はつかかん", "二十天的一段时间", special=True),
        cell("四月", "しがつ", "四月份", special=True),
        cell("四ヶ月", "よんかげつ", "四个月"),
        cell("七月", "しちがつ", "七月份", special=True),
        cell("七ヶ月", "ななかげつ", "七个月"),
        cell("九月", "くがつ", "九月份", special=True),
        cell("九ヶ月", "きゅうかげつ", "九个月"),
    ]

    return {
        "title": "数字时间",
        "lead": "数字、星期、月份、几号、人数和岁数放在这一页。这张表不在八千词里面，也不改认识了和检验。中文的「个」在日语里要分开：人用「人」，十个以内的东西常用「つ」，小件和十个以上常用「個」。长的、平的、动物还有别的量词，这里不逐个展开。底色是不能按「いち、に、さん」直接拼出来的读法。问什么时候、哪里、谁、怎么样，以及前后位置和移动方向，在「对比组」。",
        "sections": [
            {
                "id": "digits",
                "title": "数数：0到10",
                "lead": "先记每一行中间这一列。右边是同一个数字的另一读，只在固定词里用。",
                "example": sentence(
                    [("答え", "こたえ"), ("は", "わ"), ("四", "よん"), ("です", "です"), ("。", "")],
                    "答案是四。单独数数时，四读よん。",
                    "こたえはよんです。",
                ),
                "layout": "table",
                "headers": ["", "先记", "也说"],
                "rows": digits,
            },
            {
                "id": "scale",
                "title": "十、百、千",
                "lead": "四十、七十、九十用よん、なな、きゅう。三百、六百、八百、三千、八千要变音。",
                "example": sentence(
                    [("この", "この"), ("本", "ほん"), ("は", "わ"), ("八百", "はっぴゃく"), ("円", "えん"), ("です", "です"), ("。", "")],
                    "这本书八百日元。八百读はっぴゃく。",
                    "このほんははっぴゃくえんです。",
                ),
                "layout": "table",
                "headers": scale_headers,
                "rows": scale,
            },
            {
                "id": "parallel",
                "title": "人、东西、小件、岁",
                "lead": "同一行是同一个数。つ和一個不是一回事：一つひとつ，一個いっこ。つ数到とお为止。",
                "example": sentence(
                    [("りんご", "りんご"), ("を", "お"), ("三つ", "みっつ"), ("ください", "ください"), ("。", "")],
                    "请给我三个苹果。",
                    "りんごをみっつください。",
                ),
                "example2": sentence(
                    [("ペン", "ペン"), ("を", "お"), ("一個", "いっこ"), ("ください", "ください"), ("。", "")],
                    "请给我一支笔。这里用個，读いっこ，不是ひとつ。",
                    "ペンをいっこください。",
                ),
                "layout": "table",
                "headers": parallel_headers,
                "rows": parallel,
            },
            {
                "id": "people-age",
                "title": "人数和岁数怎么说",
                "lead": "四人よにん，四岁よんさい。二十岁はたち。",
                "example": sentence(
                    [("家族", "かぞく"), ("は", "わ"), ("四人", "よにん"), ("です", "です"), ("。", "")],
                    "家里有四个人。",
                    "かぞくはよにんです。",
                ),
                "example2": sentence(
                    [("弟", "おとうと"), ("は", "わ"), ("二十歳", "はたち"), ("です", "です"), ("。", "")],
                    "弟弟二十岁。",
                    "おとうとははたちです。",
                ),
                "layout": "cards",
                "items": [
                    cell("一人", "ひとり", "一个人", special=True),
                    cell("二人", "ふたり", "两个人", special=True),
                    cell("四人", "よにん", "四个人", special=True),
                    cell("七人", "しちにん", "七个人", alt="ななにん", alt_note="口语也说", special=True),
                    cell("何人", "なんにん", "几个人", special=True),
                    cell("四歳", "よんさい", "四岁"),
                    cell("七歳", "ななさい", "七岁"),
                    cell("八歳", "はっさい", "八岁", special=True),
                    cell("十歳", "じゅっさい", "十岁", alt="じっさい", alt_note="也说", special=True),
                    cell("二十歳", "はたち", "二十岁", alt="にじゅっさい", alt_note="也说", special=True),
                    cell("何歳", "なんさい", "几岁", special=True),
                ],
            },
            {
                "id": "weekdays",
                "title": "星期",
                "lead": "星期后面是ようび。问星期几说何曜日，なんようび。",
                "example": sentence(
                    [("今日", "きょう"), ("は", "わ"), ("月曜日", "げつようび"), ("です", "です"), ("。", "")],
                    "今天是星期一。",
                    "きょうはげつようびです。",
                ),
                "layout": "cards",
                "items": weekdays,
            },
            {
                "id": "months",
                "title": "月份",
                "lead": "四月しがつ，七月しちがつ，九月くがつ。不读よんがつ、なながつ、きゅうがつ。",
                "example": sentence(
                    [("誕生日", "たんじょうび"), ("は", "わ"), ("四月", "しがつ"), ("です", "です"), ("。", "")],
                    "生日在四月。",
                    "たんじょうびはしがつです。",
                ),
                "layout": "cards",
                "items": months,
            },
            {
                "id": "dates",
                "title": "几号",
                "lead": "一号到十号各有自己的读法。十四、二十四号仍用よっか。十七号用しち，十九号用く。二十号是はつか。其余大多是数字加にち。",
                "example": sentence(
                    [("今日", "きょう"), ("は", "わ"), ("四月", "しがつ"), ("一日", "ついたち"), ("です", "です"), ("。", "")],
                    "今天是四月一号。",
                    "きょうはしがつついたちです。",
                ),
                "layout": "cards",
                "items": dates,
            },
            {
                "id": "contrast",
                "title": "同一个字，号和一段时间",
                "lead": "四月しがつ，四个月よんかげつ。一号ついたち，一天いちにち。二十号和二十天都读はつか，二十日間读はつかかん。",
                "example": sentence(
                    [("旅行", "りょこう"), ("は", "わ"), ("四ヶ月", "よんかげつ"), ("です", "です"), ("。", "")],
                    "旅行是四个月。四个月读よんかげつ，四月份才读しがつ。",
                    "りょこうはよんかげつです。",
                ),
                "example2": sentence(
                    [("旅行", "りょこう"), ("は", "わ"), ("二十日間", "はつかかん"), ("です", "です"), ("。", "")],
                    "旅行是二十天。二十天也读はつか，二十日間读はつかかん。",
                    "りょこうははつかかんです。",
                ),
                "layout": "cards",
                "items": contrasts,
            },
        ],
    }


def main() -> None:
    payload = document()
    OUT.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
