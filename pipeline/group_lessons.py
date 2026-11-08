"""Lessons for contrast groups that the stock antonym line does not teach.

Question words, positions, and directions are phrase cards. Their sentences
are not given frequency ranks and are not inserted into the 8000-word list.
Automatic antonym pairs each get their own explanation and two spoken
examples. Five dictionary pairings are not clean opposites; the note says
which sense the card actually has.
"""

from __future__ import annotations

import re

from readings import annotate_japanese, annotate_mixed, annotate_surface, kata_to_hira, romaji
from readings import _segment_romaji

KANJI = re.compile(r"[一-龯]")
STOCK_NOTE = "词典里标为反义。具体怎么用，看各自的例句。"

# Published ids that the earlier resolver attached to the wrong headword.
MEMBER_FIXES = {
    "koko": {"j1578150": "j1288810"},  # 九 -> ここ
    "days": {"j1221130": "j1579260"},  # 機能 -> 昨日
    "weight": {"j1589320": "j1335750"},  # 思い -> 重い
    "wh": {"j1268060": "j1188760"},  # 五 -> いつ
}
TEMP_IDS = ["j1556730", "j1210360", "j1467720", "j1343460", "j1586420"]

LESSONS = {
    "ant-j1338240-j1465590": {
        "note": "进房间、上车用入る，助词用に。从房间出来、车到站用出る，离开某个地方时助词用を。礼貌形是入ります、出ます。原形是入る、出る。",
        "lines": [("部屋に入ります。", "进房间。"), ("部屋を出ます。", "离开房间。")],
    },
    "ant-j1155060-j1155120": {
        "note": "以上是这个数和比它大的，以下是这个数和比它小的。十人以上、十人以下都包含十个人。它们接在数量后面，不是动词，礼貌说法加です。",
        "lines": [("十人以上です。", "十个人及以上。"), ("十人以下です。", "十个人及以下。")],
    },
    "ant-j1531040-j1541690": {
        "note": "不用付钱说無料，要付钱说有料。礼貌说法加です。原形就是这两个名词。",
        "lines": [("入場は無料です。", "入场免费。"), ("入場は有料です。", "入场收费。")],
    },
    "ant-j1184170-j1352320": {
        "title": "给对方，和放低",
        "note": "这张卡的あげる是把东西交给别人，礼貌形是あげます。下げる是把东西放低或拿下来，礼貌形是下げます。词典把往上和往下配成一对，所以它们在一组。给别人还要和くれる、もらう一起看。",
        "lines": [("妹に本をあげます。", "把书给妹妹。"), ("棚から箱を下げます。", "把箱子从架子上拿下来。")],
    },
    "ant-j1386840-j1401110": {
        "note": "絶対是绝对、一定，口语常说絶対に行きます。相対是相对的，多在说明里用，很少和絶対放在同一句里互换。相対です是礼貌说法。",
        "lines": [("明日は絶対に行きます。", "明天一定去。"), ("価値は相対です。", "价值是相对的。")],
    },
    "ant-j1293850-j1294220": {
        "note": "最高可以说最好，也可以说程度最高。最低是最低，口语里也说最差。礼貌说法加です。原形是最高、最低。",
        "lines": [("今日は最高です。", "今天最棒。"), ("今日は最低です。", "今天最差。")],
    },
    "ant-j1203250-j1457730": {
        "note": "外是外面。内是里面，也可以说以内。人在某处用います，东西用あります。礼貌形是あります。原形是ある。",
        "lines": [("鍵は外にあります。", "钥匙在外面。"), ("鍵は内にあります。", "钥匙在里面。")],
    },
    "ant-j1444800-j1619510": {
        "note": "登場是出场、上台。退場是离开场地。礼貌形加します。原形是登場する、退場する。",
        "lines": [("主役が登場します。", "主角出场。"), ("主役が退場します。", "主角退场。")],
    },
    "ant-j1165790-j1454970": {
        "note": "一般是普通、通常，后面常用の。特殊是不一般，它是な形容词，后面常用な。礼貌说法是特殊です。",
        "lines": [("一般の方法です。", "这是一般的做法。"), ("特殊な方法です。", "这是特殊的做法。")],
    },
    "ant-j1279170-j1327180": {
        "note": "比赛里攻是攻撃，守是守備。礼貌形加します。这是比赛用语。原形是攻撃する、守備する。",
        "lines": [("前半は攻撃します。", "上半场进攻。"), ("後半は守備します。", "下半场防守。")],
    },
    "ant-j1202760-j1333040": {
        "note": "開始是开始，終了是结束，都偏一点书面。口语也说始める、終わる。礼貌形加します。",
        "lines": [("会議を開始します。", "开始开会。"), ("会議を終了します。", "结束会议。")],
    },
    "ant-j1252560-j1335750": {
        "note": "说行李、负担重用重い，说分量轻、脚步轻用軽い。礼貌形加です。原形不加です，就是重い、軽い。",
        "lines": [("この箱は重いです。", "这个箱子重。"), ("この箱は軽いです。", "这个箱子轻。")],
    },
    "ant-j1083300-j1138270": {
        "title": "现场演出，和滞销",
        "note": "ライブ是现场演出。这张デッド是卖不动、滞销，不是演唱会的反面。词典按 live 和 dead 配成一对，不要当成热和冷那样互换。礼貌说法加です。",
        "lines": [("今夜はライブです。", "今晚有现场演出。"), ("この在庫はデッドです。", "这批库存滞销。")],
    },
    "ant-j1153930-j1218560": {
        "note": "安全是安全，危険是危险。礼貌说法加です。原形是安全、危険。",
        "lines": [("この道は安全です。", "这条路安全。"), ("この道は危険です。", "这条路危险。")],
    },
    "ant-j1157000-j1460850": {
        "note": "難しい是难。易しい是容易。同一个读音やさしい写成優しい是温柔，不是这张卡。礼貌形加です。",
        "lines": [("この問題は難しいです。", "这道题难。"), ("この問題は易しいです。", "这道题容易。")],
    },
    "ant-j1184160-j1352290": {
        "note": "价格、温度自己往上是上がる，往下是下がる。礼貌形是上がります、下がります。这是非过去，不是已经升完。人去调节时用上げる、下げる。",
        "lines": [("値段が上がります。", "价格会上涨。"), ("値段が下がります。", "价格会下降。")],
    },
    "ant-j1294000-j1294180": {
        "note": "最大是最大，最小是最小。礼貌说法加です。",
        "lines": [("この箱は最大です。", "这个箱子是最大的。"), ("この箱は最小です。", "这个箱子是最小的。")],
    },
    "ant-j1527070-j1582000": {
        "note": "敵是对手、敌方。味方是站在自己这边的人。礼貌说法加です。",
        "lines": [("彼は敵です。", "他是对手。"), ("彼は味方です。", "他是自己人。")],
    },
    "ant-j1362640-j1390800": {
        "note": "深い是深，浅い是浅。礼貌形加です。原形是深い、浅い。",
        "lines": [("この川は深いです。", "这条河深。"), ("この川は浅いです。", "这条河浅。")],
    },
    "ant-j1203270-j1448810": {
        "title": "碰上，和摘下",
        "note": "当たる是碰上、猜中。外す是摘下，也可以说没打中。这两句不是同一件事的正反面。礼貌形是当たります、外します。",
        "lines": [("ボールが頭に当たります。", "球会碰到头。"), ("帽子を外します。", "把帽子摘下来。")],
    },
    "ant-j1318340-j1328240": {
        "note": "自动是自動，要人动手是手動。礼貌说法加です。",
        "lines": [("このドアは自動です。", "这扇门是自动的。"), ("このドアは手動です。", "这扇门是手动的。")],
    },
    "ant-j1489350-j1550190": {
        "title": "背面，和表格",
        "note": "裏是背面。这张表读ひょう，是表格，不是正面的おもて。不要当成里和外这一对。礼貌请求用見てください，原形是見る。",
        "lines": [("紙の裏に名前を書きます。", "把名字写在纸的背面。"), ("この表を見てください。", "请看这张表。")],
    },
    "ant-j1016610-j1076980": {
        "note": "口语里调高、放大说アップ，调低说ダウン。礼貌形加します。原形是アップする、ダウンする。",
        "lines": [("音量をアップします。", "把音量调高。"), ("音量をダウンします。", "把音量调低。")],
    },
    "ant-j1224340-j1363170": {
        "note": "真是真的，读しん。偽是假的，读にせ。更口语常说本当、偽物。礼貌说法加です。",
        "lines": [("その話は真です。", "那件事是真的。"), ("その話は偽です。", "那件事是假的。")],
    },
    "ant-j1497960-j1609560": {
        "note": "負け是输，勝ち是赢。说这场比赛的结果时用です。",
        "lines": [("今日の試合は負けです。", "今天这场比赛是输。"), ("今日の試合は勝ちです。", "今天这场比赛是赢。")],
    },
    "ant-j1349070-j1407860": {
        "note": "多数是许多，少数是少数。后面常用の。人会来用来ます，原形是来る。",
        "lines": [("多数の人が来ます。", "很多人会来。"), ("少数の人が来ます。", "少数人会来。")],
    },
    "ant-j1304200-j1480670": {
        "note": "反対是反对。賛成是赞成，也可以说賛成する。礼貌说法是反対です、賛成です。",
        "lines": [("その案には反対です。", "我反对那个方案。"), ("その案には賛成です。", "我赞成那个方案。")],
    },
    "ant-j1263120-j1602440": {
        "note": "数量自己变少是減る，自己变多是増える。人去减少要用減らす。礼貌形是減ります、増えます。",
        "lines": [("水が減ります。", "水会变少。"), ("水が増えます。", "水会变多。")],
    },
    "ant-j1346240-j1472610": {
        "note": "勝利是胜利，敗北是败北，都偏书面。口语更常说勝つ、負ける。礼貌形加します。",
        "lines": [("チームが勝利します。", "队伍会胜利。"), ("チームが敗北します。", "队伍会失败。")],
    },
    "ant-j1157760-j1377390": {
        "note": "異常是不正常，正常是正常。礼貌说法加です。",
        "lines": [("この値は異常です。", "这个数值异常。"), ("この値は正常です。", "这个数值正常。")],
    },
    "ant-j1494860-j1512610": {
        "note": "便利是方便，不便是不方便。礼貌说法加です。原形是便利、不便。",
        "lines": [("この店は便利です。", "这家店方便。"), ("この店は不便です。", "这家店不方便。")],
    },
    "ant-j1263110-j1602880": {
        "note": "人把数量变多用増やす，变少用減らす。自己变多用増える，自己变少用減る。礼貌形是増やします、減らします。",
        "lines": [("席を増やします。", "会增加座位。"), ("席を減らします。", "会减少座位。")],
    },
    "ant-j1310180-j1330790": {
        "note": "収入是进账，支出是花出去的钱。两句都是在说这笔钱是什么，礼貌说法加です。",
        "lines": [("今月の収入です。", "这是这个月的收入。"), ("今月の支出です。", "这是这个月的支出。")],
    },
    "ant-j1420840-j1421180": {
        "note": "地下是地下，地上是地面上。东西在某处用あります。礼貌形是あります，原形是ある。",
        "lines": [("駅は地下にあります。", "车站在地下。"), ("出口は地上にあります。", "出口在地面。")],
    },
    "ant-j1467720-j1556730": {
        "note": "熱い是东西烫，冷たい是摸上去凉。天气热用暑い，天气冷用寒い，不是这一对。礼貌形加です。",
        "lines": [("このスープは熱いです。", "这汤烫。"), ("このスープは冷たいです。", "这汤凉。")],
    },
    "ant-j1263210-j1403160": {
        "note": "増加、減少偏书面，说的是数量变多、变少。口语说増える、減る。礼貌形加します。",
        "lines": [("人口が増加します。", "人口会增加。"), ("人口が減少します。", "人口会减少。")],
    },
    "ant-j1185200-j1353320": {
        "note": "上手是擅长，读じょうず，不是うわて。下手是不擅长，读へた。礼貌说法加です。",
        "lines": [("彼は料理が上手です。", "他做饭做得好。"), ("私は料理が下手です。", "我做饭做得不好。")],
    },
    "ant-j1449180-j1643910": {
        "note": "选举里当选是当選，没选上是落選。礼貌形加します。原形是当選する、落選する。",
        "lines": [("彼が当選します。", "他会当选。"), ("彼が落選します。", "他会落选。")],
    },
    "ant-j1245020-j1426190": {
        "note": "具体是能举出例子。抽象是不落到具体事物。日常更常说具体的、抽象的。这两张卡的词本身可以加です。",
        "lines": [("この説明は具体です。", "这个说明是具体的。"), ("この説明は抽象です。", "这个说明是抽象的。")],
    },
    "ant-j1454970-j1602820": {
        "note": "特殊是只在这里这样。普遍是到处都这样，偏书面。礼貌说法加です。",
        "lines": [("この考えは特殊です。", "这个想法特殊。"), ("この考えは普遍です。", "这个想法普遍。")],
    },
    "ant-j1281180-j1482990": {
        "note": "否定是说不是那样。肯定是说是那样。礼貌形加します。原形是否定する、肯定する。",
        "lines": [("その説を否定します。", "会否定那种说法。"), ("その説を肯定します。", "会肯定那种说法。")],
    },
    "ant-j1232410-j1349470": {
        "note": "拒否是拒绝，承諾是答应。口语拒绝也说断る。礼貌形加します。",
        "lines": [("その依頼を拒否します。", "会拒绝那个请求。"), ("その依頼を承諾します。", "会答应那个请求。")],
    },
    "ant-j1417550-j1501350": {
        "note": "単純是单纯、不复杂。複雑是复杂。礼貌说法加です。",
        "lines": [("この手順は単純です。", "这个步骤单纯。"), ("この手順は複雑です。", "这个步骤复杂。")],
    },
    "ant-j1273170-j1311110": {
        "title": "公共，和「我」",
        "note": "公是公共、公开，读おおやけ。这张私是我，读わたし。词典里和公相对的私常常是私人的，那一层不要和我当成同一个用法。礼貌说法是私は学生です。",
        "lines": [("この公園は公のものです。", "这个公园是公共的。"), ("私は学生です。", "我是学生。")],
    },
    "ant-j1529930-j1541290": {
        "note": "有効是还算数，無効是不算数。礼貌说法加です。",
        "lines": [("この券は有効です。", "这张券有效。"), ("この券は無効です。", "这张券无效。")],
    },
    "ant-j1184690-j1352880": {
        "note": "上記是上面写过的，读じょうき。下記是下面要写的，读かき。多在通知和邮件里用。",
        "lines": [("上記の通りです。", "如上所述。"), ("下記の通りです。", "如下所述。")],
    },
    "ant-j1115630-j1126980": {
        "note": "プラス是加上，マイナス是减去。礼貌形加します。原形是プラスする、マイナスする。",
        "lines": [("一点をプラスします。", "加一分。"), ("一点をマイナスします。", "减一分。")],
    },
    "ant-j1367380-j1439580": {
        "note": "人工是人做的，天然是本来就有的。礼貌说法加です。",
        "lines": [("この池は人工です。", "这个池塘是人工的。"), ("この水は天然です。", "这水是天然的。")],
    },
    "ant-j1418640-j1429850": {
        "note": "長期是长期，短期是短期。后面常用の。礼貌说法加です。",
        "lines": [("これは長期の計画です。", "这是长期的计划。"), ("これは短期の計画です。", "这是短期的计划。")],
    },
    "ant-j1538820-j1538870": {
        "note": "从国外买进来是輸入，卖到国外是輸出。礼貌形加します。原形是輸入する、輸出する。",
        "lines": [("茶を輸入します。", "会进口茶。"), ("茶を輸出します。", "会出口茶。")],
    },
    "ant-j1352190-j1609810": {
        "note": "上がり、下がり是上升、下降这两个名词。动词是上がる、下がる。礼貌说法加です。",
        "lines": [("気温の上がりです。", "这是气温上升。"), ("気温の下がりです。", "这是气温下降。")],
    },
    "ant-j1339220-j1466360": {
        "note": "出場是上场参赛。入場是进入会场。礼貌形加します。原形是出場する、入場する。",
        "lines": [("選手が試合に出場します。", "选手会出场比赛。"), ("観客が会場に入場します。", "观众会入场。")],
    },
    "ant-j1233630-j1330450": {
        "note": "供給是提供出去。这张需要读じゅよう，是需求，不是动词要る。需要があります是有需求。供给的礼貌形是供給します。",
        "lines": [("店が水を供給します。", "店里会供水。"), ("水の需要があります。", "有对水的需求。")],
    },
    "ant-j1457730-j1605940": {
        "note": "余所是别处、外人那边，读よそ。内这里是自己家里、自己人里面，读うち，不是以内那个数字用法。礼貌说法加です。",
        "lines": [("それは余所の話です。", "那是别处的事。"), ("これは内の話です。", "这是自己人之间的事。")],
    },
    "ant-j1215520-j1431110": {
        "note": "直接是自己对本人。間接是经过别人或别的步骤。直接听常用直接聞く，不加に。礼貌形是聞きます，原形是聞く。",
        "lines": [("人を介して間接に聞きます。", "通过别人间接打听。"), ("彼に直接聞きます。", "直接问他。")],
    },
    "ant-j1014680-j1074280": {
        "note": "比赛里セーフ是安全、没出局。アウト是出局。礼貌说法加です。",
        "lines": [("ランナーはセーフです。", "跑垒员安全。"), ("ランナーはアウトです。", "跑垒员出局。")],
    },
}


