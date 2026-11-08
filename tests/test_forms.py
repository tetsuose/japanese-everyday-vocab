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
            ("masu", "行きます", "いきます"),
            ("dict", "行く", "いく"),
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
        self.assertEqual([item[1] for item in suru], ["します", "する", "しない", "した", "して"])
        kuru = grammar(pack("j1547720", ["vk", "vi"]))
        self.assertEqual(kuru, [
            ("masu", "来ます", "きます"),
            ("dict", "来る", "くる"),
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
        self.assertEqual(surfaces, ["いいです", "いい", "よくない", "よかった", "よくて"])
        self.assertNotIn("いくない", surfaces)
        self.assertNotIn("ます", surfaces)
        self.assertIn("よ", next(item["note"] for item in ii["items"] if item["kind"] == "nai"))
        self.assertEqual(ii["items"][0]["label"], "礼貌")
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
        self.assertEqual(study, [("polite", "勉強します", "べんきょうします"), ("suru", "勉強する", "べんきょうする")])
        eru = pack("j1454500", ["v2a-s", "suf"])
        self.assertEqual(eru["items"], [])
        self.assertIn("不列", eru["note"])
        aisuru = grammar(pack("j1150450", ["vs-s", "vt"]))
        self.assertIn(("masu", "愛します", "あいします"), aisuru)
        self.assertNotIn("愛さない", [item[1] for item in aisuru])
        self.assertNotIn("愛しない", [item[1] for item in aisuru])
        chanto = grammar(pack("j1007720", ["adv", "vs"]))
        self.assertEqual(chanto, [("polite", "ちゃんとします", "ちゃんとします"), ("suru", "ちゃんとする", "ちゃんとする")])

    def test_readings_stay_on_two_tracks_and_the_file_matches(self):
        built, stored = kinds("j1578850", ["v5k-s", "vi"])
        self.assertEqual(grammar(built), grammar(stored))
        te = next(item for item in built["items"] if item["kind"] == "te")
        self.assertEqual(te["ruby"][0]["r"], "い")
        self.assertEqual(te["ruby"][0]["roma"], "i")
        self.assertEqual(te["ruby"][1]["t"], "って")
        self.assertEqual(te["ruby"][1]["roma"], "tte")
        self.assertNotIn("r", te["ruby"][1])
        shown = "".join(segment["t"] for segment in te["sample"]["ruby"])
        self.assertEqual(shown, "京都に行って、お土産を買った。")
        self.assertIn("行って", shown)
        self.assertNotIn("行いて", shown)
        self.assertEqual(te["sample"]["zh"], "去了京都，还买了特产。")
        masu = next(item for item in built["items"] if item["kind"] == "masu")
        self.assertEqual("".join(segment["t"] for segment in masu["sample"]["ruby"]), "明日、京都に行きます。")
        self.assertEqual(masu["sample"]["zh"], "明天去京都。")
        self.assertNotEqual(te["sample"]["zh"], masu["sample"]["zh"])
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

    def test_atte_kara_and_ite_kara_keep_their_own_sentences(self):
        tags = {
            "j1296400": ["v5r-i", "vi"],
            "j1577980": ["v1", "vi"],
            "j1546640": ["v5r", "vi"],
            "j1322180": ["v1", "vt"],
            "j1198180": ["v5u", "vi"],
            "j1284430": ["v5u", "vi"],
        }
        expect = {
            "j1296400": ("あって", "あって", "机の上に本があって、読めます。", "桌上有书，所以能看。", "あって", "atte"),
            "j1577980": ("いて", "いて", "猫が部屋にいて、安心しました。", "猫在房间里，所以放心了。", "いて", "ite"),
            "j1546640": ("要って", "いって", "時間が要って、今日は終わりません。", "还需要时间，今天完不成。", "って", "tte"),
            "j1322180": ("射て", "いて", "的を射てから弓を置いた。", "射完靶之后把弓放下了。", "射", "i"),
            "j1198180": ("会って", "あって", "友達に会ってから帰った。", "见完朋友再回去了。", "って", "tte"),
            "j1284430": ("合って", "あって", "サイズが合ってから買った。", "尺码合适了才买的。", "って", "tte"),
        }
        sentences = set()
        for word_id, (surface, kana, sentence, zh, piece, piece_roma) in expect.items():
            built, stored = kinds(word_id, tags[word_id])
            self.assertEqual(grammar(built), grammar(stored))
            te = next(item for item in built["items"] if item["kind"] == "te")
            self.assertEqual((te["surface"], te["kana"]), (surface, kana))
            self.assertEqual(te["sample"]["zh"], zh)
            self.assertNotEqual(te["sample"]["zh"], "这样之后。")
            self.assertEqual("".join(segment["t"] for segment in te["sample"]["ruby"]), sentence)
            self.assertIn(piece, [segment["t"] for segment in te["sample"]["ruby"]])
            self.assertEqual(next(segment["roma"] for segment in te["sample"]["ruby"] if segment["t"] == piece), piece_roma)
            self.assertNotIn("っ", [segment["t"] for segment in te["sample"]["ruby"]])
            for segment in te["sample"]["ruby"]:
                if segment["t"] in "。、":
                    continue
                self.assertTrue(segment.get("roma") or segment.get("r"), segment)
            sentences.add(zh)
        self.assertEqual(len(sentences), 6)
        self.assertEqual(
            grammar(pack("j1546640", tags["j1546640"]))[:5],
            [
                ("masu", "要ります", "いります"),
                ("dict", "要る", "いる"),
                ("nai", "要らない", "いらない"),
                ("ta", "要った", "いった"),
                ("te", "要って", "いって"),
            ],
        )
        self.assertEqual(
            grammar(pack("j1322180", tags["j1322180"]))[:5],
            [
                ("masu", "射ます", "います"),
                ("dict", "射る", "いる"),
                ("nai", "射ない", "いない"),
                ("ta", "射た", "いた"),
                ("te", "射て", "いて"),
            ],
        )
        kiru = next(item for item in pack("j1384830", ["v5r", "vt"])["items"] if item["kind"] == "te")
        self.assertNotIn("sample", kiru)
        self.assertEqual(next(item["sample"]["zh"] for item in pack("j1384830", ["v5r", "vt"])["items"] if item["kind"] == "nai"), "不裁这张纸。")

    def test_generated_examples_use_that_form_and_drop_the_shared_template(self):
        banned = (
            "明天这么说",
            "不太这样",
            "已经这样了",
            "这样之后",
            "这样，然后",
            "修饰后面的人",
            "每天这么做",
            "昨天是这样",
            "所以要留意",
            "今天要不变",
        )
        sources = {}
        hidden_inflected = 0
        for pack in FORMS.values():
            polite = next((item for item in pack["items"] if item.get("primary")), None)
            polite_zh = (polite or {}).get("sample", {}).get("zh", "")
            if pack["items"] and pack["items"][0]["kind"] in {"masu", "polite"}:
                self.assertEqual(pack["items"][0]["label"], "礼貌")
            for item in pack["items"]:
                self.assertNotEqual((item["kind"], item["label"]), ("masu", "原形"))
                self.assertNotEqual((item["kind"], item["label"]), ("polite", "原形"))
                if item["kind"] == "polite" and item["surface"].endswith("ます"):
                    self.assertTrue(item["surface"].endswith("します"), item["surface"])
                sample = item.get("sample")
                if not sample:
                    if item["kind"] in {"nai", "ta", "te", "past", "ren", "masu", "polite"}:
                        hidden_inflected += 1
                    continue
                sentence = "".join(segment["t"] for segment in sample["ruby"])
                self.assertIn(item["surface"], sentence)
                self.assertEqual(sample.get("speak"), sentence)
                self.assertTrue(sample.get("zh"))
                self.assertNotEqual(sample["zh"], sentence)
                for phrase in banned:
                    self.assertNotIn(phrase, sample["zh"])
                sources[sample["source"]] = sources.get(sample["source"], 0) + 1
                if item["kind"] in {"nai", "ta", "past"} and polite_zh:
                    self.assertNotEqual(sample["zh"], polite_zh, sentence)
                self.assertNotIn("っ", [segment["t"] for segment in sample["ruby"]])
        self.assertGreater(sources.get("checked", 0), 40)
        self.assertLess(sources.get("checked", 0), 200)
        self.assertGreater(sources.get("predicate", 0), 100)
        self.assertGreater(sources.get("scene", 0) + sources.get("fresh", 0), 8000)
        self.assertGreater(sources.get("reviewed", 0), 100)
        self.assertLess(sources.get("reviewed", 0), 250)
        self.assertEqual(hidden_inflected, 0)
        nai = FORMS["j1529520"]
        by_kind = {item["kind"]: item for item in nai["items"]}
        self.assertEqual(by_kind["nai"]["sample"]["zh"], "今天不是没有时间。")
        self.assertEqual(by_kind["past"]["sample"]["zh"], "昨天没有时间。")
        self.assertNotIn("了", by_kind["past"]["sample"]["zh"])
        self.assertIn("所以", by_kind["te"]["sample"]["zh"])
        self.assertEqual(by_kind["write"]["usage"], "同一个词的另一种写法，读音和意思不变")
        self.assertIn("無い", by_kind["write"]["sample"]["speak"])
        yuku = next(item for item in FORMS["j1578850"]["items"] if item["kind"] == "read")
        self.assertIn("读音不同", yuku["usage"])
        self.assertIn("ゆく", yuku["sample"]["speak"])
        naru = next(item for item in FORMS["j1375610"]["items"] if item["kind"] == "nai")
        self.assertIn("暖かくならない", naru["sample"]["speak"])
        self.assertIn("不会", naru["sample"]["zh"])
        kiru_te = next(item for item in FORMS["j1384830"]["items"] if item["kind"] == "te")
        self.assertIn("切って", kiru_te["sample"]["speak"])
        for pack in FORMS.values():
            for item in pack["items"]:
                self.assertNotIn("活用", item.get("usage") or "")
                self.assertNotIn("连用", item.get("usage") or "")
        student = FORMS["j1206900"]["items"]
        self.assertEqual([item["surface"] for item in student], ["学生です"])
        self.assertNotIn("j1371260", FORMS)
        miru = next(item for item in FORMS["j1259290"]["items"] if item["kind"] == "masu")
        self.assertEqual(miru["sample"]["source"], "predicate")
        self.assertEqual("".join(segment["t"] for segment in miru["sample"]["ruby"]), "夜、テレビを見ます。")
        aru_nai = next(item for item in FORMS["j1296400"]["items"] if item["kind"] == "nai")
        self.assertIn("ない", aru_nai["sample"]["speak"])
        self.assertIn("没有", aru_nai["sample"]["zh"])
        iru = FORMS["j1577980"]
        self.assertNotIn("要", "".join(item["surface"] for item in iru["items"]))
        self.assertNotIn("猫", FORMS["j1546640"]["items"][0]["sample"]["speak"])
