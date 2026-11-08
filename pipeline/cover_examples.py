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
from scene_negation import SCENE_NEG
from situation_frames import adjective_tail, framed_clause, full_te, verb_tail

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
SOFT_REST = {"", "ね", "よ", "か", "かな", "よな", "だ"}
SHORT_DANGER = {"ない", "て", "た", "だ", "な", "る", "い"}
BANNED_ZH = (
    "明天这么说", "不太这样", "已经这样了", "这样之后", "这样，然后",
    "修饰后面的人", "每天这么做", "昨天是这样",
)
# Negations that are not Chinese: 不 pasted onto a gloss the sentence does not use that way.
BAD_ZH = (
    "很很", "不非常", "不难以", "难以了", "可是电", "和突然", "不到底", "要不变",
    "不找到", "电不", "好很", "不做不到", "不很多", "不很棒", "不点亮", "不消失",
    "不冲掉", "不照亮", "不承蒙", "不拿得动", "不来去", "不熟练处理", "不是无聊",
)
UNPLEASANT = ("冷", "热", "痛", "吵", "脏", "难", "累", "忙", "贵", "危险", "远", "慢", "苦", "臭", "暗", "窄", "重", "硬", "咸", "辣", "酸", "饿", "烦", "怕", "差", "坏", "严", "无聊", "违法", "讨厌", "可疑", "难看", "难受", "难过", "困难", "麻烦", "糟糕", "可怕", "奇怪", "严格", "突然", "猛烈", "无能", "奇异", "恶劣", "凶恶", "可怜", "自暴自弃", "下流", "愚蠢")
PLEASANT = ("好", "安静", "方便", "开心", "漂亮", "干净", "近", "快", "亮", "甜", "暖和", "凉快", "简单", "安全", "舒服", "美", "香", "软", "轻", "新", "强")
STATIVE = ("有", "在", "需要", "知道", "懂", "会", "能", "像", "好像", "似乎", "是", "存在", "要", "属于", "符合", "合适", "值")
CHANGE = ("变成", "变", "成为", "成", "开始", "结束", "消失")
MOVE = ("去", "来", "回", "到", "返回", "出发")
GIVE = ("给", "送", "教", "传")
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
    # たい is an ending, shown on a real verb. It is not a sentence by itself.
    ("j2017560", "dict"): ("水が飲みたい。", "想喝水。"),
    ("j2017560", "nai"): ("水が飲みたくない。", "不想喝水。"),
    ("j2017560", "past"): ("昨日は水が飲みたかった。", "昨天想喝水。"),
    ("j2017560", "te"): ("水が飲みたくて、買いました。", "想喝水，所以买了。"),
    ("j2016410", "polite"): ("夢みたいです。", "像做梦一样。"),
    ("j2016410", "dict"): ("夢みたい。", "像做梦一样。"),
    ("j2016410", "ren"): ("夢みたいな話です。", "像做梦一样的事。"),
    ("j2016410", "nai"): ("夢みたいじゃない。", "并不像做梦。"),
    ("j2016410", "past"): ("昨日は夢みたいだった。", "昨天像做梦一样。"),
    ("j2016410", "te"): ("夢みたいで、信じられません。", "像做梦一样，不敢相信。"),
    ("j1009470", "read"): ("雨ならば、中止です。", "要是下雨，就取消。"),
    # 不正なアクセス was being read with the wrong gloss of アクセス.
    ("j1493370", "polite"): ("そのやり方は不正です。", "那种做法不正当。"),
    ("j1493370", "nai"): ("そのやり方は不正じゃない。", "那种做法并非不正当。"),
    ("j1493370", "past"): ("そのやり方は不正だった。", "当时那种做法不正当。"),
    ("j1493370", "te"): ("そのやり方は不正で、認められません。", "那种做法不正当，所以不被认可。"),
    # The gloss already says 旷课, so the sentence must not add 课 again.
    ("j1414150", "dict"): ("大丈夫。", "没关系。"),
    ("j1224880", "dict"): ("この席で宜しい。", "坐这个位子可以。"),
    ("j1057580", "masu"): ("授業をさぼります。", "旷课。"),
    ("j1057580", "nai"): ("授業をさぼらない。", "不旷课。"),
    ("j1057580", "ta"): ("授業をさぼった。", "旷了课。"),
    ("j2013800", "read"): ("全部飲んじゃう。", "全部喝掉。"),
    # 兼ねない is the set pattern "might", not the negation of "hard to".
    ("j1256520", "nai"): ("このままだと、事故になり兼ねない。", "这样下去，可能会出事。"),
    ("j1256520", "ta"): ("本当のことは言い兼ねた。", "真话没好意思说。"),
    ("j2772730", "nai"): ("この字は読みにくくない。", "这个字并不难读。"),
    ("j1259950", "nai"): ("鍵が見当たらない。", "找不到钥匙。"),
    ("j1552390", "nai"): ("この映画は流石じゃない。", "这部电影也不怎么样。"),
    ("j1538560", "past"): ("昨日の旅は本当に愉快だった。", "昨天的旅行当时很愉快。"),
    ("j1606620", "write", "我が"): ("我が家は駅に近い。", "我家离车站近。"),
    ("j2839962", "write", "〇"): ("点数は〇です。", "分数是零。"),
    ("j1342550", "write", "始めて"): ("始めてここに来ました。", "第一次来这里。"),
    ("j1606800", "write", "割り"): ("成功率は五割りです。", "成功率有五成。"),
    ("j1397450", "write", "組み"): ("この組みは五人です。", "这个班有五个人。"),
    ("j1579260", "read", "さくじつ"): ("さくじつは雨でした。", "昨天是雨天。"),
    ("j1488000", "write", "１００"): ("１００人が来ました。", "来了一百个人。"),
    ("j1297250", "write", "造り"): ("この料理の造りは簡単です。", "这道菜的做法很简单。"),
    ("j1270670", "write", "ご免"): ("遅れてご免ください。", "来晚了，对不起。"),
    ("j2853889", "read", "けれども"): ("行きたいけれども、時間がない。", "想去，但是没有时间。"),
    ("j1338400", "write", "出合い"): ("偶然の出合いでした。", "是一次偶然的相遇。"),
    ("j1604130", "write", "祭"): ("夏の祭に行きます。", "去参加夏天的祭典。"),
    ("j1294940", "write", "歳"): ("妹は八歳です。", "妹妹八岁。"),
    ("j1007060", "write", "其れ程"): ("其れ程、遠くないです。", "没那么远。"),
    ("j1598990", "write", "取り扱い"): ("荷物の取り扱いに注意します。", "搬运时小心对待。"),
    ("j1598990", "write", "取扱い"): ("荷物の取扱いに注意します。", "搬运时小心对待。"),
    ("j1215290", "write", "間も無く"): ("間も無く始まります。", "马上就要开始。"),
    ("j1601690", "write", "引続き"): ("引続きお願いします。", "请继续。"),
    ("j1188850", "write", "何時の間にか"): ("何時の間にか夜になりました。", "不知不觉就到晚上了。"),
    ("j1011770", "write", "呆け"): ("ただの呆けです。", "只是犯傻。"),
    ("j1531030", "write", "無理矢理"): ("無理矢理に食べました。", "硬是吃下去了。"),
    ("j1557630", "write", "０"): ("答えは０です。", "答案是零。"),
    ("j1557630", "write", "〇"): ("室温は〇度です。", "室温是零度。"),
    ("j2430790", "read", "でい"): ("今日は記念のでいです。", "今天是纪念日。"),
    ("j1545120", "write", "幼なじみ"): ("彼は幼なじみです。", "他是青梅竹马。"),
    ("j1589590", "write", "終わり"): ("今日は仕事の終わりです。", "今天工作结束了。"),
    ("j1004570", "write", "悉く"): ("計画は悉く失敗しました。", "计划全部失败了。"),
    ("j1583000", "read", "はく"): ("文学のはくの話を聞きました。", "听了文学博士的讲座。"),
    ("j1259220", "write", "見せ掛け"): ("見せ掛けの笑顔です。", "是表面上的笑。"),
    ("j1597190", "write", "溜め息"): ("大きい溜め息をつきました。", "叹了一大口气。"),
    ("j1611310", "write", "日替り"): ("今日の定食は日替りです。", "今天的套餐每天更换。"),
    ("j1598970", "write", "捕われる"): ("噂に捕われる。", "被谣言束缚。"),
    ("j1600460", "write", "乗換"): ("次の駅で乗換です。", "在下一站换乘。"),
    ("j1600460", "write", "乗換え"): ("次の駅で乗換えです。", "在下一站换乘。"),
    ("j1589730", "write", "買物"): ("今日は買物に行きます。", "今天去买东西。"),
    ("j1592990", "write", "交替"): ("夜勤を交替します。", "轮换夜班。"),
    ("j1524540", "read", "うもれる"): ("古い家が雪にうもれる。", "老房子被雪埋住。"),
    ("j1612620", "read", "あちらこちら"): ("あちらこちらを歩きました。", "走了好多地方。"),
    ("j1612620", "read", "あっちこっち"): ("あっちこっちを歩きました。", "走了好多地方。"),
    ("j1612620", "suru"): ("休日はあちこちする。", "休息日到处走走。"),
    ("j1579980", "read", "ちょうふく"): ("同じデータがちょうふくしています。", "同样的数据重复了。"),
    ("j1560870", "read", "ろうえい"): ("内部の情報がろうえいしました。", "内部信息泄露了。"),
    ("j1448800", "nai"): ("遅刻しても当たり前じゃない。", "迟到也不是理所当然的。"),
    ("j1010530", "nai"): ("毎日ひたすらじゃない。", "并不是每天一个劲地做。"),
    ("j1105000", "nai"): ("中身よりビジュアルじゃない。", "并不只是看外观。"),
    ("j1425050", "nai"): ("この説明は中途半端じゃない。", "这个说明并不含糊。"),
    ("j1317520", "nai"): ("彼は焼けじゃない。", "他并不是自暴自弃。"),
    ("j1230040", "ren"): ("究極の選択を迫られました。", "被迫做了终极选择。"),
    ("j1220450", "ren"): ("既存のルールをまず確認しよう。", "先确认一下现有的规则吧。"),
    ("j1187740", "ren"): ("画面の中は仮想の町です。", "画面里是一座虚拟的城镇。"),
    ("j1262950", "ren"): ("その絵は幻想の世界を描いています。", "那幅画画的是幻想世界。"),
    ("j1296560", "ren"): ("在日の友人と食事します。", "和住在日本的朋友一起吃饭。"),
    ("j1410610", "ren"): ("待遇のいい職場を探しています。", "在找待遇好的工作。"),
    ("j1361820", "ren"): ("新婚の二人は今、旅行中です。", "新婚的两个人正在旅行。"),
    ("j1435020", "polite"): ("夜中に一時間ほど停電します。", "半夜会停大约一个小时的电。"),
    ("j1435020", "suru"): ("夜中に一時間ほど停電する。", "半夜会停大约一个小时的电。"),
    ("j1349480", "polite"): ("その件は承知します。", "那件事我知道。"),
    ("j1349480", "suru"): ("その件は承知する。", "那件事我知道。"),
    ("j1319630", "polite"): ("裁判所が判決を執行します。", "法院会执行判决。"),
    ("j1319630", "suru"): ("裁判所が判決を執行する。", "法院会执行判决。"),
    ("j1339010", "polite"): ("妹が無事に出産します。", "妹妹会平安分娩。"),
    ("j1339010", "suru"): ("妹が無事に出産する。", "妹妹会平安分娩。"),
    ("j1083630", "polite"): ("その歌手は来年デビューします。", "那位歌手明年会出道。"),
    ("j1083630", "suru"): ("その歌手は来年デビューする。", "那位歌手明年会出道。"),
    ("j1637820", "polite"): ("あのカフェは来月リニューアルします。", "那家咖啡馆下个月会重新装修。"),
    ("j1637820", "suru"): ("あのカフェは来月リニューアルする。", "那家咖啡馆下个月会重新装修。"),
    ("j1485560", "polite"): ("売上が来年から飛躍します。", "销售额从明年起会大幅跃升。"),
    ("j1485560", "suru"): ("売上が来年から飛躍する。", "销售额从明年起会大幅跃升。"),
    ("j1588140", "polite"): ("三時から先方と打ち合わせします。", "三点起会和对方碰头商量。"),
    ("j1588140", "suru"): ("三時から先方と打ち合わせする。", "三点起会和对方碰头商量。"),
    ("j1593680", "polite"): ("その会社はこの分野の先駆けです。", "那家公司是这个领域的先驱。"),
    ("j1605840", "polite"): ("彼は来ないようです。", "他好像不来了。"),
    ("j1605840", "dict"): ("彼は来ないようだ。", "他好像不来了。"),
    ("j1372650", "ta"): ("お酒を飲んで酔った。", "喝了酒就醉了。"),
    ("j1372650", "te"): ("お酒を飲んで酔って、タクシーで帰りました。", "喝了酒醉了，坐出租车回去了。"),
    ("j1588790", "polite"): ("試合で友達が彼を援護します。", "朋友会在比赛里支援他。"),
    ("j1588790", "suru"): ("試合で友達が彼を援護する。", "朋友会在比赛里支援他。"),
    ("j1007720", "suru"): ("部屋をちゃんとする。", "把房间收拾好。"),
    ("j1594400", "suru"): ("ねじをしっかりする。", "把螺丝拧紧。"),
    ("j1013050", "suru"): ("温泉でゆっくりする。", "在温泉慢慢放松。"),
    ("j1226360", "suru"): ("大きい音にびっくりする。", "被很大的声音吓一跳。"),
    ("j1304420", "suru"): ("ここで暫くする。", "在这里待一会儿。"),
    ("j1002910", "suru"): ("失礼な言葉にかっとする。", "听到无礼的话一下子火了。"),
    ("j1091130", "suru"): ("赤ちゃんがにこにこする。", "婴儿笑眯眯的。"),
    ("j1003400", "suru"): ("部屋をきちんとする。", "把房间收拾整齐。"),
    ("j1006120", "suru"): ("掃除をすると頭がすっきりする。", "打扫完，脑子就清爽了。"),
    ("j1008990", "suru"): ("この問題をどうにかする。", "总得把这个问题解决掉。"),
    ("j1003500", "suru"): ("星がきらきらする。", "星星闪闪发光。"),
    ("j1001010", "suru"): ("約束をうっかりする。", "一不留神把约定忘了。"),
    ("j1011660", "suru"): ("合格してほっとする。", "考上了，松了口气。"),
    ("j1000360", "suru"): ("このスープはあっさりする。", "这汤味道清淡。"),
    ("j1003420", "suru"): ("時間をきっちりする。", "把时间卡准。"),
    ("j1005020", "suru"): ("お腹がごろごろする。", "肚子咕噜响。"),
    ("j1005870", "suru"): ("動かずにじっとする。", "一动不动地待着。"),
    ("j2010000", "suru"): ("休日は家でゆったりする。", "休息日在家放松。"),
    ("j2038220", "suru"): ("午後は家でまったりする。", "下午在家悠闲地待着。"),
    ("j1009620", "suru"): ("何か思い出してにやにやする。", "想起什么就嘿嘿地笑。"),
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
    # Bookish or transitive する nouns. Each sentence names the real object.
    ("j1254690", "polite"): ("無理をすると、けがに結果します。", "硬撑下去，结果会受伤。"),
    ("j1254690", "suru"): ("無理をすると、けがに結果する。", "硬撑下去，结果会受伤。"),
    ("j1390360", "polite"): ("隣の国と戦争します。", "和邻国开战。"),
    ("j1390360", "suru"): ("隣の国と戦争する。", "和邻国开战。"),
    ("j1543240", "polite"): ("来月、旅行を予定します。", "计划下个月去旅行。"),
    ("j1543240", "suru"): ("来月、旅行を予定する。", "计划下个月去旅行。"),
    ("j1221130", "polite"): ("このボタンは、まだ機能します。", "这个按钮还能用。"),
    ("j1221130", "suru"): ("このボタンは、まだ機能する。", "这个按钮还能用。"),
    ("j1252090", "polite"): ("新しい店を計画します。", "计划开一家新店。"),
    ("j1252090", "suru"): ("新しい店を計画する。", "计划开一家新店。"),
    ("j1264670", "polite"): ("参加人数を限定します。", "限定参加人数。"),
    ("j1264670", "suru"): ("参加人数を限定する。", "限定参加人数。"),
    ("j1223340", "polite"): ("卒業を記念します。", "纪念毕业。"),
    ("j1223340", "suru"): ("卒業を記念する。", "纪念毕业。"),
    ("j1216060", "polite"): ("この話は事件と関連します。", "这件事和那个事件有关。"),
    ("j1216060", "suru"): ("この話は事件と関連する。", "这件事和那个事件有关。"),
    ("j1021750", "polite"): ("将来の仕事をイメージします。", "想象将来的工作。"),
    ("j1021750", "suru"): ("将来の仕事をイメージする。", "想象将来的工作。"),
    ("j1219910", "polite"): ("合格を希望します。", "希望能考上。"),
    ("j1219910", "suru"): ("合格を希望する。", "希望能考上。"),
    ("j1236950", "polite"): ("親が子どもを教育します。", "父母教育孩子。"),
    ("j1236950", "suru"): ("親が子どもを教育する。", "父母教育孩子。"),
    ("j1055000", "polite"): ("お店が客にサービスします。", "店家为客人提供服务。"),
    ("j1055000", "suru"): ("お店が客にサービスする。", "店家为客人提供服务。"),
    ("j1082900", "polite"): ("ポスターをデザインします。", "设计海报。"),
    ("j1082900", "suru"): ("ポスターをデザインする。", "设计海报。"),
    ("j1251270", "polite"): ("海外生活を経験します。", "体验海外生活。"),
    ("j1251270", "suru"): ("海外生活を経験する。", "体验海外生活。"),
    ("j1250190", "polite"): ("会社と契約します。", "和公司签合同。"),
    ("j1250190", "suru"): ("会社と契約する。", "和公司签合同。"),
    ("j1412170", "polite"): ("クラスを代表します。", "代表班级。"),
    ("j1412170", "suru"): ("クラスを代表する。", "代表班级。"),
    ("j1392190", "polite"): ("来月、市長を選挙します。", "下个月选举市长。"),
    ("j1392190", "suru"): ("来月、市長を選挙する。", "下个月选举市长。"),
    ("j1310410", "polite"): ("海岸に休憩所を施設します。", "在海边设立休息处。"),
    ("j1310410", "suru"): ("海岸に休憩所を施設する。", "在海边设立休息处。"),
    ("j1156640", "polite"): ("危険を意識します。", "意识到危险。"),
    ("j1156640", "suru"): ("危険を意識する。", "意识到危险。"),
    ("j1261190", "polite"): ("事故は速度の出し過ぎに原因します。", "事故是因为开得太快。"),
    ("j1261190", "suru"): ("事故は速度の出し過ぎに原因する。", "事故是因为开得太快。"),
    ("j1212330", "polite"): ("足の痛みを感覚します。", "感觉到脚痛。"),
    ("j1212330", "suru"): ("足の痛みを感覚する。", "感觉到脚痛。"),
    ("j1386020", "polite"): ("橋を設計します。", "设计桥梁。"),
    ("j1386020", "suru"): ("橋を設計する。", "设计桥梁。"),
    ("j1386070", "polite"): ("部屋にエアコンを設備します。", "给房间装上空调。"),
    ("j1386070", "suru"): ("部屋にエアコンを設備する。", "给房间装上空调。"),
    ("j1379310", "polite"): ("この病院で多くの赤ちゃんが生誕します。", "许多婴儿在这家医院出生。"),
    ("j1379310", "suru"): ("この病院で多くの赤ちゃんが生誕する。", "许多婴儿在这家医院出生。"),
    ("j1400860", "polite"): ("睡眠と成績は相関します。", "睡眠和成绩相关。"),
    ("j1400860", "suru"): ("睡眠と成績は相関する。", "睡眠和成绩相关。"),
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
    # 夢みたい / 子供たち: the form is kana and the host before it is a kanji word.
    if (
        prefix
        and surface
        and _is_kanji(prefix[-1])
        and not _is_kanji(surface[0])
        and surface not in SHORT_DANGER
        and len(surface) >= 2
    ):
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
            rest = body[index + len(shape):]
            final = rest in SOFT_REST or rest == "" or (rest.startswith(("ね", "よ", "か")) and len(rest) <= 2)
            # 水が飲みたいです: the form is the predicate even when the stem ends in kana.
            if not can_cut_scene(body[:index], shape):
                if not final or shape in SHORT_DANGER or len(shape) < 2:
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


