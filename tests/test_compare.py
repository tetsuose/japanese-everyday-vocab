import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))

from compare_table import document
from readings import romaji

ROOT = Path(__file__).resolve().parents[1]
STORED = json.loads((ROOT / "web" / "data" / "compare.json").read_text(encoding="utf-8"))


def cells(doc):
    found = []
    for section in doc["sections"]:
        for row in section.get("rows") or []:
            for item in row["cells"]:
                if item:
                    found.append((section["id"], item))
        for item in section.get("items") or []:
            found.append((section["id"], item))
    return found


class CompareTable(unittest.TestCase):
    def test_served_file_matches_the_source_table(self):
        self.assertEqual(document(), STORED)

    def test_fixed_readings_are_not_generated_combinations(self):
        doc = document()
        want = {
            ("months", "四月", "四月"): "しがつ",
            ("months", "七月", "七月"): "しちがつ",
            ("months", "九月", "九月"): "くがつ",
            ("months", "三月", "三月"): "さんがつ",
            ("months", "何月", "几月"): "なんがつ",
            ("weekdays", "月曜日", "星期一"): "げつようび",
            ("weekdays", "日曜日", "星期日"): "にちようび",
            ("weekdays", "何曜日", "星期几"): "なんようび",
            ("dates", "一日", "一号"): "ついたち",
            ("dates", "四日", "四号"): "よっか",
            ("dates", "七日", "七号"): "なのか",
            ("dates", "八日", "八号"): "ようか",
            ("dates", "九日", "九号"): "ここのか",
            ("dates", "十四日", "十四号"): "じゅうよっか",
            ("dates", "十七日", "十七号"): "じゅうしちにち",
            ("dates", "十九日", "十九号"): "じゅうくにち",
            ("dates", "二十日", "二十号"): "はつか",
            ("dates", "二十四日", "二十四号"): "にじゅうよっか",
            ("dates", "何日", "几号"): "なんにち",
            ("contrast", "一日", "一天"): "いちにち",
            ("contrast", "二十日", "二十号，也是二十天"): "はつか",
            ("contrast", "二十日間", "二十天的一段时间"): "はつかかん",
            ("contrast", "四ヶ月", "四个月"): "よんかげつ",
            ("contrast", "七ヶ月", "七个月"): "ななかげつ",
            ("contrast", "九ヶ月", "九个月"): "きゅうかげつ",
            ("parallel", "一人", ""): "ひとり",
            ("parallel", "二人", ""): "ふたり",
            ("parallel", "四人", ""): "よにん",
            ("parallel", "七人", ""): "しちにん",
            ("parallel", "一つ", ""): "ひとつ",
            ("parallel", "十", ""): "とお",
            ("parallel", "一個", ""): "いっこ",
            ("parallel", "六個", ""): "ろっこ",
            ("parallel", "八個", ""): "はっこ",
            ("parallel", "十個", ""): "じゅっこ",
            ("parallel", "一歳", ""): "いっさい",
            ("parallel", "四歳", ""): "よんさい",
            ("parallel", "七歳", ""): "ななさい",
            ("parallel", "八歳", ""): "はっさい",
            ("parallel", "十歳", ""): "じゅっさい",
            ("parallel", "二十歳", ""): "はたち",
            ("parallel", "何人", "几个人"): "なんにん",
            ("parallel", "いくつ", "几个"): "いくつ",
            ("parallel", "何歳", "几岁"): "なんさい",
            ("scale", "三百", ""): "さんびゃく",
            ("scale", "六百", ""): "ろっぴゃく",
            ("scale", "八百", ""): "はっぴゃく",
            ("scale", "三千", ""): "さんぜん",
            ("scale", "八千", ""): "はっせん",
            ("scale", "四十", ""): "よんじゅう",
            ("scale", "七十", ""): "ななじゅう",
            ("scale", "九十", ""): "きゅうじゅう",
        }
        indexed = {(sid, item["surface"], item.get("zh") or ""): item for sid, item in cells(doc)}
        for key, reading in want.items():
            self.assertEqual(indexed[key]["reading"], reading, key)
        self.assertEqual(indexed[("parallel", "七人", "")]["alt"], "ななにん")
        self.assertEqual(indexed[("parallel", "二十歳", "")]["alt"], "にじゅっさい")

    def test_twenty_day_duration_is_hatsuka(self):
        doc = document()
        blob = json.dumps(doc, ensure_ascii=False)
        self.assertNotIn("にじゅうにち", blob)
        contrast = next(section for section in doc["sections"] if section["id"] == "contrast")
        by_zh = {item["zh"]: item["reading"] for item in contrast["items"]}
        self.assertEqual(by_zh["一号"], "ついたち")
        self.assertEqual(by_zh["一天"], "いちにち")
        self.assertEqual(by_zh["二十号，也是二十天"], "はつか")
        self.assertEqual(by_zh["二十天的一段时间"], "はつかかん")
        self.assertIn("はつかかん", contrast["example2"]["speak"])
        self.assertIn("二十天也读はつか", contrast["example2"]["zh"])

    def test_question_place_and_direction_left_the_number_table(self):
        doc = document()
        self.assertEqual(doc["title"], "数字时间")
        ids = [section["id"] for section in doc["sections"]]
        self.assertEqual(ids, ["digits", "scale", "parallel", "people-age", "weekdays", "months", "dates", "contrast"])
        blob = json.dumps(doc, ensure_ascii=False)
        self.assertNotIn("どうやって行きますか", blob)
        self.assertNotIn("右に曲がってください", blob)
        self.assertIn("对比组", doc["lead"])

    def test_rejected_combinations_are_absent(self):
        banned = {"よんがつ", "なながつ", "きゅうがつ", "しにん", "よんにん", "とおつ", "いちつ", "きゅうつ"}
        for _sid, item in cells(document()):
            self.assertNotIn(item["reading"], banned)
            self.assertNotIn(item.get("alt") or "", banned)

    def test_tsu_stops_at_ten(self):
        column = []
        for row in next(section for section in document()["sections"] if section["id"] == "parallel")["rows"]:
            item = row["cells"][2]
            if item:
                column.append(item["reading"])
        self.assertEqual(column, ["ひとつ", "ふたつ", "みっつ", "よっつ", "いつつ", "むっつ", "ななつ", "やっつ", "ここのつ", "とお", "いくつ"])

    def test_every_item_has_aligned_reading_and_a_speaker(self):
        for section in document()["sections"]:
            for example_key in ("example", "example2"):
                example = section.get(example_key)
                if not example:
                    continue
                self.assertEqual("".join(segment["t"] for segment in example["ruby"]), example["ja"])
                self.assertNotRegex(example["speak"], r"[一-龯]")
                self.assertIn("です" if "です" in example["ja"] else example["speak"][:1], example["speak"])
            for _sid, item in cells({"sections": [section]}):
                self.assertEqual("".join(segment["t"] for segment in item["ruby"]), item["surface"])
                self.assertEqual(item["speak"], item["reading"])
                self.assertEqual("".join(segment.get("roma") or "" for segment in item["ruby"]), romaji(item["reading"]))
                if item.get("alt"):
                    self.assertEqual(item["altSpeak"], item["alt"])
                    self.assertEqual("".join(segment.get("roma") or "" for segment in item["altRuby"]), romaji(item["alt"]))

    def test_page_hooks_do_not_touch_progress_or_quiz(self):
        html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        app = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
        css = (ROOT / "web" / "app.css").read_text(encoding="utf-8")
        speech = (ROOT / "web" / "speech.js").read_text(encoding="utf-8")
        self.assertIn(".toolbar[hidden]", css)
        self.assertIn(".keys[hidden]", css)
        self.assertIn('data-view="compare"', html)
        self.assertIn("数字时间", html)
        self.assertNotIn(">对照<", html)
        self.assertIn("function renderCompare", app)
        self.assertIn("data/compare.json?v=20261108-num1", app)
        self.assertEqual(app.count('cardNav(pos, rows, "top")'), 1)
        self.assertEqual(app.count('cardNav(pos, rows, "bottom")'), 1)
        self.assertEqual(app.count('listPager(bounds, "top")'), 1)
        self.assertEqual(app.count('listPager(bounds, "bottom")'), 1)
        self.assertIn("上一页", app)
        self.assertIn("下一页", app)
        self.assertIn("const LIST_PAGE_SIZE = 80", app)
        self.assertIn("app.js?v=20261108-page1", html)
        self.assertIn("app.css?v=20261108-page1", html)
        self.assertNotIn("再显示 80 个", app)
        self.assertNotIn("data-more", app)
        self.assertNotIn("listLimit", app)
        settings = app[app.find("function saveSettings"):app.find("function wordById")]
        self.assertNotIn("listPage", settings)
        self.assertIn("seikatsu-jp-progress-v1", app)
        self.assertIn("const SLOW_RATE = 0.6", speech)
        self.assertIn("speak(button.dataset.speak, SeikatsuSpeech.SLOW_RATE)", app)


if __name__ == "__main__":
    unittest.main()
