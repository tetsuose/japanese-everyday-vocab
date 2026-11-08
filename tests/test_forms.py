import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))

from forms import build_pack

ROOT = Path(__file__).resolve().parents[1]
VOCAB = json.loads((ROOT / "web" / "data" / "vocab.json").read_text(encoding="utf-8"))
FORMS = json.loads((ROOT / "web" / "data" / "forms.json").read_text(encoding="utf-8"))
BY_ID = {word["id"]: word for word in VOCAB["words"]}


def pack(word_id, tags):
    return build_pack(BY_ID[word_id], tags)


def kinds(word_id, tags):
    built = pack(word_id, tags)
    stored = FORMS[word_id]
    return built, stored


def grammar(built):
    return [(item["kind"], item["surface"], item["kana"]) for item in built["items"]]


class FormParadigms(unittest.TestCase):
    def test_dictionary_class_not_the_ending(self):
        kiru = grammar(pack("j1384830", ["v5r", "vt"]))
        kiru_wear = grammar(pack("j1423000", ["v1", "vt"]))
        self.assertIn(("nai", "切らない", "きらない"), kiru)
        self.assertIn(("masu", "切ります", "きります"), kiru)
        self.assertIn(("te", "切って", "きって"), kiru)
        self.assertIn(("nai", "着ない", "きない"), kiru_wear)
        self.assertIn(("masu", "着ます", "きます"), kiru_wear)
        self.assertNotIn(("nai", "着ない", "きない"), kiru)
        self.assertNotIn(("nai", "切らない", "きらない"), kiru_wear)
        kaeru = grammar(pack("j1221270", ["v5r", "vi"]))
        kaeru_change = grammar(pack("j1510650", ["v1", "vt"]))
        self.assertIn(("nai", "帰らない", "かえらない"), kaeru)
        self.assertIn(("nai", "変えない", "かえない"), kaeru_change)

    def test_godan_ichidan_and_irregular_verbs(self):
        go = grammar(pack("j1578850", ["v5k-s", "vi"]))
        self.assertEqual(go[:5], [
            ("dict", "行く", "いく"),
            ("masu", "行きます", "いきます"),
            ("nai", "行かない", "いかない"),
            ("ta", "行った", "いった"),
            ("te", "行って", "いって"),
        ])
        self.assertNotIn("行いて", [item[1] for item in go])
        self.assertIn(("read", "ゆく", "ゆく"), go)
        eat = grammar(pack("j1358280", ["v1", "vt"]))
        self.assertIn(("te", "食べて", "たべて"), eat)
        self.assertIn(("ta", "食べた", "たべた"), eat)
        suru = grammar(pack("j1157170", ["vs-i"]))
        self.assertEqual([item[1] for item in suru], ["する", "します", "しない", "した", "して"])
        kuru = grammar(pack("j1547720", ["vk", "vi"]))
        self.assertEqual(kuru, [
            ("dict", "来る", "くる"),
            ("masu", "来ます", "きます"),
            ("nai", "来ない", "こない"),
            ("ta", "来た", "きた"),
            ("te", "来て", "きて"),
        ])
        aru = grammar(pack("j1296400", ["v5r-i", "vi"]))
        self.assertIn(("nai", "ない", "ない"), aru)
        self.assertNotIn("あらない", [item[1] for item in aru])
        self.assertIn(("masu", "あります", "あります"), aru)
        tou = grammar(pack("j1536000", ["v5u-s", "vt"]))
        self.assertIn(("te", "問うて", "とうて"), tou)
        self.assertNotIn("問って", [item[1] for item in tou])
        kudasaru = grammar(pack("j1184280", ["v5aru", "vt"]))
        self.assertIn(("masu", "下さいます", "くださいます"), kudasaru)
        self.assertNotIn("下さります", [item[1] for item in kudasaru])
        kureru = grammar(pack("j1269130", ["v1-s", "vt"]))
        self.assertIn(("nai", "くれない", "くれない"), kureru)
        iu = grammar(pack("j1587040", ["v5u", "vt"]))
        self.assertIn(("nai", "言わない", "いわない"), iu)
        self.assertIn(("read", "ゆう", "ゆう"), iu)
        self.assertNotIn("ゆわない", [item[1] for item in iu])
        shinu = grammar(pack("j1310730", ["v5n"]))
        self.assertIn(("ta", "死んだ", "しんだ"), shinu)
        self.assertIn(("te", "死んで", "しんで"), shinu)

    def test_adjectives_and_ii(self):
        ii = pack("j2820690", ["adj-ix"])
        surfaces = [item["surface"] for item in ii["items"]]
        self.assertEqual(surfaces, ["いい", "よくない", "よかった", "よくて"])
        self.assertNotIn("いくない", surfaces)
        self.assertIn("よ", ii["items"][1]["note"])
        yoi = grammar(pack("j1605820", ["adj-i"]))
        self.assertIn(("nai", "良くない", "よくない"), yoi)
        self.assertNotIn("いい", [item[1] for item in yoi])
        samui = grammar(pack("j1210360", ["adj-i"]))
        self.assertIn(("nai", "寒くない", "さむくない"), samui)
        self.assertIn(("past", "寒かった", "さむかった"), samui)
        self.assertIn(("te", "寒くて", "さむくて"), samui)
        kakko = grammar(pack("j1577490", ["adj-ix"]))
        self.assertIn(("nai", "格好よくない", "かっこよくない"), kakko)
        shizuka = grammar(pack("j1381820", ["adj-na"]))
        self.assertIn(("ren", "静かな", "しずかな"), shizuka)
        self.assertIn(("nai", "静かじゃない", "しずかじゃない"), shizuka)
        self.assertIn(("past", "静かだった", "しずかだった"), shizuka)
        self.assertIn(("te", "静かで", "しずかで"), shizuka)
        kirei = grammar(pack("j1591900", ["adj-na"]))
        self.assertIn(("ren", "綺麗な", "きれいな"), kirei)

    def test_nouns_are_not_conjugated_and_uncertain_verbs_are_omitted(self):
        study = grammar(pack("j1512670", ["n", "vs", "vt"]))
        self.assertEqual(study, [("suru", "勉強する", "べんきょうする")])
        self.assertNotIn("勉強します", [item[1] for item in study])
        eru = pack("j1454500", ["v2a-s", "suf"])
        self.assertEqual(eru["items"], [])
        self.assertIn("不列", eru["note"])
        aisuru = grammar(pack("j1150450", ["vs-s", "vt"]))
        self.assertIn(("masu", "愛します", "あいします"), aisuru)
        self.assertNotIn("愛さない", [item[1] for item in aisuru])
        self.assertNotIn("愛しない", [item[1] for item in aisuru])
        chanto = grammar(pack("j1007720", ["adv", "vs"]))
        self.assertEqual(chanto, [("suru", "ちゃんとする", "ちゃんとする")])

    def test_readings_stay_on_two_tracks_and_the_file_matches(self):
        built, stored = kinds("j1578850", ["v5k-s", "vi"])
        self.assertEqual(grammar(built), grammar(stored))
        te = next(item for item in built["items"] if item["kind"] == "te")
        self.assertEqual(te["ruby"][0]["r"], "い")
        self.assertEqual(te["ruby"][0]["roma"], "i")
        self.assertEqual(te["ruby"][1]["t"], "って")
        self.assertEqual(te["ruby"][1]["roma"], "tte")
        self.assertNotIn("r", te["ruby"][1])
        self.assertEqual("".join(segment["t"] for segment in te["sample"]["ruby"]), "行ってから")
        self.assertEqual(BY_ID["j1578850"]["rank"], 25)
        self.assertEqual(BY_ID["j1157170"]["id"], "j1157170")
        for item in built["items"]:
            self.assertEqual("".join(segment["t"] for segment in item["ruby"]), item["surface"])
            self.assertFalse(any("\u4e00" <= ch <= "\u9fff" for ch in item["speak"]))
            for segment in item["ruby"]:
                if any("\u4e00" <= ch <= "\u9fff" for ch in segment["t"]):
                    self.assertTrue(segment.get("r"), segment)
                if segment.get("r") or any("\u3040" <= ch <= "\u30ff" for ch in segment["t"]):
                    self.assertTrue(segment.get("roma"), segment)

    def test_same_sound_different_word_stays_separate(self):
        self.assertNotEqual(BY_ID["j1384830"]["id"], BY_ID["j1423000"]["id"])
        self.assertEqual(BY_ID["j1384830"]["kana"], BY_ID["j1423000"]["kana"])
        self.assertNotEqual(FORMS["j1384830"]["items"][2]["surface"], FORMS["j1423000"]["items"][2]["surface"])
