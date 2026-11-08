import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))

import readings


def marked(text, lexicon=None):
    segments, roma, gaps = readings.annotate_japanese(text, lexicon)
    shown = "".join(f"{segment['t']}[{segment['r']}]" if segment.get("r") else segment["t"] for segment in segments)
    return shown, roma, gaps


class RomajiRules(unittest.TestCase):
    def test_long_vowels_stay_split(self):
        self.assertEqual(readings.romaji("きょう"), "kyou")
        self.assertEqual(readings.romaji("おおきい"), "ookii")
        self.assertEqual(readings.romaji("えいご"), "eigo")

    def test_choonpu_sokuon_and_hatsuon(self):
        self.assertEqual(readings.romaji("コーヒー"), "koohii")
        self.assertEqual(readings.romaji("がっこう"), "gakkou")
        self.assertEqual(readings.romaji("あっ"), "a'")
        self.assertEqual(readings.romaji("げんいん"), "gen'in")

    def test_headword_alignment_keeps_the_whole_word(self):
        self.assertEqual(readings.ruby_for("今日", "きょう"), [{"t": "今日", "r": "きょう"}])
        self.assertEqual(readings.ruby_for("見る", "みる"), [{"t": "見", "r": "み"}, {"t": "る"}])
        self.assertIsNone(readings.romaji("漢字"))


class SpokenContext(unittest.TestCase):
    def test_particles_and_dictionary_words(self):
        shown, roma, gaps = marked("今日は学校が休みです。")
        self.assertEqual(gaps, [])
        self.assertIn("今日[きょう]", shown)
        self.assertIn("は[わ]", shown)
        self.assertIn("学校[がっこう]", shown)
        self.assertIn("kyou wa gakkou", roma)

    def test_greetings_and_frozen_topic_wa(self):
        self.assertEqual(readings.annotate_japanese("こんにちは。")[1].split("。")[0], "konnichiwa")
        self.assertEqual(readings.annotate_japanese("こんばんは。")[1].split("。")[0], "konbanwa")
        self.assertIn("dewa", readings.annotate_japanese("では、また来週。")[1])
        self.assertIn("soredewa", readings.annotate_japanese("それでは、また明日。")[1])
        self.assertIn("matawa", readings.annotate_japanese("バス又は電車で行く。")[1])
        self.assertIn("jitsuwa", readings.annotate_japanese("実は、今日休みたい。")[1])
        self.assertIn("seiha", readings.annotate_japanese("全国制覇を目指す。")[1])
        self.assertNotIn("konnichiha", readings.annotate_japanese("こんにちは。")[1])
        self.assertNotIn("konbanha", readings.annotate_japanese("こんばんは。")[1])

    def test_wo_is_o_and_ha_inside_a_word_stays_ha(self):
        _, school, _ = marked("学校を休んだ。")
        self.assertIn("gakkou o yasun", school)
        _, flower, _ = marked("花見に行く。")
        self.assertIn("hanami", flower)
        self.assertNotIn("wanami", flower)

    def test_counters_and_ages(self):
        self.assertIn("hitori", marked("一人で生活している。")[1])
        self.assertIn("mikka", marked("雨が三日続く。")[1])
        self.assertIn("yonin", marked("四人で行く。")[1])
        shown, roma, _ = marked("飲酒は二十歳になってからだよ。")
        self.assertIn("二十歳[はたち]", shown)
        self.assertIn("wa hatachi", roma)
        self.assertIn("juu", marked("今日中は無理だ。")[1])

    def test_minutes_depend_on_context(self):
        self.assertIn("jippun", marked("家まで歩いて十分だ。")[1])
        self.assertIn("juubun", marked("簡易な説明で十分だよ。")[1])
        self.assertIn("nijippun", marked("二十分待った。")[1])
        third = marked("三分の一を食べる。")[1]
        self.assertIn("bunno", third)
        self.assertNotIn("pun", third)
        self.assertIn("sanpun", marked("三分待った。")[1])

    def test_rendaku_and_rescue(self):
        self.assertIn("sanbyaku", marked("三百円です。")[1])
        shown, roma, gaps = marked("中々進まない。", {"中々": "なかなか"})
        self.assertEqual(gaps, [])
        self.assertIn("中々[なかなか]", shown)
        self.assertIn("nakanaka", roma)

    def test_missing_reading_is_not_invented(self):
        segments, _roma, gaps = readings.annotate_japanese("𠮷野家に行く。")
        bare = next(segment for segment in segments if "𠮷" in segment["t"])
        self.assertNotIn("r", bare)
        self.assertIn("𠮷", gaps)

    def test_sokuon_stays_with_the_following_kana(self):
        segments, roma, gaps = readings.annotate_japanese("今、雨が降ってる。")
        self.assertEqual(gaps, [])
        self.assertNotIn("っ", [segment["t"] for segment in segments])
        tteru = next(segment for segment in segments if segment["t"] == "ってる")
        self.assertEqual(tteru["roma"], "tteru")
        self.assertIn("tteru", roma)

    def test_sokuon_boundary_doubles_the_consonant(self):
        yatte = readings.annotate_japanese("やって")[0]
        self.assertEqual([segment["t"] for segment in yatte], ["やって"])
        self.assertEqual(yatte[0]["roma"], "yatte")
        self.assertNotIn("'", yatte[0]["roma"])
        magatte = readings.annotate_japanese("まがってください")[0]
        self.assertTrue(any(segment["t"] == "まがって" and segment["roma"] == "magatte" for segment in magatte))
        self.assertFalse(any(segment.get("roma", "").endswith("'") for segment in magatte))

    def test_katakana_keeps_a_hiragana_tier(self):
        segment = readings.annotate_surface("コーヒー", "こーひー")[0]
        self.assertEqual(segment["r"], "こーひー")
        self.assertEqual(segment["roma"], "koohii")