def _phrases():
    return [
        {
            "id": "ask-wh",
            "title": "什么时候、哪里、谁、怎么样",
            "note": "问时间用いつ，问地方用どこ，问人用だれ。怎么样要分开：问状态或看法用どう，问方法用どうやって。每张卡先给礼貌问句，下面再给熟人可以说的原形。更客气地问人可以说どなた，这里用だれ。",
            "wordIds": ["j1188760", "j1577140", "j1416830", "j1008910"],
            "phrases": [
                {
                    "id": "phrase-when",
                    "word": "いつ",
                    "kana": "いつ",
                    "gloss": "什么时候",
                    "posLabel": "问时间",
                    "note": "问时间。礼貌问句用ますか。原形是来る。",
                    "example": ("次の電車はいつ来ますか。", "下一班电车什么时候来？"),
                    "plain": ("次の電車はいつ来る？", "下一班电车什么时候来？"),
                },
                {
                    "id": "phrase-where",
                    "word": "どこ",
                    "kana": "どこ",
                    "gloss": "哪里",
                    "posLabel": "问地点",
                    "note": "问地点。礼貌问句用ありますか。原形是ある。",
                    "example": ("駅はどこにありますか。", "车站在哪里？"),
                    "plain": ("駅はどこにある？", "车站在哪里？"),
                },
                {
                    "id": "phrase-who",
                    "word": "だれ",
                    "kana": "だれ",
                    "gloss": "谁",
                    "posLabel": "问人",
                    "note": "问人。礼貌问句用ますか。更客气可以说どなた。原形是来る。也写誰。",
                    "example": ("明日はだれが来ますか。", "明天谁来？"),
                    "plain": ("明日はだれが来る？", "明天谁来？"),
                },
                {
                    "id": "phrase-how-state",
                    "word": "どう",
                    "kana": "どう",
                    "gloss": "怎么样（状态、看法）",
                    "posLabel": "问状态",
                    "note": "问状态或看法。礼貌说法用ですか。这句不问方法，所以不用どうやって。对熟人可以只说どう。",
                    "force": {"日本": "にほん"},
                    "example": ("日本の生活はどうですか。", "在日本的生活怎么样？"),
                    "plain": ("日本の生活はどう？", "在日本的生活怎么样？"),
                },
                {
                    "id": "phrase-how-method",
                    "word": "どうやって",
                    "kana": "どうやって",
                    "gloss": "怎么（方法）",
                    "posLabel": "问方法",
                    "note": "问方法。礼貌问句用行きますか。原形是行く。状态和看法用どう。",
                    "example": ("駅までどうやって行きますか。", "到车站怎么去？"),
                    "plain": ("駅までどうやって行く？", "到车站怎么去？"),
                },
            ],
        },
        {
            "id": "side-place",
            "title": "前后上下左右：东西在哪",
            "note": "这里是位置，说东西在参照物的哪一边：まえ、うしろ、うえ、した、ひだり、みぎ。东西用あります，人用います。原形是ある、いる。这不是让人移动。まえ是在前面，不是向前走。",
            "wordIds": ["j1392580", "j1269410", "j1352130", "j1184140", "j1290800", "j1171010"],
            "phrases": [
                {
                    "id": "phrase-front",
                    "word": "前",
                    "kana": "まえ",
                    "gloss": "前面",
                    "posLabel": "位置",
                    "note": "在前面。东西用あります。原形是ある。",
                    "example": ("駅は学校の前にあります。", "车站在学校前面。"),
                    "plain": ("駅は学校の前にある。", "车站在学校前面。"),
                },
                {
                    "id": "phrase-back",
                    "word": "後ろ",
                    "kana": "うしろ",
                    "gloss": "后面",
                    "posLabel": "位置",
                    "note": "在后面。东西用あります。原形是ある。",
                    "example": ("駐車場はビルの後ろにあります。", "停车场在楼后面。"),
                    "plain": ("駐車場はビルの後ろにある。", "停车场在楼后面。"),
                },
                {
                    "id": "phrase-above",
                    "word": "上",
                    "kana": "うえ",
                    "gloss": "上面",
                    "posLabel": "位置",
                    "note": "在上面。东西用あります。原形是ある。",
                    "example": ("本は棚の上にあります。", "书在架子上面。"),
                    "plain": ("本は棚の上にある。", "书在架子上面。"),
                },
                {
                    "id": "phrase-below",
                    "word": "下",
                    "kana": "した",
                    "gloss": "下面",
                    "posLabel": "位置",
                    "note": "在下面。猫是动物，用います。原形是いる。",
                    "example": ("猫は机の下にいます。", "猫在桌子下面。"),
                    "plain": ("猫は机の下にいる。", "猫在桌子下面。"),
                },
                {
                    "id": "phrase-left",
                    "word": "左",
                    "kana": "ひだり",
                    "gloss": "左边",
                    "posLabel": "位置",
                    "note": "在左边。东西用あります。原形是ある。",
                    "example": ("銀行は駅の左にあります。", "银行在车站左边。"),
                    "plain": ("銀行は駅の左にある。", "银行在车站左边。"),
                },
                {
                    "id": "phrase-right",
                    "word": "右",
                    "kana": "みぎ",
                    "gloss": "右边",
                    "posLabel": "位置",
                    "note": "在右边。这是位置，不是向右拐。东西用あります。原形是ある。",
                    "example": ("郵便局は駅の右にあります。", "邮局在车站右边。"),
                    "plain": ("郵便局は駅の右にある。", "邮局在车站右边。"),
                },
            ],
        },
        {
            "id": "move-dir",
            "title": "向前、向后、向上、向下、向左、向右",
            "note": "这里是移动，不是位置。みぎにあります是东西在右边。みぎにまがってください是请对方往右拐。六句都是礼貌请求，句尾是ください。词头是原形。对熟人可以去掉ください，仍不是口令。まえむき是朝向或态度，这里不教成口令。",
            "wordIds": ["j1365980", "j1184160", "j1352290", "j1589500", "j1239730"],
            "phrases": [
                {
                    "id": "phrase-go-forward",
                    "word": "前に進む",
                    "kana": "まえにすすむ",
                    "gloss": "向前走",
                    "posLabel": "礼貌请求",
                    "note": "往前走。礼貌请求用ください。原形是前に進む。",
                    "example": ("そのまま前に進んでください。", "请照这样向前走。"),
                    "plain": ("そのまま前に進んで。", "就这样向前走。"),
                },
                {
                    "id": "phrase-step-back",
                    "word": "後ろに下がる",
                    "kana": "うしろにさがる",
                    "gloss": "向后退",
                    "posLabel": "礼貌请求",
                    "note": "往后退。うしろ是在后面，往后退说うしろにさがる。礼貌请求用ください。",
                    "example": ("少し後ろに下がってください。", "请稍微向后退。"),
                    "plain": ("少し後ろに下がって。", "稍微向后退。"),
                },
                {
                    "id": "phrase-go-up",
                    "word": "上に上がる",
                    "kana": "うえにあがる",
                    "gloss": "向上走",
                    "posLabel": "礼貌请求",
                    "note": "往上走。うえにあります是在上面。礼貌请求用ください。原形是上に上がる。",
                    "example": ("階段を上に上がってください。", "请沿着楼梯向上走。"),
                    "plain": ("階段を上に上がって。", "沿着楼梯向上走。"),
                },
                {
                    "id": "phrase-go-down",
                    "word": "下に降りる",
                    "kana": "したにおりる",
                    "gloss": "向下走",
                    "posLabel": "礼貌请求",
                    "note": "往下走。したにあります是在下面。礼貌请求用ください。原形是下に降りる。",
                    "example": ("階段を下に降りてください。", "请沿着楼梯向下走。"),
                    "plain": ("階段を下に降りて。", "沿着楼梯向下走。"),
                },
                {
                    "id": "phrase-turn-left",
                    "word": "左に曲がる",
                    "kana": "ひだりにまがる",
                    "gloss": "向左拐",
                    "posLabel": "礼貌请求",
                    "note": "向左拐。角这里读かど，是拐角。礼貌请求用ください。原形是左に曲がる。",
                    "force": {"角": "かど"},
                    "example": ("次の角を左に曲がってください。", "请在下一个拐角向左拐。"),
                    "plain": ("次の角を左に曲がって。", "在下一个拐角向左拐。"),
                },
                {
                    "id": "phrase-turn-right",
                    "word": "右に曲がる",
                    "kana": "みぎにまがる",
                    "gloss": "向右拐",
                    "posLabel": "礼貌请求",
                    "note": "向右拐。角这里读かど。みぎにあります是位置，这句才是请对方往右拐。礼貌请求用ください。",
                    "force": {"角": "かど"},
                    "example": ("次の角を右に曲がってください。", "请在下一个拐角向右拐。"),
                    "plain": ("次の角を右に曲がって。", "在下一个拐角向右拐。"),
                },
            ],
        },
    ]


