# 生活日语

给中文使用者的本地日语口语词表。目标是听和说，不是考试英语。

打开之后默认按使用频率从高到低学习。每张卡片有汉字（如果有）、假名、中文意思、一句能看出用法的例句，以及单词和例句的日语朗读。意思接近或容易搞混的词放在对比组里，可以一起看。

## 两三千和七八千在这里指什么

这是**同一份频率排名上的两个截止点**，扩展表包含核心表，不是另外一份补集。

| 名称 | 在本项目里的意思 |
| --- | --- |
| 生活核心 | 排名第 1 到第 3000 |
| 生活扩展 | 排名第 1 到第 8000，已经包含上面那 3000 |

卡片上的「频率 #」就是这个名次。少数对比组里的词如果真实排名在 8000 名之后，也会留下来，并标成「对比组」，名次不变。不会为了凑整数去编造词头。

默认隐藏「英语读音」的外来语（コーヒー、メニュー、テレビ、ホット 这一类）。已经会的英语读音不必占学习时间。パン（葡萄牙语）、アルバイト（德语）这种外来语不会被这层滤掉。汉语词的意思常常能从汉字猜到，卡片把读音放在要练的位置上。

## 在自己的电脑上打开

把整个文件夹复制走即可。不需要 API key，也不需要安装数据库。词表在 `web/data/vocab.json`。进度写在浏览器的 localStorage 里，键名是 `seikatsu-jp-progress-v1`。

```text
.
├── README.md
├── serve.py
├── web/
│   ├── index.html
│   ├── app.css
│   ├── app.js
│   └── data/
│       └── vocab.json
└── pipeline/
    ├── build_vocab.py
    ├── requirements.txt
    ├── overrides.json
    ├── curated_groups.json
    └── glosses/
```

在文件夹根目录：

```bash
python3 serve.py
```

浏览器打开 http://127.0.0.1:8741

也可以：

```bash
cd web
python3 -m http.server 8741
```

请用上面的地址打开。直接双击 `index.html` 时，浏览器会拦住 `vocab.json`，页面会提示读不到词表。

朗读用浏览器自带的 Web Speech API（`ja-JP`），不连付费语音接口。普通朗读是语速 1。慢读仍是同一句连续读出来，语速 0.6，大约比普通朗读长三分之二，不是加静音，也不是把词拆开逐字读。系统里如果没有日语语音，页面会提示；Chrome 或 Edge 装了日语语音之后更准确。单词按假名读，避免汉字被读错。例句按原文读。

词头、例句和对比组默认在每个词的正上方标读音。罗马字固定在上层，平假名固定在下层；没有平假名的词也留着这一层，罗马字不会掉下来。正文在同一条基线上。假名和片假名的下层是空的。罗马字一个假名一个音：おう、おお、えい保持 ou、oo、ei；长音符号重复元音；促音把下一个辅音写两遍；拨音是 n，在元音或 y 前写成 n'。助词は、へ、を读 wa、e、o。こんにちは、こんばんは、では、または这类说法里的は也读 wa。读音在本地生成。「显示读音」可以关掉。「遮住读音」先盖住学习卡上的读音。进度键仍是 `seikatsu-jp-progress-v1`。检验队列在 `seikatsu-jp-quiz-v1`，不改写原来的认识了 / 学习中 / 以后。

检验页改编自 [Lexiday 托福词站](https://github.com/guiyu2333/lexiday-toefl)（`dab0445`）的学习环：先认识，再穿插回想；听音题先不显示文字；独立答错约 10 分钟后再到期，并在当前这一组里重试，重试不计独立通过。连续独立答对的间隔是 1、2、4、7、16、30 天。不到 12 小时不升阶段。辅助和跳过不改时间。下次时间只写在反馈上，没有到点提醒。到期复习优先。题型改成日语听辨和中文词义，没有搬用英语拼写填空、词频分层估分或英语词族。慢读仍是语速 0.6。

## 频率怎么算的

1. 词面和概率来自 [wordfreq](https://github.com/rspeer/wordfreq) 3.1.1 的日语大词表（Robyn Speer，数据 CC BY-SA 4.0）。它把五个来源做了「花样滑冰」平均：每个词去掉最高和最低的来源频率，剩下的再平均，然后重新缩放。
2. 五个来源是：Wikipedia（CC BY-SA）、OPUS OpenSubtitles 2018、网页文本、Twitter 的词频统计（不收录推文原文）、Reddit。所以这不是纯口语语料，但字幕和社交文本把日常说法托上来了，比只看百科更接近要说的话。
3. 用 MeCab + IPAdic 把词面归成词典形（原形）和读音。同一个词典形的概率加总。孤立出现时 MeCab 会归错的高频词（する、いる、くる、たい、てる 等）在 `pipeline/build_vocab.py` 的 `SURFACE_FIX` 里改到了对应的 JMdict 词条。活用形先还原成词典形读音，再合并，避免「し」被当成「市」。
4. 只保留 JMdict 标为常见的词条。排名本身是频率，不是 JMdict 的优先级标签。
5. 语种（和语 / 汉语音读 / 外来语 / 混种语）用 KANJIDIC2 的音读、训读来切分。熟字训和不规则词在 `FORCE_GOSHU`。英语读音的外来语用 JMdict 的 `languageSource`，再加一层辅音骨架对照（テレビ、ゲーム 这类常不写来源语言）。
6. 中文释义、例句、对比组说明是为本项目写的，不是从有版权的词典抄来的。用法容易混的词（冷たい / 寒い、熱い / 暑い 等）有单独的例句。

没有采用、也不能再分发的材料：BCCWJ 短单位表（研究可用，禁止再分发）、松下词汇表（再分发条件不清楚）。CEFR-J 是英语词表，和日语无关。OpenSubtitles 的现成词表切分是词干，不能直接当词头，所以只作为 wordfreq 内部的一个来源，不把那份词表放进仓库。

## 许可

派生词表（`web/data/vocab.json`）和本项目写的中文释义、例句，以 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 发布。

使用时请同时保留这些归属：

- wordfreq，Robyn Speer，CC BY-SA 4.0
- JMdict 与 KANJIDIC2，EDRDG，CC BY-SA 4.0。简化 JSON 来自 jmdict-simplified 3.6.2+20261102210542（2026-11-02）
- OpenSubtitles 2018（wordfreq 的来源之一）

页面里的「数据说明」有同样的一段话。

## 重新生成词表

运行应用不需要这一步。只有要改排名或释义时才重建。

```bash
sudo apt-get install -y mecab libmecab-dev mecab-ipadic-utf8
python3 -m pip install -r pipeline/requirements.txt
python3 pipeline/build_vocab.py
```

脚本会读取本机缓存或 `/tmp/jpbuild/` 里的 JMdict、KANJIDIC2；没有的话按脚本里的固定链接下载。中文释义在 `pipeline/overrides.json` 和 `pipeline/glosses/*.jsonl`。缺释义时脚本不会写出 `vocab.json`。