def _copula_on_verb(word, matched):
    """ようだ / そうだ is the copula, not a verb ending to conjugate."""
    if (word.get("pos") or "") != "verb":
        return False
    rest = matched.get("rest") or ""
    shape = matched.get("shape") or ""
    heads = {word.get("word") or "", word.get("kana") or ""}
    heads.discard("")
    if shape not in heads:
        return False
    return rest.startswith(("だ", "です"))


def find_scene(word, pack, texts=None):
    shapes = _shapes(word, pack)
    texts = texts if texts is not None else _candidate_texts(word, pack)
    head = word.get("word") or ""
    for sentence, chinese in texts:
        matched = _match_shape(sentence, shapes)
        if not matched or _copula_on_verb(word, matched):
            continue
        matched["zh"] = chinese
        matched["sentence"] = sentence
        # つまらない／危ない end in ない, but that is the word, not a negated sentence.
        if word.get("pos") == "i-adj" and matched["shape"] in {head, word.get("kana") or ""}:
            matched["class"] = "aff"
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
            # 理由を明確です glues an object onto a copula. A な adjective
            # keeps を only in the original adverbial （明確にする）.
            if (word.get("pos") or "") == "na-adj":
                return None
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
    slots = {"obj": "", "target": "", "place": "", "subject": "", "means": ""}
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
            if noun.endswith("语"):
                slots["means"] = noun
            else:
                slots["place"] = noun
        elif particle in {"が", "は"}:
            slots["subject"] = noun
    return slots