def _lexicon(words: list[dict]) -> dict[str, str]:
    readings = {}
    blocked = set()

    def add(surface: str, kana: str) -> None:
        if not surface or surface in blocked or not kana:
            return
        hira = kata_to_hira(kana)
        if surface in readings and readings[surface] != hira:
            blocked.add(surface)
            readings.pop(surface, None)
            return
        readings[surface] = hira

    for word in words:
        add(word.get("word") or "", word.get("kana") or "")
        for alt in word.get("kanjiAlt") or []:
            add(alt, word.get("kana") or "")
    return readings


def _speak(segments: list[dict]) -> str:
    parts = []
    for segment in segments:
        if segment.get("r"):
            parts.append(segment["r"])
        else:
            parts.append(kata_to_hira(segment.get("t") or ""))
    return "".join(parts)


def _force(segments: list[dict], overrides: dict[str, str] | None) -> list[dict]:
    """MeCab and the lexicon miss a few everyday readings: 角 is かど, 日本 is にほん."""
    if not overrides:
        return segments
    for segment in segments:
        reading = overrides.get(segment.get("t") or "")
        if not reading:
            continue
        segment["r"] = reading
        spoken = romaji(reading)
        if spoken:
            segment["roma"] = spoken
    return segments


def _pack(ja: str, zh: str, readings: dict[str, str], overrides: dict[str, str] | None = None) -> tuple[dict, list[str]]:
    segments, roma, gaps = annotate_japanese(ja, readings)
    segments = _force(segments, overrides)
    roma = _segment_romaji(segments) or roma
    problems = list(gaps)
    if "".join(segment.get("t") or "" for segment in segments) != ja:
        problems.append("surface")
    bare = [segment["t"] for segment in segments if KANJI.search(segment.get("t") or "") and not segment.get("r")]
    problems.extend(f"bare:{item}" for item in bare)
    speak = _speak(segments)
    if KANJI.search(speak):
        problems.append("speak-kanji")
    return {"ja": ja, "zh": zh, "ruby": segments, "romaji": roma, "speak": speak}, problems


