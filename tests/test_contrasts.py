import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
from group_lessons import LESSONS, STOCK_NOTE
VOCAB = json.loads((ROOT / "web" / "data" / "vocab.json").read_text(encoding="utf-8"))
OVERRIDES = json.loads((ROOT / "pipeline" / "overrides.json").read_text(encoding="utf-8"))
GROUPS = json.loads((ROOT / "pipeline" / "curated_groups.json").read_text(encoding="utf-8"))
BY_ID = {word["id"]: word for word in VOCAB["words"]}
GROUP_BY_ID = {group["id"]: group for group in VOCAB["groups"]}


class ContrastEntries(unittest.TestCase):
    def test_iru_override_cannot_cover_every_homophone(self):
        bare = [row for row in OVERRIDES if row.get("kana") == "いる" and not row.get("id")]
        self.assertEqual(bare, [])
        by_override = {row.get("id"): row for row in OVERRIDES}
        self.assertEqual(by_override["1577980"]["gloss"], "在；有（人或动物）")
        self.assertNotIn("人或动物", by_override["1546640"]["gloss"])
        self.assertNotIn("人或动物", by_override["1322180"]["gloss"])
        self.assertEqual(by_override["1546640"]["word"], "要る")
        self.assertEqual(by_override["1322180"]["word"], "射る")

    def test_three_iru_entries_stay_separate_and_keep_their_ranks(self):
        exist = BY_ID["j1577980"]
        need = BY_ID["j1546640"]
        shoot = BY_ID["j1322180"]
        self.assertEqual((exist["rank"], exist["word"], exist["kana"]), (3, "いる", "いる"))
        self.assertEqual((need["rank"], need["word"], need["kana"]), (2280, "要る", "いる"))
        self.assertEqual((shoot["rank"], shoot["word"], shoot["kana"]), (5170, "射る", "いる"))
        self.assertIn("人或动物", exist["gloss"])
        self.assertEqual(exist["example"]["ja"], "猫が部屋にいる。")
        self.assertEqual(need["gloss"], "需要")
        self.assertEqual(need["example"]["ja"], "旅行にはパスポートが要る。")
        self.assertNotIn("猫", need["example"]["ja"])
        self.assertIn("射", shoot["gloss"])
        self.assertEqual(shoot["example"]["ja"], "弓で的を射る。")
        self.assertNotIn("猫", shoot["example"]["ja"])
        self.assertEqual(exist["kanjiAlt"], ["居る"])
        self.assertEqual(exist["kanjiAltRuby"][0][0]["r"], "い")
        for word in (need, shoot):
            shown = "".join(segment["t"] for segment in word["example"]["ruby"])
            self.assertEqual(shown, word["example"]["ja"])
            self.assertTrue(any(segment.get("r") == "い" for segment in word["example"]["ruby"]))
        wa = next(segment for segment in need["example"]["ruby"] if segment["t"] == "は")
        self.assertEqual(wa["roma"], "wa")

    def test_aru_and_au_keep_ids_and_point_at_each_other(self):
        aru = BY_ID["j1296400"]
        iru = BY_ID["j1577980"]
        au = BY_ID["j1198180"]
        ai = BY_ID["j1284430"]
        self.assertEqual(aru["rank"], 5)
        self.assertEqual(aru["example"]["ja"], "机の上に本がある。")
        self.assertEqual(ai["gloss"], "合适；一致")
        self.assertEqual(au["example"]["ja"], "駅で友達に会う。")
        self.assertIn("j1577980", aru["related"])
        self.assertIn("j1296400", iru["related"])
        self.assertIn("j1546640", iru["related"])
        self.assertIn("j1322180", iru["related"])
        self.assertEqual(au["related"], ["j1284430"])
        self.assertEqual(ai["related"], ["j1198180"])
        self.assertEqual(GROUP_BY_ID["aru-iru"]["wordIds"], ["j1296400", "j1577980"])
        self.assertEqual(GROUP_BY_ID["iru-homophone"]["wordIds"], ["j1577980", "j1546640", "j1322180"])
        self.assertEqual(GROUP_BY_ID["au-meet"]["wordIds"], ["j1198180", "j1284430"])
        self.assertIn("各自卡片", GROUP_BY_ID["aru-iru"]["note"])
        self.assertEqual(VOCAB["meta"]["counts"]["words"], 8000)
        self.assertEqual(VOCAB["meta"]["counts"]["curatedGroups"], 35)
        self.assertEqual(GROUP_BY_ID["koko"]["wordIds"][0], "j1288810")
        self.assertNotIn("j1578150", GROUP_BY_ID["koko"]["wordIds"])
        self.assertEqual(GROUP_BY_ID["days"]["wordIds"][2], "j1579260")
        self.assertNotIn("j1221130", GROUP_BY_ID["days"]["wordIds"])
        self.assertEqual(GROUP_BY_ID["weight"]["wordIds"][0], "j1335750")
        self.assertNotIn("j1589320", GROUP_BY_ID["weight"]["wordIds"])
        self.assertIn("j1188760", GROUP_BY_ID["wh"]["wordIds"])
        self.assertNotIn("j1268060", GROUP_BY_ID["wh"]["wordIds"])
        self.assertEqual(GROUP_BY_ID["temp"]["wordIds"][2], "j1467720")
        spec = {group["id"]: group for group in GROUPS}
        self.assertIn("iru-homophone", spec)
        self.assertIn("au-meet", spec)

    def test_phrase_groups_and_finished_antonym_cards(self):
        stock = STOCK_NOTE
        ask = GROUP_BY_ID["ask-wh"]
        place = GROUP_BY_ID["side-place"]
        direction = GROUP_BY_ID["move-dir"]
        self.assertEqual([item["word"] for item in ask["phrases"]], ["いつ", "どこ", "だれ", "どう", "どうやって"])
        self.assertIn("どうやって行きますか", ask["phrases"][4]["example"]["ja"])
        self.assertIn("どうですか", ask["phrases"][3]["example"]["ja"])
        self.assertNotIn("どうやって", ask["phrases"][3]["example"]["ja"])
        self.assertEqual(
            [(item["word"], item["kana"]) for item in place["phrases"]],
            [("前", "まえ"), ("後ろ", "うしろ"), ("上", "うえ"), ("下", "した"), ("左", "ひだり"), ("右", "みぎ")],
        )
        self.assertEqual(place["phrases"][5]["example"]["ja"], "郵便局は駅の右にあります。")
        self.assertEqual(
            [item["gloss"] for item in direction["phrases"]],
            ["向前走", "向后退", "向上走", "向下走", "向左拐", "向右拐"],
        )
        self.assertEqual(direction["phrases"][5]["example"]["ja"], "次の角を右に曲がってください。")
        self.assertIn("かど", direction["phrases"][5]["example"]["speak"])
        self.assertNotIn("かく", direction["phrases"][5]["example"]["speak"])
        self.assertIn("にほん", ask["phrases"][3]["example"]["speak"])
        self.assertNotIn("にっぽん", ask["phrases"][3]["example"]["speak"])
        self.assertTrue(all("ください" in item["example"]["ja"] for item in direction["phrases"]))
        self.assertTrue(all(item["plain"]["ja"] and item["plain"]["speak"] for item in direction["phrases"]))
        blob = json.dumps({"ask": ask, "place": place, "direction": direction}, ensure_ascii=False)
        self.assertNotIn("前へ", blob)
        self.assertNotIn("右向け", blob)
        self.assertIn("まえ", place["note"])
        self.assertIn("みぎにあります", direction["note"])
        self.assertIn("みぎにまがってください", direction["note"])
        auto = [group for group in VOCAB["groups"] if not group["curated"]]
        self.assertEqual(len(auto), 56)
        self.assertEqual(len(LESSONS), 56)
        self.assertEqual({group["id"] for group in auto}, set(LESSONS))
        for group in auto:
            self.assertNotEqual(group["note"], stock)
            self.assertGreaterEqual(len(group["note"]), 20)
            self.assertEqual(len(group["lines"]), 2)
            self.assertEqual(len(group["wordIds"]), 2)
            for line in group["lines"]:
                self.assertEqual("".join(segment["t"] for segment in line["ruby"]), line["ja"])
                self.assertTrue(line["zh"])
                self.assertNotRegex(line["speak"], r"[一-龯]")
                self.assertTrue(line["speak"])
        for group in (ask, place, direction):
            self.assertGreaterEqual(len(group["wordIds"]), 2)
            for phrase in group["phrases"]:
                self.assertTrue(phrase["phrase"])
                self.assertNotIn("rank", phrase)
                self.assertEqual("".join(segment["t"] for segment in phrase["example"]["ruby"]), phrase["example"]["ja"])
                self.assertEqual("".join(segment["t"] for segment in phrase["plain"]["ruby"]), phrase["plain"]["ja"])
                self.assertNotRegex(phrase["example"]["speak"], r"[一-龯]")
                self.assertNotRegex(phrase["plain"]["speak"], r"[一-龯]")
                self.assertNotRegex(phrase["speak"], r"[一-龯]")
        self.assertNotIn(stock, json.dumps(VOCAB["groups"], ensure_ascii=False))
        self.assertEqual(BY_ID["j1288810"]["word"], "ここ")
        self.assertNotIn("koko", BY_ID["j1578150"]["groups"])
        self.assertEqual(BY_ID["j1579260"]["word"], "昨日")
        self.assertEqual(BY_ID["j1335750"]["word"], "重い")
        self.assertIn("temp", BY_ID["j1467720"]["groups"])
        warm = next(card for card in GROUP_BY_ID["temp"]["supplements"] if card["id"] == "phrase-atatakai")
        fast = next(card for card in GROUP_BY_ID["hayai"]["supplements"] if card["id"] == "phrase-hayai")
        self.assertEqual(warm["after"], "j1586420")
        self.assertEqual(warm["word"], "暖かい")
        self.assertEqual(warm["kana"], "あたたかい")
        self.assertEqual(warm["example"]["ja"], "今日は暖かいです。")
        self.assertEqual(warm["plain"]["ja"], "今日は暖かい。")
        self.assertNotIn("rank", warm)
        self.assertTrue(warm["phrase"])
        self.assertEqual(fast["after"], "j1404975")
        self.assertEqual(fast["word"], "速い")
        self.assertEqual(fast["example"]["ja"], "この電車は速いです。")
        self.assertEqual(fast["plain"]["ja"], "この電車は速い。")
        self.assertNotIn("rank", fast)
        self.assertNotIn("phrase-atatakai", BY_ID)
        self.assertNotIn("phrase-hayai", BY_ID)
        self.assertEqual(BY_ID["j1404975"]["word"], "早い")
        self.assertIn("速い", BY_ID["j1404975"]["kanjiAlt"])
        ask_roma = ask["noteRomaji"] + ask["phrases"][4]["noteRomaji"]
        place_roma = place["noteRomaji"]
        direction_roma = direction["noteRomaji"] + direction["phrases"][5]["noteRomaji"]
        self.assertIn("douyatte", ask_roma)
        self.assertNotIn("ya'", ask_roma)
        self.assertIn("ushiro", place_roma)
        self.assertIn("shita", place_roma)
        self.assertIn("magatte", direction_roma)
        self.assertNotIn("maga'", direction_roma)
        self.assertNotRegex(ask_roma + place_roma + direction_roma, r"[\u4e00-\u9fff]")