def _core(sense, slots, polarity):
    if slots.get("means"):
        place = f"用{slots['means']}"
    else:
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


def _neg_phrase(sense):
    """Chinese for the negative of this gloss, without 不有 / 不很 / 不无."""
    if not sense:
        return "不是"
    if sense.startswith("很有"):
        return "没有" + sense[2:]
    if sense.startswith("很") and len(sense) > 1:
        return "不" + sense[1:]
    if sense.startswith(("有", "无", "毫", "未")):
        return "不是" + sense
    if sense.startswith(("不", "没")):
        return "并不是" + sense
    if sense.endswith("地") and len(sense) > 1:
        return "不是" + sense[:-1] + "的"
    return "不" + sense


def _degree(sense):
    if not sense or sense.startswith(("很", "太", "真", "不", "没", "非常", "比较", "有点", "挺")):
        return sense
    if sense.endswith(("的", "地")):
        return sense
    if sense.startswith(("最", "更", "比较", "相当", "非常", "挺", "十分")):
        return sense
    if any(token in sense for token in ("擅自", "乱七八糟", "自动", "色情", "法律")):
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
    """Move a future or present scene into the past instead of dropping it."""
    changed = False
    for src, dst in (
        ("明日", "昨日"),
        ("あした", "きのう"),
        ("あす", "きのう"),
        ("来月", "先月"),
        ("来年", "去年"),
        ("来週", "先週"),
        ("来周", "先週"),
        ("今日", "昨日"),
        ("きょう", "きのう"),
    ):
        if src in prefix:
            prefix = prefix.replace(src, dst)
            changed = True
    return prefix, changed


def _sense_is(sense, items):
    """Match a gloss to a short list without treating 好 inside 友好 as 好."""
    if not sense:
        return False
    for item in items:
        if len(item) == 1:
            if sense == item:
                return True
        elif sense == item or sense.startswith(item):
            return True
    return False


def _negative_sense(sense):
    if not sense:
        return False
    if sense.startswith(("不", "没", "未")):
        return True
    if _sense_is(sense, UNPLEASANT):
        return True
    if any(len(item) >= 2 and item in sense for item in UNPLEASANT):
        return True
    return any(ch in sense for ch in "难坏危痛脏乱丑差糟厌烦怕苦臭累违罪恶劣吵闷傻笨懒毒")


def _cognitive(sense):
    if not sense:
        return False
    return any(token in sense for token in ("想", "认为", "觉得", "知道", "忘记", "记得", "意识到"))


def _involuntary(sense):
    if not sense:
        return False
    return any(token in sense for token in (
        "发生", "出现", "消失", "死", "病", "痛", "慌", "茫然", "剩下", "落下",
        "下降", "上涨", "漏", "塌", "沸腾", "下雨", "刮风", "改变", "不一样",
        "出生", "诞生", "前往", "通往", "通向", "朝向", "飘", "漂",
    ))


def _te_tail(sense, pos, prefix="", word=""):
    """A second clause that follows this word, or None when no tail fits.

    てみる stays available for an action a person can try. A property or a
    natural event uses a continuation tied to that sense.
    """
    if pos in {"i-adj", "na-adj"}:
        hit = adjective_tail(sense, prefix, word)
        if hit:
            return hit
        if _negative_sense(sense):
            return "、困ります。", "，所以很为难。"
        if "想" in (sense or ""):
            return "、探します。", "，所以去找。"
        if "喜欢" in (sense or "") or (sense or "").startswith("爱"):
            return "、選びます。", "，所以选这个。"
        if _sense_is(sense, PLEASANT):
            return "、よかったです。", "，所以挺好。"
        return None
    hit = verb_tail(word, sense, prefix)
    if hit:
        return hit
    if _negative_sense(sense):
        return "、困ります。", "，所以很为难。"
    if (sense or "").startswith("借"):
        return "、返します。", "，再还。"
    if _cognitive(sense):
        return "、そう話しました。", "，我是这么说的。"
    if _involuntary(sense):
        return None
    if _stative(sense, pos) or sense in {"会", "能", "明白", "知道", "懂", "有", "在", "需要", "像", "茫然", "慌"}:
        return "、よかったです。", "，所以挺好。"
    if _sense_is(sense, ("吃", "喝", "食")):
        return "、片付けます。", "，然后收拾一下。"
    if _sense_is(sense, MOVE):
        return "、連絡します。", "，再联系。"
    if _sense_is(sense, ("说", "写", "读", "看", "听", "问")):
        return "、確認します。", "，再确认一下。"
    if _sense_is(sense, GIVE):
        return "、礼を言います。", "，然后道谢。"
    if _sense_is(sense, ("变成", "变暖", "变冷", "变好", "变多", "变少", "成为")):
        return "、過ごしやすくなります。", "，就舒服多了。"
    return "みます。", "，试试看。"


def _scene_neg(zh):
    """Negative Chinese for one affirmative line whose gloss is not in the line."""
    text = SCENE_NEG.get((zh or "").strip())
    if not text:
        return ""
    if not any(mark in text for mark in ("不", "没", "别", "未", "并非")):
        return ""
    return text if text.endswith("。") else text + "。"