def _refresh_note(text: str, lexicon: set[str], readings: dict[str, str]) -> tuple[list, str, list[str]]:
    segments, roma, gaps = annotate_mixed(text or "", lexicon, readings)
    problems = list(gaps)
    if "".join(segment.get("t") or "" for segment in segments) != (text or ""):
        problems.append("surface")
    return segments, roma, problems


def _head(surface: str, reading: str, readings: dict[str, str]) -> tuple[list, str]:
    hira = kata_to_hira(reading)
    if KANJI.search(surface) or "に" in surface:
        segments, roma, gaps = annotate_japanese(surface, readings)
        if gaps or "".join(segment.get("t") or "" for segment in segments) != surface:
            segments = [{"t": surface, "r": hira, "roma": romaji(hira)}]
            roma = romaji(hira)
        elif not roma:
            roma = romaji(hira)
        return segments, roma
    return annotate_surface(surface, hira), romaji(hira) or ""


def _phrase_group(spec: dict, lexicon: set[str], readings: dict[str, str]) -> tuple[dict, list[str]]:
    problems = []
    title_ruby, title_roma, title_gaps = _refresh_note(spec["title"], lexicon, readings)
    note_ruby, note_roma, note_gaps = _refresh_note(spec["note"], lexicon, readings)
    problems.extend(f"{spec['id']}:title:{item}" for item in title_gaps)
    problems.extend(f"{spec['id']}:note:{item}" for item in note_gaps)
    phrases = []
    for item in spec["phrases"]:
        ruby, head_roma = _head(item["word"], item["kana"], readings)
        example, example_gaps = _pack(*item["example"], readings, item.get("force"))
        plain, plain_gaps = _pack(*item["plain"], readings, item.get("force"))
        note_ruby_item, note_roma_item, note_gaps_item = _refresh_note(item["note"], lexicon, readings)
        problems.extend(f"{item['id']}:{gap}" for gap in example_gaps + plain_gaps + note_gaps_item)
        phrases.append({
            "id": item["id"],
            "phrase": True,
            "word": item["word"],
            "kana": item["kana"],
            "speak": item["kana"],
            "romaji": romaji(item["kana"]) or head_roma,
            "ruby": ruby,
            "gloss": item["gloss"],
            "posLabel": item["posLabel"],
            "note": item["note"],
            "noteRuby": note_ruby_item,
            "noteRomaji": note_roma_item,
            "example": example,
            "plain": plain,
        })
    return {
        "id": spec["id"],
        "title": spec["title"],
        "note": spec["note"],
        "curated": True,
        "wordIds": list(spec["wordIds"]),
        "phrases": phrases,
        "titleRuby": title_ruby,
        "titleRomaji": title_roma,
        "noteRuby": note_ruby,
        "noteRomaji": note_roma,
    }, problems


