import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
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
        self.assertEqual(VOCAB["meta"]["counts"]["curatedGroups"], 32)
        spec = {group["id"]: group for group in GROUPS}
        self.assertIn("iru-homophone", spec)
        self.assertIn("au-meet", spec)