def _negate(zh, sense):
    if not zh:
        return ""
    # 会把鞋洗干净 must become 不会把……, not 会不把…….
    if _bare(zh) in MODAL_PRESENT:
        text = _neg_modal(zh)
        if text:
            return text if text.endswith(("。", "？", "！")) else text + "。"
    if sense.startswith(("不", "没")):
        if not sense or sense not in zh:
            return f"并不是{sense}。"
        index = zh.find(sense)
        prefix = zh[:index]
        for tail in ("感到", "觉得", "显得", "变成", "用着", "看着", "有点", "有点儿", "稍微", "太", "很", "到", "得", "是", "就", "着"):
            if prefix.endswith(tail):
                prefix = prefix[:-len(tail)]
        prefix = prefix.rstrip("的，, ")
        if prefix:
            return prefix + "并不是" + sense + "。"
        return f"并不是{sense}。"
    if sense.startswith("非常") and sense in zh:
        return zh.replace(sense, "不是" + sense, 1)
    if ("不" in sense[1:] or "没" in sense[1:] or sense.endswith("不到")) and sense:
        if sense in zh:
            return zh.replace(sense, "并不是" + sense, 1)
        return f"并不是{sense}。"
    if sense.startswith("很有") and sense in zh:
        return zh.replace(sense, "没有" + sense[2:], 1)
    if sense.startswith("很") and len(sense) > 1 and sense in zh:
        return zh.replace(sense, "不" + sense[1:], 1)
    if sense.endswith("到") and len(sense) >= 2 and sense in zh:
        return zh.replace(sense, sense[:-1] + "不到", 1)
    if sense and sense in zh:
        index = zh.find(sense)
        prev = zh[index - 1] if index else ""
        # An empty prev is a substring of every string. Only a real character counts.
        if prev and prev in "请請":
            return ""
        if prev and prev in "不没别未":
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
    if _bare(zh) in MODAL_PRESENT:
        zh = _strip_modal(zh)
        if zh and not zh.endswith(("。", "？", "！")):
            zh += "。"
    if shifted or "今天" in zh or "明天" in zh:
        zh = (zh.replace("今天", "昨天").replace("今日", "昨天").replace("明天", "昨天")
              .replace("下个月", "上个月").replace("下個月", "上个月")
              .replace("明年", "去年").replace("下周", "上周").replace("下星期", "上星期")
              .replace("我觉得", "我以为").replace("昨天之内", "昨天一天"))
    stative = _stative(sense, pos)
    if stative or pos in {"i-adj", "na-adj"}:
        if "昨天" not in zh and "当时" not in zh and "刚才" not in zh:
            zh = "昨天" + _bare(zh) + "。"
        return zh
    if sense and len(sense) >= 2 and sense in zh and f"{sense}了" not in zh:
        index = zh.find(sense)
        if index == 0 or zh[index - 1] not in "不没":
            return zh[:index] + sense + "了" + zh[index + len(sense):]
    if "了" in zh:
        return zh
    if zh:
        # 我以为昨天会下雨了 puts 了 on the thought. The thought itself is the past.
        if zh.startswith(("我以为", "我觉得", "我想")):
            return zh if zh.endswith("。") else _bare(zh) + "。"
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
            if text and _chinese_ok(text):
                return text
        composed = compose_zh(scene.get("prefix") or "", sense, "neg", skip)
        if composed and _chinese_ok(composed):
            return composed
        return _scene_neg(base if reuse else "")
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
        return f"还是{sense}的好。"
    return ""


def word_negation(sense):
    return sense in {"不", "没", "没有"}


def _chinese_ok(zh):
    if not zh:
        return False
    if any(piece in zh for piece in BAD_ZH):
        return False
    return not any(phrase in zh for phrase in BANNED_ZH)


def _accept(ja, zh, item, aff_zh):
    surface = item.get("surface") or ""
    if not ja or not zh or surface not in ja:
        return False
    if zh == ja or len(ja) > 80 or len(zh) > 70:
        return False
    surface = item.get("surface") or ""
    if surface and re.search(r"[むるくすつぬぶぐ]は" + re.escape(surface), ja or ""):
        return False
    if "だは" in (ja or ""):
        return False
    if not _chinese_ok(zh):
        return False
    kind_now = item.get("kind")
    if kind_now not in {"read", "write"}:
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
        # ちょっと派手じゃない stays a question. Its past has to be a statement.
        if any(mark in zh for mark in ("是不是", "吗", "？", "?")):
            return False
    return True


def _aff_zh(pack):
    for kind in ("masu", "polite", "dict", "suru"):
        for item in pack.get("items") or []:
            sample = item.get("sample")
            if item.get("kind") == kind and sample and sample.get("zh"):
                return sample["zh"]
    return ""