LOCAL_CARDS = (
    {
        "group": "temp",
        "after": "j1586420",
        "id": "phrase-atatakai",
        "word": "暖かい",
        "kana": "あたたかい",
        "gloss": "暖和（空气、季节）",
        "posLabel": "い形容词",
        "note": "说空气、房间、季节暖和，用暖かい。汤、饭和心情用温かい，读音一样，汉字不同。礼貌形是暖かいです。原形不加です。",
        "example": ("今日は暖かいです。", "今天很暖和。"),
        "plain": ("今日は暖かい。", "今天很暖和。"),
    },
    {
        "group": "hayai",
        "after": "j1404975",
        "id": "phrase-hayai",
        "word": "速い",
        "kana": "はやい",
        "gloss": "快（速度）",
        "posLabel": "い形容词",
        "note": "说车、说话、走路的速度，用速い。时间早、来得及用早い，读音一样，汉字不同。礼貌形是速いです。原形不加です。",
        "example": ("この電車は速いです。", "这趟电车很快。"),
        "plain": ("この電車は速い。", "这趟电车很快。"),
    },
)


def _local_card(spec: dict, lexicon: set[str], readings: dict[str, str]) -> tuple[dict, list[str]]:
    """A contrast member that is not one of the 8000 headwords and has no rank."""
    problems = []
    ruby, head_roma = _head(spec["word"], spec["kana"], readings)
    example, example_gaps = _pack(*spec["example"], readings)
    plain, plain_gaps = _pack(*spec["plain"], readings)
    note_ruby, note_roma, note_gaps = _refresh_note(spec["note"], lexicon, readings)
    problems.extend(f"{spec['id']}:{gap}" for gap in example_gaps + plain_gaps + note_gaps)
    return {
        "id": spec["id"],
        "phrase": True,
        "after": spec["after"],
        "word": spec["word"],
        "kana": spec["kana"],
        "speak": spec["kana"],
        "romaji": romaji(spec["kana"]) or head_roma,
        "ruby": ruby,
        "gloss": spec["gloss"],
        "posLabel": spec["posLabel"],
        "note": spec["note"],
        "noteRuby": note_ruby,
        "noteRomaji": note_roma,
        "example": example,
        "plain": plain,
    }, problems