class NoteCitations(unittest.TestCase):
    def test_context_names_the_sweet_and_not_the_headword(self):
        segments, _roma, _gaps = readings.annotate_mixed("点心「最中」读もなか。这里读さいちゅう。", set(), {})
        cited = next(segment for segment in segments if segment["t"] == "最中")
        self.assertEqual(cited["r"], "もなか")
        self.assertNotEqual(cited.get("r"), "さいちゅう")
        self.assertEqual("".join(segment["t"] for segment in segments), "点心「最中」读もなか。这里读さいちゅう。")

    def test_glued_chinese_does_not_keep_the_kana(self):
        note = "和いい是同一个词。随便说话用いい，念词典形、稍郑重时用よい。"
        segments, _roma, _gaps = readings.annotate_mixed(note, set(), {})
        self.assertFalse(any("用" in segment["t"] and "い" in segment["t"] for segment in segments))
        ii = [segment for segment in segments if segment["t"] == "いい"]
        self.assertEqual(len(ii), 2)
        self.assertTrue(all(segment["roma"] == "ii" for segment in ii))
        self.assertEqual("".join(segment["t"] for segment in segments), note)

    def test_authored_readings_for_ambiguous_kanji(self):
        lexicon = {"被る": "かぶる"}
        segments, _roma, _gaps = readings.annotate_mixed("裤子用穿く，帽子用被る。翘曲是反る。", set(lexicon), lexicon)
        found = {segment["t"]: segment.get("r") for segment in segments}
        self.assertEqual(found["穿く"], "はく")
        self.assertEqual(found["被る"], "かぶる")
        self.assertEqual(found["反る"], "そる")
        self.assertNotEqual(found["反る"], "かえる")

    def test_chinese_month_is_not_read_as_japanese(self):
        segments, _roma, _gaps = readings.annotate_mixed("四月份里的一个东西。", {"四月": "しがつ", "西": "にし"}, {"四月": "しがつ", "西": "にし"})
        self.assertEqual(segments, [{"t": "四月份里的一个东西。"}])

    def test_kana_citation_is_one_run_and_chinese_stays_plain(self):
        note = "问方法用どうやって。位置有うしろ、した。右转说まがってください。学校是がっこう。"
        segments, roma, _gaps = readings.annotate_mixed(note, set(), {})
        found = {segment["t"]: segment.get("roma") for segment in segments}
        self.assertEqual(found["どうやって"], "douyatte")
        self.assertEqual(found["うしろ"], "ushiro")
        self.assertEqual(found["した"], "shita")
        self.assertEqual(found["まがってください"], "magattekudasai")
        self.assertEqual(found["がっこう"], "gakkou")
        self.assertNotIn("'", roma)
        self.assertNotIn("ya'", roma)
        self.assertEqual("".join(segment["t"] for segment in segments), note)
        chinese = readings.annotate_mixed("认识了这个词。", set(), {})[0]
        self.assertEqual(chinese, [{"t": "认识了这个词。"}])


if __name__ == "__main__":
    unittest.main()