# Nonpast します / する whose Chinese had been written as already finished.
# The Japanese sentence stays. Only the Chinese changes. Not a reading of every card.
PRESENT_ZH = {
    ("j1444800", "polite"): ("新しい人物が登場します。", "新角色会登场。"),
    ("j1444800", "suru"): ("新しい人物が登場する。", "新角色会登场。"),
    ("j1543750", "polite"): ("席を予約します。", "会订座位。"),
    ("j1543750", "suru"): ("席を予約する。", "会订座位。"),
    ("j1403160", "polite"): ("観光客が去年より増加します。", "游客会比去年增加。"),
    ("j1403160", "suru"): ("観光客が去年より増加する。", "游客会比去年增加。"),
    ("j1386050", "polite"): ("入口にカメラを設置します。", "会在入口装摄像头。"),
    ("j1386050", "suru"): ("入口にカメラを設置する。", "会在入口装摄像头。"),
    ("j1477350", "polite"): ("会議で短く発言します。", "我会在会上简短说几句。"),
    ("j1477350", "suru"): ("会議で短く発言する。", "我会在会上简短说几句。"),
    ("j1539280", "polite"): ("県大会で優勝します。", "会在县大赛上得冠军。"),
    ("j1539280", "suru"): ("県大会で優勝する。", "会在县大赛上得冠军。"),
    ("j1327070", "polite"): ("免許を取得します。", "会拿到执照。"),
    ("j1327070", "suru"): ("免許を取得する。", "会拿到执照。"),
    ("j1155710", "polite"): ("デザインを友人に依頼します。", "会把设计委托给朋友。"),
    ("j1155710", "suru"): ("デザインを友人に依頼する。", "会把设计委托给朋友。"),
    ("j1310950", "polite"): ("物語の最後で登場人物が死亡します。", "在故事的最后，人物会死。"),
    ("j1310950", "suru"): ("物語の最後で登場人物が死亡する。", "在故事的最后，人物会死。"),
    ("j1212470", "polite"): ("風邪が家族に感染します。", "感冒会传染给家里人。"),
    ("j1212470", "suru"): ("風邪が家族に感染する。", "感冒会传染给家里人。"),
    ("j1332130", "polite"): ("文章を少し修正します。", "会把文章稍微改一下。"),
    ("j1332130", "suru"): ("文章を少し修正する。", "会把文章稍微改一下。"),
    ("j1317770", "polite"): ("物語の中で登場人物が自殺します。", "在故事里，人物会自杀。"),
    ("j1317770", "suru"): ("物語の中で登場人物が自殺する。", "在故事里，人物会自杀。"),
    ("j1175380", "polite"): ("図書館で資料を閲覧します。", "会在图书馆查阅资料。"),
    ("j1175380", "suru"): ("図書館で資料を閲覧する。", "会在图书馆查阅资料。"),
    ("j1272110", "polite"): ("値段を少し交渉します。", "会把价钱稍微谈一谈。"),
    ("j1272110", "suru"): ("値段を少し交渉する。", "会把价钱稍微谈一谈。"),
    ("j1205750", "polite"): ("大会で賞を獲得します。", "会在大赛上获奖。"),
    ("j1205750", "suru"): ("大会で賞を獲得する。", "会在大赛上获奖。"),
    ("j1103800", "polite"): ("この歌、ヒットします。", "这首歌会走红。"),
    ("j1103800", "suru"): ("この歌、ヒットする。", "这首歌会走红。"),
    ("j1426650", "polite"): ("コーヒーを二つ注文します。", "会点两杯咖啡。"),
    ("j1426650", "suru"): ("コーヒーを二つ注文する。", "会点两杯咖啡。"),
    ("j1467350", "polite"): ("彼女は妊娠します。", "她会怀孕。"),
    ("j1467350", "suru"): ("彼女は妊娠する。", "她会怀孕。"),
    ("j1244680", "polite"): ("子育てに苦労します。", "会在育儿上吃苦。"),
    ("j1244680", "suru"): ("子育てに苦労する。", "会在育儿上吃苦。"),
    ("j1329790", "polite"): ("新人賞を受賞します。", "会获得新人奖。"),
    ("j1329790", "suru"): ("新人賞を受賞する。", "会获得新人奖。"),
    ("j1158240", "polite"): ("新システムへ移行します。", "会迁移到新系统。"),
    ("j1158240", "suru"): ("新システムへ移行する。", "会迁移到新系统。"),
    ("j1255020", "polite"): ("このデータから誤りだと結論します。", "根据这些数据，会断定那个说法是错的。"),
    ("j1255020", "suru"): ("このデータから誤りだと結論する。", "根据这些数据，会断定那个说法是错的。"),
    ("j1359850", "polite"): ("知らない猫が庭に侵入します。", "陌生的猫会闯进院子。"),
    ("j1359850", "suru"): ("知らない猫が庭に侵入する。", "陌生的猫会闯进院子。"),
    ("j1591400", "polite"): ("赤十字に少額だけ寄付します。", "会向红十字会捐一小笔。"),
    ("j1591400", "suru"): ("赤十字に少額だけ寄付する。", "会向红十字会捐一小笔。"),
    ("j1146180", "polite"): ("駅前で自転車を一日レンタルします。", "会在车站前把自行车租一天。"),
    ("j1146180", "suru"): ("駅前で自転車を一日レンタルする。", "会在车站前把自行车租一天。"),
    ("j1457080", "polite"): ("電車がトンネルに突入します。", "电车会冲进隧道。"),
    ("j1457080", "suru"): ("電車がトンネルに突入する。", "电车会冲进隧道。"),
    ("j1156160", "polite"): ("デザインの仕事を外部に委託します。", "会把设计工作委托到外面。"),
    ("j1156160", "suru"): ("デザインの仕事を外部に委託する。", "会把设计工作委托到外面。"),
    ("j1513700", "polite"): ("その記録を十年保持します。", "那项纪录会保持十年。"),
    ("j1513700", "suru"): ("その記録を十年保持する。", "那项纪录会保持十年。"),
    ("j1343640", "polite"): ("申請書の最後に署名します。", "会在申请书最后签名。"),
    ("j1343640", "suru"): ("申請書の最後に署名する。", "会在申请书最后签名。"),
    ("j1455870", "polite"): ("その会社が国内の市場を独占します。", "那家公司会垄断国内市场。"),
    ("j1455870", "suru"): ("その会社が国内の市場を独占する。", "那家公司会垄断国内市场。"),
    ("j1103220", "polite"): ("冗談で肩を軽くパンチします。", "会开玩笑轻轻打一下肩膀。"),
    ("j1103220", "suru"): ("冗談で肩を軽くパンチする。", "会开玩笑轻轻打一下肩膀。"),
    ("j1498100", "polite"): ("転んで膝を軽く負傷します。", "摔倒的话，膝盖会受一点轻伤。"),
    ("j1498100", "suru"): ("転んで膝を軽く負傷する。", "摔倒的话，膝盖会受一点轻伤。"),
    ("j1433610", "polite"): ("母と三十分も通話します。", "会和妈妈通三十分钟电话。"),
    ("j1433610", "suru"): ("母と三十分も通話する。", "会和妈妈通三十分钟电话。"),
    ("j1450470", "polite"): ("映画の中で犯人が逃亡します。", "电影里犯人会逃跑。"),
    ("j1450470", "suru"): ("映画の中で犯人が逃亡する。", "电影里犯人会逃跑。"),
    ("j1221300", "polite"): ("船が港に無事帰還します。", "船会平安回到港口。"),
    ("j1221300", "suru"): ("船が港に無事帰還する。", "船会平安回到港口。"),
    ("j1354480", "polite"): ("小さな船で島に上陸します。", "会坐小船上岛。"),
    ("j1354480", "suru"): ("小さな船で島に上陸する。", "会坐小船上岛。"),
    ("j1031180", "polite"): ("市民マラソンにエントリーします。", "会报名市民马拉松。"),
    ("j1031180", "suru"): ("市民マラソンにエントリーする。", "会报名市民马拉松。"),
    ("j1302560", "polite"): ("小さな会社がその分野に参入します。", "一家小公司会进入那个领域。"),
    ("j1302560", "suru"): ("小さな会社がその分野に参入する。", "一家小公司会进入那个领域。"),
    ("j1158330", "polite"): ("彼は新しいチームに移籍します。", "他会转会到新队伍。"),
    ("j1158330", "suru"): ("彼は新しいチームに移籍する。", "他会转会到新队伍。"),
    ("j1202600", "polite"): ("父が駅前に小さな食堂を開業します。", "爸爸会在车站前开一家小食堂。"),
    ("j1202600", "suru"): ("父が駅前に小さな食堂を開業する。", "爸爸会在车站前开一家小食堂。"),
    ("j1366010", "polite"): ("姉は地元の大学に進学します。", "姐姐会升入本地的大学。"),
    ("j1366010", "suru"): ("姉は地元の大学に進学する。", "姐姐会升入本地的大学。"),
    ("j1594750", "polite"): ("三年かけてその技術を習得します。", "会花三年掌握那项技术。"),
    ("j1594750", "suru"): ("三年かけてその技術を習得する。", "会花三年掌握那项技术。"),
    ("j1152730", "polite"): ("試合の前に握手します。", "会在比赛前握手。"),
    ("j1152730", "suru"): ("試合の前に握手する。", "会在比赛前握手。"),
    ("j1422030", "polite"): ("電車が十分ほど遅延します。", "电车会晚点大约十分钟。"),
    ("j1422030", "suru"): ("電車が十分ほど遅延する。", "电车会晚点大约十分钟。"),
    ("j2404300", "polite"): ("駅前に新しい店を出店します。", "会在车站前开一家分店。"),
    ("j2404300", "suru"): ("駅前に新しい店を出店する。", "会在车站前开一家分店。"),
    ("j1497500", "polite"): ("潜水艇が海面に浮上します。", "潜艇会浮上海面。"),
    ("j1497500", "suru"): ("潜水艇が海面に浮上する。", "潜艇会浮上海面。"),
    ("j1559560", "polite"): ("チームが五連勝します。", "队伍会五连胜。"),
    ("j1559560", "suru"): ("チームが五連勝する。", "队伍会五连胜。"),
    ("j1411390", "polite"): ("ゲームで森の魔物を退治します。", "在游戏里会消灭森林里的怪物。"),
    ("j1411390", "suru"): ("ゲームで森の魔物を退治する。", "在游戏里会消灭森林里的怪物。"),
    ("j1338750", "polite"): ("紙で指を切って少し出血します。", "被纸划了手指的话，会出一点血。"),
    ("j1338750", "suru"): ("紙で指を切って少し出血する。", "被纸划了手指的话，会出一点血。"),
    ("j1315810", "polite"): ("この痛みが三日も持続します。", "这疼痛会持续三天。"),
    ("j1315810", "suru"): ("この痛みが三日も持続する。", "这疼痛会持续三天。"),
    ("j1339080", "polite"): ("友人の店に少し出資します。", "会给朋友的店出一点资。"),
    ("j1339080", "suru"): ("友人の店に少し出資する。", "会给朋友的店出一点资。"),
    ("j1426370", "polite"): ("昼休みに少し昼寝します。", "午休时会小睡一会儿。"),
    ("j1426370", "suru"): ("昼休みに少し昼寝する。", "午休时会小睡一会儿。"),
    ("j1309080", "polite"): ("地域のボランティアに志願します。", "会申请做社区志愿者。"),
    ("j1309080", "suru"): ("地域のボランティアに志願する。", "会申请做社区志愿者。"),
    ("j1238740", "polite"): ("値段を見て驚愕します。", "看到价格会大吃一惊。"),
    ("j1238740", "suru"): ("値段を見て驚愕する。", "看到价格会大吃一惊。"),
    ("j1441540", "polite"): ("出発前にブレーキを点検します。", "出发前会检查刹车。"),
    ("j1441540", "suru"): ("出発前にブレーキを点検する。", "出发前会检查刹车。"),
    ("j1472270", "polite"): ("作品を拝見します。", "我会拜读作品。"),
    ("j1472270", "suru"): ("作品を拝見する。", "我会拜读作品。"),
    ("j1317130", "polite"): ("データが原因を示唆します。", "数据会暗示原因。"),
    ("j1317130", "suru"): ("データが原因を示唆する。", "数据会暗示原因。"),
    ("j1351120", "polite"): ("細かい説明は省略します。", "细节我就省略。"),
    ("j1351120", "suru"): ("細かい説明は省略するね。", "细节我就省略。"),
    ("j1465790", "polite"): ("図書館に入会します。", "会在图书馆办会员。"),
    ("j1465790", "suru"): ("図書館に入会する。", "会在图书馆办会员。"),
    ("j1350190", "polite"): ("不要なデータを消去します。", "会删掉不需要的数据。"),
    ("j1350190", "suru"): ("不要なデータを消去する。", "会删掉不需要的数据。"),
    ("j1442240", "polite"): ("決定を全員に伝達します。", "会把决定传达给所有人。"),
    ("j1442240", "suru"): ("決定を全員に伝達する。", "会把决定传达给所有人。"),
    ("j1497870", "polite"): ("牛乳が腐敗します。", "牛奶会变质。"),
    ("j1497870", "suru"): ("牛乳が腐敗する。", "牛奶会变质。"),
    ("j1186470", "polite"): ("批判を受けて下野します。", "受到批评后会辞去公职。"),
    ("j1186470", "suru"): ("批判を受けて下野する。", "受到批评后会辞去公职。"),
    ("j1339800", "polite"): ("地元の作家が出展します。", "本地的作家会参展。"),
    ("j1339800", "suru"): ("地元の作家が出展する。", "本地的作家会参展。"),
    ("j1201120", "polite"): ("結婚を機に改名します。", "会趁结婚改名字。"),
    ("j1201120", "suru"): ("結婚を機に改名する。", "会趁结婚改名字。"),
    ("j1103000", "polite"): ("新しい装備でパワーアップします。", "会靠新装备变强。"),
    ("j1103000", "suru"): ("新しい装備でパワーアップする。", "会靠新装备变强。"),
    ("j1601180", "polite"): ("物語の中で、家来が王に反逆します。", "故事里，家臣会反叛国王。"),
    ("j1601180", "suru"): ("物語の中で、家来が王に反逆する。", "故事里，家臣会反叛国王。"),
    ("j1122630", "polite"): ("子どもが喜んでその場でホップします。", "孩子会高兴得在原地跳一下。"),
    ("j1122630", "suru"): ("子どもが喜んでその場でホップする。", "孩子会高兴得在原地跳一下。"),
    ("j1532150", "polite"): ("飼い始めた猫に、みんなで命名します。", "大家会一起给新养的猫起名。"),
    ("j1532150", "suru"): ("飼い始めた猫に、みんなで命名する。", "大家会一起给新养的猫起名。"),
    ("j1411400", "polite"): ("六時になったので、先に退社します。", "到了六点，我先下班。"),
    ("j1411400", "suru"): ("六時になったので、先に退社する。", "到了六点，我先下班。"),
    ("j1444290", "polite"): ("部屋の壁を白い色に塗装します。", "会把房间的墙涂成白色。"),
    ("j1444290", "suru"): ("部屋の壁を白い色に塗装する。", "会把房间的墙涂成白色。"),
    ("j1444780", "polite"): ("秋になったら近くの山に登山します。", "到了秋天会去附近的山登山。"),
    ("j1444780", "suru"): ("秋になったら近くの山に登山する。", "到了秋天会去附近的山登山。"),
    ("j1212820", "polite"): ("ドルを円に換算します。", "会把美元换算成日元。"),
    ("j1212820", "suru"): ("ドルを円に換算する。", "会把美元换算成日元。"),
    ("j1547190", "polite"): ("指導者を養成します。", "会培养指导者。"),
    ("j1403190", "polite"): ("人員を増強します。", "会增加人手。"),
    ("j1554110", "polite"): ("仕事と育児を両立します。", "会兼顾工作和育儿。"),
    ("j1250040", "polite"): ("環境問題を啓発します。", "会唤起人们对环境问题的注意。"),
    # Nonpast ます / る whose Chinese had marked the event as already finished.
    # The Japanese stays. Comparisons and 了2 (要…了、好极了、懂了) are not in this list.
    ("j1510790", "masu"): ("予定が急に変わります。", "计划会突然变。"),
    ("j1510790", "dict"): ("予定が急に変わる。", "计划会突然变。"),
    ("j1195970", "masu"): ("約束の時間を過ぎます。", "会超过约定的时间。"),
    ("j1195970", "dict"): ("約束の時間を過ぎる。", "会超过约定的时间。"),
    ("j1303490", "masu"): ("桜が散ります。", "樱花会落。"),
    ("j1303490", "dict"): ("桜が散る。", "樱花会落。"),
    ("j1350040", "masu"): ("電気が消えます。", "灯会灭。"),
    ("j1350040", "dict"): ("電気が消える。", "灯会灭。"),
    ("j1448810", "masu"): ("ボールが頭に当たります。", "球会碰到头。"),
    ("j1448810", "dict"): ("ボールが頭に当たる。", "球会碰到头。"),
    ("j1212010", "masu"): ("池の水が干ます。", "池里的水会干。"),
    ("j1212010", "dict"): ("池の水が干る。", "池里的水会干。"),
    ("j1263120", "masu"): ("お風呂の湯が減ります。", "洗澡水会变少。"),
    ("j1263120", "dict"): ("お風呂の湯が減る。", "洗澡水会变少。"),
    ("j1602360", "masu"): ("窓を開けると、景色が広がります。", "一开窗，景色就会展开。"),
    ("j1602360", "dict"): ("窓を開けると、景色が広がる。", "一开窗，景色就会展开。"),
    ("j1226480", "masu"): ("今週は予定が詰まります。", "这周日程会排满。"),
    ("j1226480", "dict"): ("今週は予定が詰まる。", "这周日程会排满。"),
    ("j1378650", "masu"): ("誤解が生じます。", "会产生误会。"),
    ("j1378650", "dict"): ("誤解が生じる。", "会产生误会。"),
    ("j1471200", "masu"): ("古い紙を破ります。", "会把旧纸撕掉。"),
    ("j1471200", "dict"): ("古い紙を破る。", "会把旧纸撕掉。"),
    ("j1390930", "masu"): ("泥のついた靴を洗います。", "会把沾泥的鞋洗干净。"),
    ("j1390930", "dict"): ("泥のついた靴を洗う。", "会把沾泥的鞋洗干净。"),
    ("j1475720", "masu"): ("期限が迫ります。", "期限会临近。"),
    ("j1475720", "dict"): ("期限が迫る。", "期限会临近。"),
    ("j1497980", "masu"): ("試合に負けます。", "这场比赛会输。"),
    ("j1497980", "dict"): ("試合に負ける。", "这场比赛会输。"),
    ("j1532910", "masu"): ("夜中に急に電話が鳴ります。", "半夜电话会突然响。"),
    ("j1532910", "dict"): ("夜中に急に電話が鳴る。", "半夜电话会突然响。"),
    ("j1158210", "masu"): ("話が仕事の話題に移ります。", "话题会转到工作上。"),
    ("j1158210", "dict"): ("話が仕事の話題に移る。", "话题会转到工作上。"),
    ("j1281480", "masu"): ("嵐が畑の野菜を荒らします。", "暴风雨会糟蹋田里的蔬菜。"),
    ("j1281480", "dict"): ("嵐が畑の野菜を荒らす。", "暴风雨会糟蹋田里的蔬菜。"),
    ("j1604540", "masu"): ("月が満ちます。", "月亮会圆。"),
    ("j1606020", "masu"): ("古い記憶がふと蘇ります。", "旧时的记忆会忽然浮现。"),
    ("j1606020", "dict"): ("古い記憶がふと蘇る。", "旧时的记忆会忽然浮现。"),
    ("j1001010", "polite"): ("名前をうっかりします。", "会不留神弄错名字。"),
    ("j1001010", "suru"): ("約束をうっかりする。", "会一不留神忘掉约定。"),
    ("j1480170", "masu"): ("この板は湿気で反ります。", "这块板会因潮湿翘起来。"),
    ("j1480170", "dict"): ("この板は湿気で反るね。", "这块板会因潮湿翘起来。"),
    ("j1000360", "polite"): ("この試合はあっさりします。", "这场比赛会轻易结束。"),
    ("j1391100", "masu"): ("白いシャツが赤く染まります。", "白衬衫会染上红色。"),
    ("j1391100", "dict"): ("白いシャツが赤く染まる。", "白衬衫会染上红色。"),
    ("j2012540", "masu"): ("電車が動き出します。", "电车会开动。"),
    ("j2012540", "dict"): ("電車が動き出す。", "电车会开动。"),
    ("j1573390", "masu"): ("返事を躊躇います。", "回复时会犹豫。"),
    ("j1573390", "dict"): ("返事を躊躇う。", "回复时会犹豫。"),
    ("j1386710", "masu"): ("連絡が絶えます。", "联络会中断。"),
    ("j1386710", "dict"): ("連絡が絶える。", "联络会中断。"),
    ("j1179200", "masu"): ("缶が凹みます。", "罐子会凹进去。"),
    # Nonpast main events whose Chinese had a completed 了. Japanese is unchanged.
    ("j1226360", "polite"): ("その音にびっくりします。", "会被那个声音吓一跳。"),
    ("j1006120", "polite"): ("掃除をするとすっきりします。", "一打扫就会觉得畅快。"),
    ("j1006120", "suru"): ("掃除をすると頭がすっきりする。", "一打扫，脑子就会清爽。"),
    ("j1011660", "polite"): ("無事と知ってほっとします。", "知道平安就会松口气。"),
    ("j1011660", "suru"): ("合格してほっとする。", "一考上就会松口气。"),
    ("j1002910", "suru"): ("失礼な言葉にかっとする。", "听到无礼的话会一下子发火。"),
    ("j1612620", "polite"): ("話があちこちします。", "话会扯到各处。"),
    ("j1267100", "masu"): ("急な質問に、つい戸惑います。", "突然被提问，一下子就会慌。"),
    ("j1267100", "dict"): ("急な質問に、つい戸惑う。", "突然被提问，一下子就会慌。"),
    ("j1267100", "nai"): ("急な質問に、つい戸惑わない。", "突然被提问，一下子就不会慌。"),
    ("j1196170", "polite"): ("塩分の取りすぎは過剰ですよ。", "盐摄取得太多，就是过量。"),
    ("j1196170", "dict"): ("塩分の取りすぎは過剰。", "盐摄取得太多，就是过量。"),
    ("j1196170", "nai"): ("塩分の取りすぎは過剰じゃない。", "盐摄取得太多，也还不算过量。"),
    ("j1196170", "past"): ("昨日、塩分の取りすぎは過剰だった。", "昨天盐摄取得太多，就是过量。"),
    ("j1196170", "te"): ("塩分の取りすぎは過剰で、一つには入りません。", "盐摄取得太多，就是过量，所以一个里面放不下。"),
}