def _dedupe(ids: list[str]) -> list[str]:
    seen = set()
    ordered = []
    for item in ids:
        if item in seen:
            continue
        seen.add(item)
        ordered.append(item)
    return ordered


def _move_member(by_id: dict, group: dict, old: str, new: str) -> None:
    if old not in group["wordIds"] or new not in by_id:
        return
    group["wordIds"] = _dedupe([new if item == old else item for item in group["wordIds"]])
    gid = group["id"]
    siblings = [item for item in group["wordIds"] if item != new]
    old_word = by_id.get(old)
    new_word = by_id[new]
    if old_word is not None:
        old_word["groups"] = [item for item in old_word.get("groups") or [] if item != gid]
        old_word["related"] = [item for item in old_word.get("related") or [] if item not in siblings]
    groups = new_word.setdefault("groups", [])
    if gid not in groups:
        groups.append(gid)
    related = [item for item in new_word.get("related") or [] if item != old]
    for sibling in siblings:
        if sibling not in related:
            related.append(sibling)
        other = by_id.get(sibling)
        if other is None:
            continue
        other["related"] = [item for item in other.get("related") or [] if item != old]
        if new not in other["related"]:
            other["related"].append(new)
    new_word["related"] = related


def _link(by_id: dict, gid: str, ids: list[str]) -> None:
    for item in ids:
        word = by_id.get(item)
        if word is None:
            continue
        groups = word.setdefault("groups", [])
        if gid not in groups:
            groups.append(gid)


