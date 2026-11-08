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
        self.assertLess(sources.get("reviewed", 0), 450)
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
        for pack in FORMS.values():
            for item in pack["items"]:
                sample = item.get("sample") or {}
                sentence = sample.get("speak") or ""
                chinese = sample.get("zh") or ""
                self.assertNotIn("一目で分かります", sentence)
                self.assertNotIn("一看就知道", chinese)
                self.assertNotIn("広がってみ", sentence)
                self.assertNotIn("不用担心，所以很为难", chinese)
                self.assertNotIn("你还好吗，所以很为难", chinese)
        hiro = next(item for item in FORMS["j1602360"]["items"] if item["kind"] == "te")
        self.assertIn("景色が広がって", hiro["sample"]["speak"])
        self.assertNotIn("みます", hiro["sample"]["speak"])
        self.assertIn("远处", hiro["sample"]["zh"])
        muyou = next(item for item in FORMS["j1530940"]["items"] if item["kind"] == "te")
        self.assertIn("心配は無用で", muyou["sample"]["speak"])
        self.assertNotIn("困", muyou["sample"]["speak"])
        self.assertNotIn("为难", muyou["sample"]["zh"])
        hairu = next(item for item in FORMS["j1465590"]["items"] if item["kind"] == "masu")
        self.assertIn("温泉に入ります", hairu["sample"]["speak"])
        self.assertIn("温泉", hairu["sample"]["zh"])
        kawaii = next(item for item in FORMS["j1577200"]["items"] if item["kind"] == "te")
        self.assertIn("可愛くて", kawaii["sample"]["speak"])
        self.assertNotIn("一目", kawaii["sample"]["speak"])
        self.assertIn("拍", kawaii["sample"]["zh"])
        miru = next(item for item in FORMS["j1259290"]["items"] if item["kind"] == "masu")
        self.assertEqual(miru["sample"]["source"], "predicate")
        self.assertEqual("".join(segment["t"] for segment in miru["sample"]["ruby"]), "夜、テレビを見ます。")
        aru_nai = next(item for item in FORMS["j1296400"]["items"] if item["kind"] == "nai")
        self.assertIn("ない", aru_nai["sample"]["speak"])
        self.assertIn("没有", aru_nai["sample"]["zh"])
        iru = FORMS["j1577980"]
        self.assertNotIn("要", "".join(item["surface"] for item in iru["items"]))
        self.assertNotIn("猫", FORMS["j1546640"]["items"][0]["sample"]["speak"])

    def test_valency_sentences_and_honest_residual(self):
        def line(word_id, kind):
            item = next(item for item in FORMS[word_id]["items"] if item["kind"] == kind)
            return item["sample"]["speak"], item["sample"]["zh"]

        eat_ja, eat_zh = line("j1358280", "nai")
        self.assertIn("朝ごはんを食べない", eat_ja)
        self.assertIn("不吃早饭", eat_zh)
        go_ja, go_zh = line("j1578850", "ta")
        self.assertIn("昨日", go_ja)
        self.assertIn("京都", go_ja)
        self.assertIn("昨天", go_zh)
        self.assertNotIn("明天", go_zh)
        tax_ja, tax_zh = line("j1216880", "te")
        self.assertIn("税を含んで", tax_ja)
        self.assertNotIn("みます", tax_ja)
        self.assertIn("税", tax_zh)
        stuck_ja, stuck_zh = line("j1289590", "te")
        self.assertIn("困って、交番", stuck_ja)
        self.assertNotIn("困ります", stuck_ja)
        self.assertNotIn("为难", stuck_zh)
        sale_ja, sale_zh = line("j1477810", "polite")
        self.assertIn("新しいゲームを発売します", sale_ja)
        self.assertIn("游戏", sale_zh)
        name_ja, name_zh = line("j1628260", "masu")
        self.assertIn("お名前を頂けます", name_ja)
        self.assertNotIn("承蒙", name_zh)
        wrong_ja, wrong_zh = line("j1493370", "polite")
        self.assertIn("そのやり方は不正です", wrong_ja)
        self.assertNotIn("交通往来", wrong_zh)
        seat_ja, seat_zh = line("j1224880", "nai")
        self.assertIn("この席で宜しくない", seat_ja)
        self.assertIn("不可以", seat_zh)
        think_ja, think_zh = line("j1589350", "nai")
        self.assertIn("思わない", think_ja)
        self.assertIn("不觉得", think_zh)
        thought_ja, thought_zh = line("j1589350", "ta")
        self.assertIn("昨日は雨だと思った", thought_ja)
        self.assertNotIn("下雨了", thought_zh)
        self.assertIn("我以为昨天会下雨", thought_zh)
        big_ja, big_zh = line("j2082450", "polite")
        self.assertIn("影響は大です", big_ja)
        self.assertNotIn("今天很大", big_zh)
        leave_ja, leave_zh = line("j1340000", "polite")
        self.assertIn("バスは七時に出発します", leave_ja)
        self.assertIn("巴士七点出发", leave_zh)
        famous_ja, famous_zh = line("j1541620", "polite")
        self.assertIn("この店は有名です", famous_ja)
        self.assertIn("这家店很有名", famous_zh)
        self.assertNotIn("今天很有名", famous_zh)
        energy_ja, energy_zh = line("j1260720", "nai")
        self.assertIn("子供は元気じゃない", energy_ja)
        self.assertIn("没有精神", energy_zh)
        energy_polite, _energy_polite_zh = line("j1260720", "polite")
        self.assertEqual(energy_polite, "今日は元気です。")
        stamp_ja, stamp_zh = line("j1051540", "polite")
        self.assertIn("切手をコレクションします", stamp_ja)
        self.assertIn("邮票", stamp_zh)
        home_ja, home_zh = line("j1221430", "polite")
        self.assertIn("七時には帰宅します", home_ja)
        self.assertIn("七点", home_zh)
        loud_ja, loud_zh = line("j1471140", "past")
        self.assertIn("そのシャツは派手だった", loud_ja)
        self.assertNotIn("是不是", loud_zh)
        ignorant_ja, ignorant_zh = line("j1530630", "nai")
        self.assertIn("并非无知", ignorant_zh)
        self.assertNotIn("并并非", ignorant_zh)
        clear_ja, clear_zh = line("j1532410", "polite")
        self.assertEqual(clear_ja, "この説明は明確です。")
        self.assertIn("明确", clear_zh)
        self.assertNotIn("を明確です", clear_ja)
        wide_ja, wide_zh = line("j1414870", "polite")
        self.assertEqual(wide_ja, "この値上げは大幅です。")
        self.assertIn("幅度", wide_zh)
        like = next(item for item in FORMS["j1277450"]["items"] if item["kind"] == "ren")
        self.assertEqual(like["sample"]["speak"], "好きな食べ物です。")
        self.assertNotIn("これは好きな話です", like["sample"]["speak"])
        report_ja, report_zh = line("j1144630", "polite")
        self.assertIn("被害者の話では", report_ja)
        self.assertIn("繰り返しレイプします", report_ja)
        self.assertIn("会反复", report_zh)
        self.assertNotIn("報道によると", report_ja)
        riot = FORMS["j1403080"]
        self.assertEqual([item["surface"] for item in riot["items"]], [])
        self.assertIn("騒動が起きる", riot["note"])
        existing = FORMS["j1220450"]
        self.assertEqual([item["surface"] for item in existing["items"]], ["既存の"])
        self.assertIn("既存のルール", existing["items"][0]["sample"]["speak"])
        self.assertNotIn("します", "".join(item["surface"] for item in existing["items"]))
        raid_ja, raid_zh = line("j1333340", "polite")
        self.assertIn("倉庫を襲撃します", raid_ja)
        self.assertIn("半夜", raid_zh)
        self.assertNotIn("今日、", raid_ja)
        fire_ja, fire_zh = line("j1198980", "polite")
        self.assertIn("不況で会社が社員を解雇します", fire_ja)
        self.assertIn("会解雇员工", fire_zh)
        self.assertNotIn("今日、", fire_ja)
        ally_ja, ally_zh = line("j1599290", "polite")
        self.assertIn("二つの町が観光で同盟します", ally_ja)
        self.assertIn("结成同盟", ally_zh)
        pact_ja, _pact_zh = line("j1235730", "polite")
        self.assertIn("価格を協定します", pact_ja)
        meet_ja, meet_zh = line("j1285390", "polite")
        self.assertIn("駅前の時計の下で合流します", meet_ja)
        self.assertIn("会合", meet_zh)
        warn_ja, warn_zh = line("j1252360", "polite")
        self.assertIn("注意するよう警告します", warn_ja)
        self.assertIn("要注意强风", warn_zh)
        virtual = FORMS["j1187740"]
        self.assertEqual([item["surface"] for item in virtual["items"]], ["仮想の"])
        self.assertIn("仮想の町", virtual["items"][0]["sample"]["speak"])
        self.assertNotIn("します", "".join(item["surface"] for item in virtual["items"]))
        app = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
        self.assertIn("11848", app)
        self.assertIn("所以上一批是 11860", app)
        self.assertIn("data/forms.json?v=20261108-sense12", app)
        self.assertIn("data/compare.json?v=20261108-num1", app)
        lump_ja, lump_zh = line("j1161470", "polite")
        self.assertIn("料金の支払いを一括します", lump_ja)
        self.assertIn("一次性付清", lump_zh)
        self.assertNotIn("今日、", lump_ja)
        search_plain, _search_zh = line("j1418340", "suru")
        self.assertEqual(search_plain, "山で遭難者を探索する隊が出た。")
        search_polite, _search_polite_zh = line("j1418340", "polite")
        self.assertIn("山で遭難者を探索します", search_polite)
        exam = FORMS["j1257990"]
        self.assertEqual(exam["items"], [])
        self.assertIn("検定する", exam["note"])
        self.assertIn("检定考试", exam["note"])
        pay = FORMS["j1410610"]
        self.assertEqual([item["surface"] for item in pay["items"]], ["待遇の"])
        self.assertIn("待遇のいい職場", pay["items"][0]["sample"]["speak"])
        self.assertIn("待遇する", pay["note"])
        battle_ja, battle_zh = line("j1285060", "polite")
        self.assertIn("二つの軍が合戦します", battle_ja)
        self.assertIn("交战", battle_zh)
        self.assertIn("合戦が起こる", FORMS["j1285060"]["note"])
        harm_ja, harm_zh = line("j1285440", "polite")
        self.assertIn("その教材では", harm_ja)
        self.assertIn("拷問します", harm_ja)
        self.assertIn("教材", harm_zh)
        announce_ja, announce_zh = line("j1017340", "polite")
        self.assertIn("電車の遅れをアナウンスします", announce_ja)
        self.assertIn("广播", announce_zh)
        flat_ja, flat_zh = line("j1103110", "polite")
        self.assertIn("自転車がパンクします", flat_ja)
        self.assertIn("自行车会爆胎", flat_zh)
        wire_ja, wire_zh = line("j1448480", "polite")
        self.assertIn("電話を盗聴します", wire_ja)
        self.assertIn("会窃听电话", wire_zh)
        self.assertNotIn("装置", wire_zh)
        kept = {
            "j1356630": "空気を浄化する機械を置いた。",
            "j1219750": "木に寄生する植物もある。",
            "j1339980": "市長選に出馬すると聞いた。",
            "j1498260": "侮辱する言い方はやめて。",
            "j1219810": "地域に寄与する活動だ。",
            "j1416570": "クラブを脱退することにした。",
            "j1202550": "桜がもうすぐ開花するらしい。",
            "j1554480": "実家でしばらく療養することにした。",
            "j1400200": "早起きすると、一日が長く感じる。",
            "j1304740": "卒業後も、研究室に残留することにした。",
            "j1405810": "雨でも、試合は続行するそうだ。",
            "j1594740": "過去の失敗に執着するのは、もうやめたい。",
            "j1215040": "試合を観覧する席を、前もって取った。",
            "j1221390": "お盆には、実家へ帰省する予定だ。",
            "j1318990": "その賞は辞退すると、本人が言っていた。",
        }
        for word_id, sentence in kept.items():
            self.assertEqual(line(word_id, "suru")[0], sentence)
        for word_id in ("j1146920", "j1228690", "j1200840", "j1480310", "j1059680"):
            self.assertEqual(FORMS[word_id]["items"], [])
        newlywed = FORMS["j1361820"]
        self.assertEqual([item["surface"] for item in newlywed["items"]], ["新婚の"])
        self.assertIn("新婚の二人", newlywed["items"][0]["sample"]["speak"])
        seat_ja, seat_zh = line("j1543750", "polite")
        self.assertEqual(seat_ja, "席を予約します。")
        self.assertEqual(seat_zh, "会订座位。")
        outage_ja, outage_zh = line("j1435020", "polite")
        self.assertEqual(outage_ja, "夜中に一時間ほど停電します。")
        self.assertNotIn("昨夜", outage_ja)
        self.assertIn("会停", outage_zh)
        know_ja, know_zh = line("j1349480", "polite")
        self.assertEqual(know_ja, "その件は承知します。")
        self.assertNotIn("すでに", know_ja)
        self.assertEqual(know_zh, "那件事我知道。")
        enforce_ja, enforce_zh = line("j1319630", "polite")
        self.assertEqual(enforce_ja, "裁判所が判決を執行します。")
        self.assertNotIn("昨日", enforce_ja)
        self.assertEqual(enforce_zh, "法院会执行判决。")
        birth_ja, birth_zh = line("j1339010", "polite")
        self.assertEqual(birth_ja, "妹が無事に出産します。")
        self.assertNotIn("昨夜", birth_ja)
        self.assertEqual(birth_zh, "妹妹会平安分娩。")
        change_ja, change_zh = line("j1510790", "masu")
        self.assertEqual(change_ja, "予定が急に変わります。")
        self.assertEqual(change_zh, "计划会突然变。")
        change_nai, change_nai_zh = line("j1510790", "nai")
        self.assertEqual(change_nai, "予定が急に変わらない。")
        self.assertNotEqual(change_nai, "今日は変わらない。")
        self.assertIn("不会", change_nai_zh)
        hit_ja, hit_zh = line("j1448810", "masu")
        self.assertEqual(hit_ja, "ボールが頭に当たります。")
        self.assertEqual(hit_zh, "球会碰到头。")
        hit_nai, _hit_nai_zh = line("j1448810", "nai")
        self.assertEqual(hit_nai, "ボールが頭に当たらない。")
        self.assertNotEqual(hit_nai, "今日は当たらない。")
        debut_ja, debut_zh = line("j1083630", "polite")
        self.assertEqual(debut_ja, "その歌手は来年デビューします。")
        self.assertEqual(debut_zh, "那位歌手明年会出道。")
        self.assertNotIn("去年", debut_ja)
        renew_ja, renew_zh = line("j1637820", "polite")
        self.assertEqual(renew_ja, "あのカフェは来月リニューアルします。")
        self.assertEqual(renew_zh, "那家咖啡馆下个月会重新装修。")
        self.assertNotIn("先月", renew_ja)
        leap_ja, leap_zh = line("j1485560", "polite")
        self.assertEqual(leap_ja, "売上が来年から飛躍します。")
        self.assertEqual(leap_zh, "销售额从明年起会大幅跃升。")
        grow_ja, grow_zh = line("j1403160", "polite")
        self.assertEqual(grow_ja, "観光客が去年より増加します。")
        self.assertEqual(grow_zh, "游客会比去年增加。")
        meet_up_ja, meet_up_zh = line("j1588140", "polite")
        self.assertEqual(meet_up_ja, "三時から先方と打ち合わせします。")
        self.assertNotIn("予定を", meet_up_ja)
        self.assertIn("对方", meet_up_zh)
        pioneer_ja, pioneer_zh = line("j1593680", "polite")
        self.assertEqual(pioneer_ja, "その会社はこの分野の先駆けです。")
        self.assertNotIn("先駆けします", pioneer_ja)
        self.assertIn("先驱", pioneer_zh)
        seem_ja, seem_zh = line("j1605840", "polite")
        self.assertEqual(seem_ja, "彼は来ないようです。")
        self.assertNotIn("よいます", seem_ja)
        self.assertIn("好像", seem_zh)
        self.assertNotIn("来ないよいます", json.dumps(FORMS, ensure_ascii=False))
        self.assertEqual(len(FORMS), 3517)
        scare_ja, scare_zh = line("j1226360", "polite")
        self.assertEqual(scare_ja, "その音にびっくりします。")
        self.assertEqual(scare_zh, "会被那个声音吓一跳。")
        lost_ja, lost_zh = line("j1267100", "nai")
        self.assertEqual(lost_ja, "急な質問に、つい戸惑わない。")
        self.assertEqual(lost_zh, "突然被提问，一下子就不会慌。")
        excess_ja, excess_zh = line("j1196170", "past")
        self.assertEqual(excess_ja, "昨日、塩分の取りすぎは過剰だった。")
        self.assertEqual(excess_zh, "昨天盐摄取得太多，就是过量。")
        drunk_ja, drunk_zh = line("j1372650", "masu")
        self.assertEqual(drunk_ja, "お酒を飲むと酔います。")
        self.assertNotIn("来ない", drunk_ja)
        self.assertIn("会醉", drunk_zh)
        self.assertNotIn("j1409800", FORMS)
        self.assertNotIn("j1551240", FORMS)
        cover_ja, cover_zh = line("j1588790", "polite")
        self.assertEqual(cover_ja, "試合で友達が彼を援護します。")
        self.assertNotIn("準備", cover_ja)
        self.assertIn("支援他", cover_zh)
        self.assertIn("航班延误", FORMS["j1111060"]["note"])
        self.assertIn("急弯", FORMS["j1036560"]["note"])
        self.assertIn("洗发水", FORMS["j1061930"]["note"])
        self.assertIn("吐司", FORMS["j1084540"]["note"])
        self.assertNotIn("562 个", app)
        self.assertNotIn("482 个", app)
        account = FORMS["j1198430"]
        self.assertFalse(any("します" in item["surface"] for item in account["items"]))
        self.assertIn("会计", account["note"])
        self.assertIn("会計する", account["note"])
        allowance = FORMS["j1598240"]
        self.assertFalse(any("します" in item["surface"] for item in allowance["items"]))
        self.assertIn("津贴", allowance["note"])
        self.assertIn("手当する", allowance["note"])
        screen = FORMS["j1081990"]
        self.assertFalse(any("します" in item["surface"] for item in screen["items"]))
        self.assertIn("显示屏", screen["note"])
        transfer = [item["surface"] for item in FORMS["j1600460"]["items"]]
        self.assertIn("乗換", transfer)
        self.assertFalse(any(surface.endswith(("する", "します")) for surface in transfer))
        ultimate = FORMS["j1230040"]
        self.assertEqual([item["surface"] for item in ultimate["items"]], ["究極の"])
        self.assertIn("究極の選択", ultimate["items"][0]["sample"]["speak"])
        self.assertNotIn("します", "".join(item["surface"] for item in ultimate["items"]))
        self.assertIn("究極する", ultimate["note"])
        self.assertEqual(FORMS["j1135430"]["items"], [])
        self.assertIn("显示器", FORMS["j1135430"]["note"])
        self.assertEqual(FORMS["j1075820"]["items"], [])
        self.assertIn("回合", FORMS["j1075820"]["note"])

        bare = 0
        da_items = 0
        ren_items = 0
        suru_words = set()
        na_items = 0
        verb_items = 0
        min_rank = 99999
        for word in VOCAB["words"]:
            pack = FORMS.get(word["id"])
            if not pack:
                continue
            for item in pack["items"]:
                sentence = (item.get("sample") or {}).get("speak") or ""
                surface = item.get("surface") or ""
                if sentence == f"今日は{surface}だ。":
                    da_items += 1
                if sentence.startswith("これは") and sentence.endswith("な話です。"):
                    ren_items += 1
                if sentence in {f"今日は{surface}。", f"今日、{surface}。", f"昨日は{surface}。", f"昨日、{surface}。"}:
                    bare += 1
                    if word["pos"] == "suru":
                        suru_words.add(word["id"])
                        min_rank = min(min_rank, word["rank"])
                    elif word["pos"] == "na-adj":
                        na_items += 1
                    elif word["pos"] == "verb":
                        verb_items += 1
        self.assertEqual(verb_items, 0)
        self.assertEqual(len(suru_words), 0)
        self.assertEqual(na_items, 1)
        self.assertEqual(da_items, 0)
        self.assertEqual(ren_items, 0)
        self.assertEqual(bare, 3)
        self.assertEqual(sum(len(pack["items"]) for pack in FORMS.values()), 11848)
        for word in VOCAB["words"]:
            if word["pos"] != "suru" or word["rank"] < 5248 or word["rank"] > 7997:
                continue
            pack = FORMS[word["id"]]
            for item in pack["items"]:
                sentence = (item.get("sample") or {}).get("speak") or ""
                surface = item.get("surface") or ""
                self.assertNotIn(
                    sentence,
                    {f"今日、{surface}。", f"今日は{surface}。", f"昨日、{surface}。", f"昨日は{surface}。"},
                    word["word"],
                )
        for word in VOCAB["words"]:
            if word["pos"] != "na-adj":
                continue
            pack = FORMS.get(word["id"])
            if not pack:
                continue
            for item in pack["items"]:
                sentence = (item.get("sample") or {}).get("speak") or ""
                surface = item.get("surface") or ""
                if f"を{surface}" not in sentence:
                    continue
                rest = sentence.split(f"を{surface}", 1)[1]
                if rest.startswith("に"):
                    continue
                copula = item["kind"] in {"polite", "nai", "past", "te"} and surface.endswith(("です", "じゃない", "だった", "で"))
                bare_dict = item["kind"] == "dict" and (rest == "" or rest[:1] in "。だ、")
                self.assertFalse(copula or bare_dict, sentence)