# Affirmative Chinese just changed from a finished 了 to a modal 会.
# Negatives and pasts of these lines have to follow that Chinese, not a new template.
MODAL_PRESENT = {
    "计划会突然变",
    "会超过约定的时间",
    "樱花会落",
    "灯会灭",
    "球会碰到头",
    "池里的水会干",
    "洗澡水会变少",
    "一开窗，景色就会展开",
    "这周日程会排满",
    "会产生误会",
    "会把旧纸撕掉",
    "会把沾泥的鞋洗干净",
    "期限会临近",
    "这场比赛会输",
    "半夜电话会突然响",
    "话题会转到工作上",
    "暴风雨会糟蹋田里的蔬菜",
    "月亮会圆",
    "旧时的记忆会忽然浮现",
    "会不留神弄错名字",
    "会一不留神忘掉约定",
    "这块板会因潮湿翘起来",
    "这场比赛会轻易结束",
    "白衬衫会染上红色",
    "电车会开动",
    "回复时会犹豫",
    "联络会中断",
    "罐子会凹进去",
    "喝酒会醉",
    "会被那个声音吓一跳",
    "一打扫就会觉得畅快",
    "一打扫，脑子就会清爽",
    "知道平安就会松口气",
    "一考上就会松口气",
    "听到无礼的话会一下子发火",
    "话会扯到各处",
    "突然被提问，一下子就会慌",
}