def apply_group_lessons(groups: list[dict], words: list[dict]) -> tuple[list[dict], list[str]]:
    """Return groups with phrase cards and finished antonym lessons.

    When ``words`` already carry ``groups`` links, those links are updated.
    A fresh build can pass rows that do not have the link yet; the builder
    fills it from ``wordIds`` afterwards.
    """
    readings = _lexicon(words)
    lexicon = set(readings)
    by_id = {word["id"]: word for word in words if word.get("id")}
    linked = bool(words) and "groups" in words[0]
    problems = []

    by_group = {group["id"]: group for group in groups}
    for gid, mapping in MEMBER_FIXES.items():
        group = by_group.get(gid)
        if group is None:
            continue
        for old, new in mapping.items():
            if linked:
                _move_member(by_id, group, old, new)
            elif old in group["wordIds"] and new in by_id:
                group["wordIds"] = _dedupe([new if item == old else item for item in group["wordIds"]])

    temp = by_group.get("temp")
    if temp is not None:
        extras = [item for item in temp["wordIds"] if item not in TEMP_IDS]
        temp["wordIds"] = [item for item in TEMP_IDS if item in by_id or item in temp["wordIds"]] + extras
        if linked and "j1467720" in by_id:
            hot = by_id["j1467720"]
            groups_of = hot.setdefault("groups", [])
            if "temp" not in groups_of:
                groups_of.append("temp")
            siblings = [item for item in temp["wordIds"] if item != "j1467720"]
            related = list(hot.get("related") or [])
            for sibling in siblings:
                if sibling not in related:
                    related.append(sibling)
                other = by_id.get(sibling)
                if other is not None and "j1467720" not in (other.get("related") or []):
                    other.setdefault("related", []).append("j1467720")
            hot["related"] = related

    for group in groups:
        if group.get("curated"):
            continue
        lesson = LESSONS.get(group["id"])
        if lesson is None:
            problems.append(f"missing-lesson:{group['id']}")
            continue
        if lesson.get("title"):
            group["title"] = lesson["title"]
        group["note"] = lesson["note"]
        lines = []
        for ja, zh in lesson["lines"]:
            packed, gaps = _pack(ja, zh, readings)
            lines.append(packed)
            problems.extend(f"{group['id']}:{gap}" for gap in gaps)
        group["lines"] = lines
        title_ruby, title_roma, title_gaps = _refresh_note(group.get("title") or "", lexicon, readings)
        note_ruby, note_roma, note_gaps = _refresh_note(group.get("note") or "", lexicon, readings)
        group["titleRuby"] = title_ruby
        group["titleRomaji"] = title_roma
        group["noteRuby"] = note_ruby
        group["noteRomaji"] = note_roma
        problems.extend(f"{group['id']}:title:{item}" for item in title_gaps)
        problems.extend(f"{group['id']}:note:{item}" for item in note_gaps)

    phrase_groups = []
    for spec in _phrases():
        built, gaps = _phrase_group(spec, lexicon, readings)
        phrase_groups.append(built)
        problems.extend(gaps)
        if linked:
            _link(by_id, built["id"], built["wordIds"])

    kept = [group for group in groups if group["id"] not in {item["id"] for item in phrase_groups}]
    result = phrase_groups + kept
    by_result = {group["id"]: group for group in result}
    for group in result:
        title_ruby, title_roma, title_gaps = _refresh_note(group.get("title") or "", lexicon, readings)
        note_ruby, note_roma, note_gaps = _refresh_note(group.get("note") or "", lexicon, readings)
        group["titleRuby"] = title_ruby
        group["titleRomaji"] = title_roma
        group["noteRuby"] = note_ruby
        group["noteRomaji"] = note_roma
        problems.extend(f"{group['id']}:title:{item}" for item in title_gaps)
        problems.extend(f"{group['id']}:note:{item}" for item in note_gaps)
    cards_by_group = {}
    for spec in LOCAL_CARDS:
        card, gaps = _local_card(spec, lexicon, readings)
        cards_by_group.setdefault(spec["group"], []).append(card)
        problems.extend(gaps)
    for gid, cards in cards_by_group.items():
        group = by_result.get(gid)
        if group is None:
            problems.append(f"missing-local-group:{gid}")
            continue
        group["supplements"] = cards
    return result, problems