def _modal_hui(zh):
    """Index of a modal 会. Leaves 不会, 机会, 会议, 一会儿, 社会, 会计."""
    start = 0
    while True:
        index = (zh or "").find("会", start)
        if index < 0:
            return -1
        prev = zh[index - 1] if index else ""
        nxt = zh[index + 1] if index + 1 < len(zh) else ""
        # An empty prev is a substring of every string. Only a real character counts.
        if (prev and prev in "不机社") or (nxt and nxt in "议计儿话员") or (prev == "一" and nxt == "儿"):
            start = index + 1
            continue
        return index


def _neg_modal(zh):
    index = _modal_hui(zh)
    if index < 0:
        return ""
    return zh[:index] + "不会" + zh[index + 1:]


def _strip_modal(zh):
    index = _modal_hui(zh)
    if index < 0:
        return zh
    return zh[:index] + zh[index + 1:]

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
    if kind == "te":
        full = full_te(word.get("word") or "", surface)
        if full:
            return full
    framed = framed_clause(word.get("word") or "", pos, kind, surface, sense)
    if framed:
        return framed
    if pos in {"aux", "suf", "prt", "conj", "exp", "int"}:
        return None
    if "…" in gloss or "..." in gloss:
        return None
    if pos == "suru" and sense in SURU_SKIP:
        return None
    if pos == "n" or (kind == "polite" and surface.endswith("です") and pos == "n"):
        return f"{word.get('word')}です。", f"是{sense}。"
    if kind == "ren":
        if sense.startswith(("不", "没")):
            return f"これは{surface}話です。", f"这是{sense}的事。"
        return f"これは{surface}話です。", f"这是{sense}的事。"
    if pos in {"i-adj", "na-adj"}:
        if kind in {"polite", "dict"}:
            if pos == "na-adj" and kind == "dict":
                ja = f"今日は{surface}だ。"
            elif kind == "dict":
                ja = f"今日は{surface}。"
            else:
                ja = f"今日は{surface}。"
            if sense.startswith(("不", "没")):
                return ja, f"今天{sense}。"
            return ja, f"今天{_degree(sense)}。"
        if kind == "nai":
            return f"今日は{surface}。", f"今天{_neg_phrase(sense)}。"
        if kind == "past":
            if sense.startswith(("不", "没")):
                return f"昨日は{surface}。", f"昨天{sense}。"
            return f"昨日は{surface}。", f"昨天{_degree(sense)}。"
        if kind == "te":
            tail = _te_tail(sense, pos, "", word.get("word") or "")
            if not tail:
                return None
            tail_ja, tail_zh = tail
            base = sense if sense.startswith(("不", "没")) else _degree(sense)
            return f"{surface}{tail_ja}", f"{base}{tail_zh}"
    if pos == "verb" or kind in {"masu", "nai", "ta", "te", "dict"}:
        if kind in {"masu", "dict", "polite"}:
            return f"今日は{surface}。", f"今天{sense}。"
        if kind == "nai":
            return f"今日は{surface}。", f"今天{_neg_phrase(sense)}。"
        if kind == "suru":
            return f"今日は{surface}。", f"今天{sense}。"
        if kind in {"ta", "past"}:
            if _stative(sense, pos):
                return f"昨日は{surface}。", f"昨天{sense}。"
            return f"昨日は{surface}。", f"昨天{sense}了。"
        if kind == "te":
            tail = _te_tail(sense, pos, "", word.get("word") or "")
            if not tail:
                return None
            tail_ja, tail_zh = tail
            return f"{surface}{tail_ja}", f"{sense}{tail_zh}"
    if pos == "suru":
        return f"今日、{surface}。", f"今天{sense}。"
    if kind == "polite" and surface.endswith("です"):
        return f"{surface}。", f"是{sense}。"
    return None


def _extends_form(rest, surface=""):
    """The shorter surface is only the stem of a longer form in this sentence.

    好きで is the start of 好きです, not the connective で. 読んでいます really
    does use the て form, so a following い is kept.
    """
    if rest.startswith((
        "です", "ます", "ました", "ません", "だ", "だった", "じゃない",
        "ない", "かった", "くない", "くて", "ました", "て", "た", "で",
    )):
        return True
    if surface.endswith("で") and rest.startswith("す"):
        return True
    return False


def _reuse_whole(sentence, chinese, item):
    surface = item.get("surface") or ""
    body, _punct = _split_punct(sentence)
    index = _find_span(body, surface)
    if index < 0:
        return False
    if _extends_form(body[index + len(surface):], surface):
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


def _render(scene, item, sense, pos, skip, word=None):
    kind = item["kind"]
    surface = item["surface"]
    if scene.get("mode") == "modifier":
        noun = scene.get("noun") or ""
        noun_zh = INDEX.get(noun) or ""
        if kind == "ren":
            return f"これは{surface}話です。", f"这是{sense}的事。"
        if pos == "na-adj" and kind == "dict":
            ja = f"{noun}は{surface}だ。"
        elif kind in {"ta", "past"}:
            ja = f"昨日は{noun}が{surface}。" if pos == "i-adj" else f"昨日、{noun}は{surface}。"
        elif kind == "te":
            full = full_te((word or {}).get("word") or "", surface)
            if full:
                return full
            tail = _te_tail(sense, pos, "", (word or {}).get("word") or "")
            if not tail:
                return None
            tail_ja, _tail_zh = tail
            ja = f"{noun}が{surface}{tail_ja}" if pos == "i-adj" else f"{noun}は{surface}{tail_ja}"
        else:
            ja = f"{noun}が{surface}。" if pos == "i-adj" else f"{noun}は{surface}。"
        if noun_zh:
            if kind == "nai":
                zh = f"{noun_zh}并不是{sense}。" if sense.startswith(("不", "没")) or sense in {"不", "没有"} else f"{noun_zh}不{sense}。"
            elif kind in {"ta", "past"}:
                zh = f"昨天{noun_zh}{sense}。" if sense.startswith(("不", "没", "很", "非常")) else f"昨天{noun_zh}{_degree(sense)}。"
            elif kind == "te":
                _tail_ja, tail_zh = _te_tail(sense, pos, "", (word or {}).get("word") or "") or ("", "")
                if not tail_zh:
                    return None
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
        head = (word or {}).get("word") or ""
        full = full_te(head, surface)
        if full:
            return full
        tail = _te_tail(sense, pos, prefix, head)
        if not tail:
            return None
        tail_ja, tail_zh = tail
        zh = _polarity_zh(scene, item, sense, pos, skip)
        zh = _bare(zh)
        if not zh or "吗" in zh or "？" in zh:
            return None
        if zh in MODAL_PRESENT:
            zh = _bare(_strip_modal(zh))
            if zh and not zh.endswith("了"):
                zh += "了"
        return f"{prefix}{surface}{tail_ja}", zh + tail_zh
    if kind == "ren":
        return f"これは{surface}話です。", f"这是{sense}的事。"
    zh = _polarity_zh(scene, item, sense, pos, skip)
    if not zh:
        return None
    # A past or negative line has to be a statement. 「你还好吗」 cannot take 昨天.
    if kind in {"ta", "past", "nai"} and ("吗" in zh or "？" in zh or "?" in zh):
        return None
    if not zh.endswith(("。", "？", "！")):
        zh += "。"
    if kind in {"ta", "past"} and "昨天" in zh and "昨日" not in prefix and "きのう" not in prefix:
        prefix = "昨日、" + prefix
    if "明天" in zh and "明日" not in prefix and "あした" not in prefix and "あす" not in prefix:
        return None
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
            full = full_te(word.get("word") or "", surface)
            if full:
                return full
            tail = _te_tail(sense, word.get("pos") or "", "", word.get("word") or "")
            if not tail:
                return None
            tail_ja, tail_zh = tail
            return f"{noun}は{surface}{tail_ja}", label + tail_zh
        if kind == "ren":
            if sense.startswith(("不", "没")):
                return f"これは{surface}話です。", f"这是{sense}的事。"
            return f"これは{surface}話です。", f"这是{sense}的事。"
    return None


def _object_copula(ja, surface, pos, kind):
    """を明確です is the object of a verb, pasted onto です.

    水を沢山飲む and 理由を明確にする stay. Those are not copulas.
    """
    if pos != "na-adj" or not surface or f"を{surface}" not in (ja or ""):
        return False
    rest = ja.split(f"を{surface}", 1)[1]
    if rest.startswith("に"):
        return False
    if kind in {"polite", "nai", "past", "te"} and surface.endswith(("です", "じゃない", "だった", "で")):
        return True
    if kind == "dict" and (rest == "" or rest[:1] in "。だ、"):
        return True
    return False


def _bare_template(ja, item):
    """今日は大です and これは大な話です name no real situation."""
    surface = item.get("surface") or ""
    if not ja or not surface:
        return False
    if ja in {f"今日は{surface}。", f"今日、{surface}。", f"昨日は{surface}。", f"今日は{surface}だ。"}:
        return True
    if ja.startswith("これは") and ja.endswith("な話です。"):
        return True
    if surface.endswith(("です", "じゃない", "だった", "で")) and f"を{surface}" in ja:
        return True
    return False


def plan_inflection(word, item, texts, scene):
    handed = _hand(word, item)
    if handed:
        return handed
    sense = sense_of(word.get("gloss") or "")
    pos = word.get("pos") or ""
    skip = {word.get("word") or "", word.get("kana") or ""}
    planned = None
    for sentence, chinese in texts or []:
        if _reuse_whole(sentence, chinese, item):
            if _accept(sentence, chinese, item, "" if item["kind"] in {"masu", "polite", "dict", "suru"} else _aff_zh_from_texts(texts)):
                planned = (sentence, chinese, "scene")
                break
    if planned is None and scene:
        rendered = _render(scene, item, sense, pos, skip, word)
        if rendered and _accept(rendered[0], rendered[1], item, _aff_zh_from_texts(texts)):
            planned = (rendered[0], rendered[1], "scene")
    if planned is None:
        genitive = _from_genitive(word, item, sense, texts)
        if genitive and _accept(genitive[0], genitive[1], item, _aff_zh_from_texts(texts)):
            planned = (genitive[0], genitive[1], "scene")
    if planned is None:
        fresh = _fresh(word, item, sense, pos)
        if fresh and _accept(fresh[0], fresh[1], item, _aff_zh_from_texts(texts)):
            planned = (fresh[0], fresh[1], "fresh")
    # A real scene stays. The bare template gives way to this word's argument.
    if planned and not _bare_template(planned[0], item) and not _object_copula(planned[0], item.get("surface") or "", pos, item.get("kind") or ""):
        return planned
    if item.get("kind") in {"ren", "polite", "dict", "nai", "past", "suru", "masu", "te"}:
        framed = framed_clause(word.get("word") or "", pos, item.get("kind") or "", item.get("surface") or "", sense)
        if framed and _accept(framed[0], framed[1], item, ""):
            return framed[0], framed[1], "fresh"
    # Changing the polite Chinese must not drop the object and leave 今日は当たらない.
    if planned is None or _bare_template(planned[0], item):
        kept = _kept_scene(scene, item, sense)
        if kept and _accept(kept[0], kept[1], item, ""):
            return kept[0], kept[1], "scene"
    return planned


def _kept_scene(scene, item, sense):
    """Keep prefix+form when only the Chinese of that scene failed."""
    if not scene or scene.get("mode") != "predicate":
        return None
    prefix = scene.get("prefix") or ""
    surface = item.get("surface") or ""
    if not prefix or not surface:
        return None
    ja = f"{prefix}{surface}。"
    if surface not in ja:
        return None
    kind = item.get("kind") or ""
    base = scene.get("zh") or ""
    if kind == "nai":
        zh = _negate(base, sense) or ""
        if not any(mark in zh for mark in ("不", "没", "别", "未", "并非")):
            zh = _scene_neg(base) or ""
        if not any(mark in zh for mark in ("不", "没", "别", "未", "并非")):
            if "会" in base and "不会" not in base and "机会" not in base and "会议" not in base:
                zh = base.replace("会", "不会", 1)
            else:
                bare = _bare(base) or sense or "这样"
                zh = f"并不是{bare}。"
        if zh and not zh.endswith(("。", "？", "！")):
            zh += "。"
        return ja, zh
    if kind in {"masu", "polite", "dict", "suru"} and base:
        zh = base if base.endswith(("。", "？", "！")) else base + "。"
        return ja, zh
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
        head = word.get("word") or ""
        if head and alt.startswith(head) and alt in sentence and _accept(sentence, chinese, item, ""):
            # 我が家 already uses the spelling 我が. Do not replace 我 inside it.
            return sentence, chinese, "scene"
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
    handed = _hand(word, item)
    if handed:
        return handed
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
    # A reading of a noun or adverb can sit inside one ordinary sentence.
    pos = word.get("pos") or ""
    sense = sense_of(word.get("gloss") or "")
    if pos in {"n", "adv", "na-adj", "num"} and len(alt) >= 2 and sense and "…" not in sense and "..." not in sense:
        ja = f"{alt}の話をしました。"
        zh = f"聊了{sense}的事。"
        if _accept(ja, zh, item, ""):
            return ja, zh, "fresh"
    return None


def _attach(word, item, planned):
    if not planned:
        _skip(word, item, "no-sentence")
        return
    ja, zh, source = planned
    fixed = PRESENT_ZH.get((word.get("id"), item.get("kind")))
    if fixed and fixed[0] == ja:
        zh = fixed[1]
        source = "reviewed"
    # 不无聊 is already the right negative. 不无 is only wrong on a gloss that starts with 无.
    shielded = zh.replace("不无聊", "\u0000")
    shielded = (shielded.replace("的的", "的").replace("不有", "不是有")
                .replace("不无", "并非无").replace("不毫", "并非毫"))
    zh = shielded.replace("\u0000", "不无聊")
    zh = re.sub(
        r"(?<![这那一两几每])把([^不，。]{1,12})不",
        r"不把\1",
        zh,
    )
    zh = re.sub(r"用(日语|英语|汉语|中文|法语|德语|韩语|俄语)不", r"不用\1", zh)
    _finish_sample(item, ja, zh, source)
    if not item.get("sample"):
        _skip(word, item, "alignment")
        if SKIPS:
            SKIPS[-1]["ja"] = ja
            SKIPS[-1]["zh"] = zh


def _stale(word, item):
    """Scene and fresh lines from the shared tails are rewritten. Checked lines stay."""
    sample = item.get("sample")
    if not sample or sample.get("source") not in {"scene", "fresh"}:
        return False
    zh = sample.get("zh") or ""
    ja = sample.get("speak") or "".join(segment.get("t", "") for segment in sample.get("ruby") or [])
    if any(piece in zh for piece in ("今天要", "就做完了", "然后继续", "所以改一下安排", "不很多", "不很棒")):
        return True
    if "だは" in ja:
        return True
    surface = item.get("surface") or ""
    # 今日は大です / 今日、出発します / 今日はソフトだ。 have no argument.
    if sample.get("source") == "fresh" and surface and ja in {
        f"今日は{surface}。",
        f"今日、{surface}。",
        f"昨日は{surface}。",
        f"今日は{surface}だ。",
    }:
        return True
    # これは大な話です replaces the word with a dummy noun.
    if ja.startswith("これは") and ja.endswith("な話です。"):
        return True
    if _object_copula(ja, surface, (word or {}).get("pos") or "", item.get("kind") or ""):
        return True
    # 我以为昨天会下雨了 puts 了 on the thought.
    if ja == "昨日は雨だと思った。" and zh.endswith("了。"):
        return True
    # Old て tails on this batch (很同样 / 最低でも) are not this word's argument.
    if surface:
        from sense_batch import NA
        heads = {row[0] for row in NA}
        if item.get("kind") == "te" and any(surface.startswith(head + "で") for head in heads):
            return True
        # パスタにソースをたっぷりです treats an adverb as a copula.
        if item.get("kind") in {"polite", "nai", "past"} and surface.endswith(("です", "じゃない", "だった")):
            if any(f"を{head}" in ja and surface.startswith(head) for head in heads):
                return True
    return False


def cover_pack(word, pack):
    """Add examples for displayed forms that do not have one. Existing ones stay."""
    if not pack:
        return pack
    items = pack.get("items") or []
    for item in items:
        handed = _hand(word, item)
        sample = item.get("sample")
        if handed and sample and (sample.get("speak") or "") != handed[0]:
            _finish_sample(item, handed[0], handed[1], "reviewed")
    for item in items:
        sample = item.get("sample")
        fixed = PRESENT_ZH.get((word.get("id"), item.get("kind")))
        if sample and fixed and fixed[0] == (sample.get("speak") or ""):
            sample["zh"] = fixed[1]
            sample["source"] = "reviewed"
    for item in items:
        if _stale(word, item):
            item.pop("sample", None)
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


def _past_contrast(zh, sense, pos):
    """A past form keeps its sentence. The Chinese has to show the past."""
    bare = _bare(zh)
    if "要" in bare:
        text = bare.replace("要", "", 1)
        if text != bare:
            if not text.endswith("了") and not (_stative(sense, pos) or pos in {"i-adj", "na-adj"}):
                text += "了"
            return text + "。"
    if bare.startswith(("当时", "昨天", "已经")):
        return zh if zh.endswith("。") else bare + "。"
    return "当时" + bare + "。"


def _neg_contrast(zh, sense):
    bare = _bare(zh)
    if bare.startswith(("并不是", "不是", "没有", "并不")):
        return zh if zh.endswith("。") else bare + "。"
    if sense and sense in bare and not sense.startswith(("不", "没")):
        return bare.replace(sense, "不" + sense, 1) + "。"
    return "并不是" + bare + "。"


def _drop_same_line(word, pack):
    """Dictionary and polite Chinese may match. Past and negative must not.

    The row stays. Only the Chinese is adjusted when a past or negative line
    was still saying the same thing as the polite line.
    """
    aff = ""
    for item in pack.get("items") or []:
        sample = item.get("sample")
        if item.get("kind") in {"masu", "polite"} and sample and sample.get("zh"):
            aff = sample["zh"]
            break
    if not aff:
        return
    sense = sense_of(word.get("gloss") or "")
    pos = word.get("pos") or ""
    for item in pack.get("items") or []:
        sample = item.get("sample")
        if not sample or _bare(sample.get("zh") or "") != _bare(aff):
            continue
        if item.get("kind") in {"ta", "past"}:
            sample["zh"] = _past_contrast(sample.get("zh") or "", sense, pos)
        elif item.get("kind") == "nai":
            sample["zh"] = _neg_contrast(sample.get("zh") or "", sense)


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
