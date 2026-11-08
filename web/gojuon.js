/* Readings for text the page used to escape, plus the gojuon chart.
   Chart mora: は ha, へ he, を o. Isolated particles in sentences stay wa / e / o. */
(function (root) {
  const MONO = {
    あ: "a", い: "i", う: "u", え: "e", お: "o",
    か: "ka", き: "ki", く: "ku", け: "ke", こ: "ko",
    さ: "sa", し: "shi", す: "su", せ: "se", そ: "so",
    た: "ta", ち: "chi", つ: "tsu", て: "te", と: "to",
    な: "na", に: "ni", ぬ: "nu", ね: "ne", の: "no",
    は: "ha", ひ: "hi", ふ: "fu", へ: "he", ほ: "ho",
    ま: "ma", み: "mi", む: "mu", め: "me", も: "mo",
    や: "ya", ゆ: "yu", よ: "yo",
    ら: "ra", り: "ri", る: "ru", れ: "re", ろ: "ro",
    わ: "wa", を: "o", ん: "n",
    が: "ga", ぎ: "gi", ぐ: "gu", げ: "ge", ご: "go",
    ざ: "za", じ: "ji", ず: "zu", ぜ: "ze", ぞ: "zo",
    だ: "da", ぢ: "ji", づ: "zu", で: "de", ど: "do",
    ば: "ba", び: "bi", ぶ: "bu", べ: "be", ぼ: "bo",
    ぱ: "pa", ぴ: "pi", ぷ: "pu", ぺ: "pe", ぽ: "po",
    ぁ: "a", ぃ: "i", ぅ: "u", ぇ: "e", ぉ: "o",
    ゃ: "ya", ゅ: "yu", ょ: "yo",
    ゔ: "vu",
  };
  const DIGRAPH = {
    きゃ: "kya", きゅ: "kyu", きょ: "kyo",
    しゃ: "sha", しゅ: "shu", しょ: "sho",
    ちゃ: "cha", ちゅ: "chu", ちょ: "cho",
    にゃ: "nya", にゅ: "nyu", にょ: "nyo",
    ひゃ: "hya", ひゅ: "hyu", ひょ: "hyo",
    みゃ: "mya", みゅ: "myu", みょ: "myo",
    りゃ: "rya", りゅ: "ryu", りょ: "ryo",
    ぎゃ: "gya", ぎゅ: "gyu", ぎょ: "gyo",
    じゃ: "ja", じゅ: "ju", じょ: "jo",
    びゃ: "bya", びゅ: "byu", びょ: "byo",
    ぴゃ: "pya", ぴゅ: "pyu", ぴょ: "pyo",
    ぢゃ: "ja", ぢゅ: "ju", ぢょ: "jo",
    ふぁ: "fa", ふぃ: "fi", ふぇ: "fe", ふぉ: "fo", ふゅ: "fyu",
    てぃ: "ti", とぅ: "tu", てゅ: "tyu",
    でぃ: "di", どぅ: "du", でゅ: "dyu",
    うぃ: "wi", うぇ: "we", うぉ: "wo",
    ゔぁ: "va", ゔぃ: "vi", ゔぇ: "ve", ゔぉ: "vo",
    ちぇ: "che", しぇ: "she", じぇ: "je",
    つぁ: "tsa", つぃ: "tsi", つぇ: "tse", つぉ: "tso",
    くぁ: "kwa", ぐぁ: "gwa",
    すぃ: "si", ずぃ: "zi",
    いぇ: "ye",
  };
  const PUNCT = new Set("、。？！?!…・「」『』（）()　 ".split(""));
  const SMALL_YOON = new Set("ゃゅょぁぃぅぇぉゎャュョァィゥェォヮ".split(""));
  const PARTICLE = {
    は: { r: "わ", roma: "wa" },
    へ: { r: "え", roma: "e" },
    を: { r: "お", roma: "o" },
  };
  const SPOKEN_RUN = {
    これは: { kana: "これは", roma: "korewa" },
    それは: { kana: "それは", roma: "sorewa" },
    あれは: { kana: "あれは", roma: "arewa" },
    それでは: { kana: "それでは", roma: "soredewa" },
  };
  const EXTRA = {
    穿く: { kana: "はく", roma: "haku" },
    憎い: { kana: "にくい", roma: "nikui" },
    お冷: { kana: "おひや", roma: "ohiya" },
    お盆: { kana: "おぼん", roma: "obon" },
    お祖母さん: { kana: "おばあさん", roma: "obaasan" },
    生みの親: { kana: "うみのおや", roma: "uminooya" },
    または: { kana: "または", roma: "matawa" },
  };

  function kataToHira(text) {
    return [...(text || "")].map((ch) => {
      const code = ch.codePointAt(0);
      if (code >= 0x30A1 && code <= 0x30F6) return String.fromCodePoint(code - 0x60);
      if (ch === "ヴ") return "ゔ";
      return ch;
    }).join("");
  }

  function hiraToKata(text) {
    return [...(text || "")].map((ch) => {
      const code = ch.codePointAt(0);
      if (code >= 0x3041 && code <= 0x3096) return String.fromCodePoint(code + 0x60);
      if (ch === "ゔ") return "ヴ";
      return ch;
    }).join("");
  }

  function isKanaChar(ch) {
    if (!ch) return false;
    const code = ch.codePointAt(0);
    return (code >= 0x3041 && code <= 0x3096) || (code >= 0x30A1 && code <= 0x30F6) || ch === "ー" || ch === "ゔ" || ch === "ヴ";
  }

  function isKanji(ch) {
    if (!ch) return false;
    if ("々〆ヶヵ".includes(ch)) return true;
    const code = ch.codePointAt(0);
    return code >= 0x4E00 && code <= 0x9FFF;
  }

  function hasKana(text) {
    return [...(text || "")].some(isKanaChar);
  }

  function hasKanji(text) {
    return [...(text || "")].some(isKanji);
  }

  function hasKatakana(text) {
    return [...(text || "")].some((ch) => {
      const code = ch.codePointAt(0);
      return (code >= 0x30A1 && code <= 0x30F6) || ch === "ヴ";
    });
  }

  function kanaOnly(segment) {
    const text = segment && segment.t || "";
    return !!text && [...text].every(isKanaChar);
  }

  function romaji(hira) {
    const text = kataToHira(hira || "");
    const out = [];
    let index = 0;
    while (index < [...text].length) {
      const chars = [...text];
      const ch = chars[index];
      if (PUNCT.has(ch)) {
        out.push(ch);
        index += 1;
        continue;
      }
      if (ch === "っ") {
        const rest = romaji(chars.slice(index + 1).join(""));
        if (rest == null) return null;
        if (rest === "") {
          out.push("'");
          break;
        }
        const doubled = doubleConsonant(rest);
        if (doubled == null) return null;
        out.push(doubled);
        break;
      }
      if (ch === "ー") {
        const vowel = lastVowel(out.join(""));
        if (!vowel) return null;
        out.push(vowel);
        index += 1;
        continue;
      }
      const pair = chars.slice(index, index + 2).join("");
      let mora = null;
      let step = 1;
      if (DIGRAPH[pair]) {
        mora = DIGRAPH[pair];
        step = 2;
      } else if (MONO[ch]) {
        mora = MONO[ch];
      } else {
        return null;
      }
      if (out.length && out[out.length - 1] === "n" && "aiueoy".includes(mora[0])) out[out.length - 1] = "n'";
      out.push(mora);
      index += step;
    }
    return out.join("");
  }

  function doubleConsonant(roma) {
    const chars = [...roma];
    for (let index = 0; index < chars.length; index += 1) {
      if (/[A-Za-z]/.test(chars[index])) {
        return chars.slice(0, index).join("") + chars[index] + chars.slice(index).join("");
      }
    }
    return null;
  }

  function lastVowel(roma) {
    const chars = [...roma];
    for (let index = chars.length - 1; index >= 0; index -= 1) {
      if ("aiueo".includes(chars[index])) return chars[index];
    }
    return "";
  }

  function spokenKana(surface, hira, roma) {
    if (roma && roma.endsWith("wa") && hira.endsWith("は") && (surface || "").endsWith("は")) {
      return hira.slice(0, -1) + "わ";
    }
    return hira;
  }

  function wordSeg(surface, entry) {
    const kana = entry.kana || "";
    const hira = kataToHira(kana);
    const preferred = entry.roma || "";
    const spoken = spokenKana(surface, hira, preferred);
    const seg = { t: surface };
    if (spoken && spoken !== kataToHira(surface)) seg.r = spoken;
    const piece = preferred || romaji(spoken || hira) || "";
    if (piece) seg.roma = piece;
    return seg;
  }

  function kanaRunSegment(run, lexicon) {
    if (PARTICLE[run]) return { t: run, r: PARTICLE[run].r, roma: PARTICLE[run].roma, particle: true };
    const entry = lexicon && lexicon.get(run);
    if (entry) return wordSeg(run, entry);
    if (SPOKEN_RUN[run]) return wordSeg(run, SPOKEN_RUN[run]);
    return wordSeg(run, { kana: kataToHira(run), roma: "" });
  }

  function longestKanji(chars, index, lexicon) {
    if (!lexicon || !isKanji(chars[index])) return null;
    const max = Math.min(chars.length, index + 12);
    for (let end = max; end >= index + 2; end -= 1) {
      const surface = chars.slice(index, end).join("");
      const entry = lexicon.get(surface);
      if (!entry) continue;
      const next = chars[end];
      if (hasKana(surface) || (next && isKanaChar(next))) return { surface, entry };
    }
    return null;
  }

  function annotate(text, lexicon) {
    const chars = [...(text || "")];
    const segments = [];
    const pushPlain = (ch) => {
      const prev = segments[segments.length - 1];
      if (prev && prev.plain) prev.t += ch;
      else segments.push({ t: ch, plain: true });
    };
    let index = 0;
    while (index < chars.length) {
      if (isKanaChar(chars[index])) {
        let end = index + 1;
        while (end < chars.length && isKanaChar(chars[end])) end += 1;
        segments.push(kanaRunSegment(chars.slice(index, end).join(""), lexicon));
        index = end;
        continue;
      }
      const match = longestKanji(chars, index, lexicon);
      if (match) {
        segments.push(wordSeg(match.surface, match.entry));
        index += [...match.surface].length;
        continue;
      }
      pushPlain(chars[index]);
      index += 1;
    }
    return segments.map((segment) => {
      const copy = { ...segment };
      delete copy.plain;
      return copy;
    });
  }

  function geminateHead(segment) {
    if (!segment || ["は", "へ", "を"].includes(segment.t)) return false;
    const head = [...spokenOf(segment)][0] || "";
    return !!head && !"あいうえおんっ".includes(head);
  }

  function bridgeSokuon(segments) {
    const out = [];
    let index = 0;
    while (index < segments.length) {
      const segment = { ...(segments[index] || { t: "" }) };
      const next = segments[index + 1];
      if (segment.t === "っ" && !segment.r && !segment.roma && next && next.t) {
        const merged = { t: "っ" + next.t, recovered: true };
        if (next.r) merged.r = "っ" + next.r;
        out.push(merged);
        index += 2;
        continue;
      }
      // やっ + て was ya' beside te. The doubled consonant belongs on one run: yatte.
      // Do not mark it recovered: that would also swallow the particle before it.
      if (
        spokenOf(segment).endsWith("っ")
        && next
        && kanaOnly(segment)
        && kanaOnly(next)
        && geminateHead(next)
      ) {
        const text = (segment.t || "") + (next.t || "");
        const merged = { t: text };
        const spoken = romaji(text);
        if (spoken) merged.roma = spoken;
        out.push(merged);
        index += 2;
        continue;
      }
      out.push(segment);
      index += 1;
    }
    return out;
  }

  function expandPlain(segments, lexicon) {
    const out = [];
    for (const segment of segments) {
      if (segment.roma || segment.r || !segment.t) {
        out.push(segment);
        continue;
      }
      const pieces = annotate(segment.t, lexicon);
      if (pieces.length === 1 && pieces[0].t === segment.t && !pieces[0].roma && !pieces[0].r) {
        out.push(segment);
        continue;
      }
      for (const piece of pieces) {
        const copy = { ...piece };
        if (!copy.particle && kanaOnly(copy)) copy.recovered = true;
        out.push(copy);
      }
    }
    return out;
  }

  function peelSmall(segments) {
    const out = [];
    for (const segment of segments) {
      let current = segment;
      const prev = out[out.length - 1];
      if (prev && kanaOnly(prev) && !prev.particle && !current.particle && !current.roma && !current.r && startsYoon(current.t)) {
        const chars = [...current.t];
        let count = 0;
        while (count < chars.length && SMALL_YOON.has(chars[count])) count += 1;
        if (count) {
          prev.t += chars.slice(0, count).join("");
          delete prev.r;
          delete prev.roma;
          prev.recovered = true;
          const rest = chars.slice(count).join("");
          if (!rest) continue;
          current = { t: rest, recovered: true };
        }
      }
      out.push(current);
    }
    return out;
  }

  function startsYoon(text) {
    return !!(text && SMALL_YOON.has([...text][0]));
  }

  function canMerge(prev, segment) {
    if (!prev || prev.particle || segment.particle) return false;
    if (!kanaOnly(prev) || !kanaOnly(segment)) return false;
    return !!(prev.recovered || segment.recovered || startsYoon(segment.t));
  }

  function mergeRecovered(segments) {
    const out = [];
    for (const segment of segments) {
      const prev = out[out.length - 1];
      if (canMerge(prev, segment)) {
        prev.t += segment.t;
        delete prev.r;
        delete prev.roma;
        prev.recovered = true;
        continue;
      }
      out.push(segment);
    }
    return out;
  }

  function spokenOf(segment) {
    if (segment.r) return kataToHira(segment.r);
    if (hasKanji(segment.t || "")) return "";
    return kataToHira(segment.t || "");
  }

  function reconcile(segments, lexicon) {
    if (!lexicon) return segments;
    const out = [];
    let index = 0;
    while (index < segments.length) {
      let best = null;
      let acc = "";
      for (let end = index; end < Math.min(segments.length, index + 8); end += 1) {
        acc += segments[end].t || "";
        if ([...acc].length > 16) break;
        const entry = lexicon.get(acc);
        if (!entry || !hasKana(acc) || end === index) continue;
        const spoken = segments.slice(index, end + 1).map(spokenOf).join("");
        if (kataToHira(spoken) === kataToHira(entry.kana)) continue;
        best = { end, entry, surface: acc };
      }
      if (best) {
        out.push(wordSeg(best.surface, best.entry));
        index = best.end + 1;
        continue;
      }
      out.push(segments[index]);
      index += 1;
    }
    return out;
  }

  function fillTiers(segment) {
    const text = segment.t || "";
    if (!segment.r && hasKatakana(text) && !hasKanji(text)) {
      const hira = kataToHira(text);
      if (hira && hira !== text) segment.r = hira;
    }
    if (!segment.roma) {
      const source = segment.r || (hasKanji(text) ? "" : kataToHira(text));
      if (source) {
        const piece = romaji(source);
        if (piece && /[A-Za-z']/.test(piece)) segment.roma = piece;
      }
    }
    delete segment.recovered;
    delete segment.particle;
    delete segment.plain;
    return segment;
  }

  function prepare(segments, lexicon) {
    const bridged = bridgeSokuon(segments || []);
    const expanded = expandPlain(bridged, lexicon || new Map());
    const peeled = peelSmall(expanded);
    const merged = mergeRecovered(peeled);
    const reconciled = reconcile(merged, lexicon || new Map());
    return reconciled.map((segment) => fillTiers({ ...segment }));
  }

  function buildLexicon(words) {
    const readings = new Map();
    const romas = new Map();
    const add = (surface, kana, roma) => {
      if (!surface || !kana) return;
      if (!readings.has(surface)) readings.set(surface, new Set());
      readings.get(surface).add(kana);
      if (!romas.has(surface)) romas.set(surface, new Set());
      if (roma) romas.get(surface).add(roma);
    };
    for (const word of words || []) {
      add(word.word, word.kana, word.romaji);
      for (const alt of word.kanjiAlt || []) add(alt, word.kana, word.romaji);
    }
    const lexicon = new Map();
    for (const [surface, set] of readings) {
      if (set.size !== 1) continue;
      const kana = [...set][0];
      const romaSet = romas.get(surface) || new Set();
      lexicon.set(surface, { kana, roma: romaSet.size === 1 ? [...romaSet][0] : "" });
    }
    for (const [surface, entry] of Object.entries(EXTRA)) lexicon.set(surface, entry);
    return lexicon;
  }

  function withPrefer(lexicon, prefer) {
    if (!prefer) return lexicon || new Map();
    const copy = new Map(lexicon || []);
    for (const [surface, kana] of Object.entries(prefer)) {
      if (!surface || !kana) continue;
      const existing = copy.get(surface);
      if (existing && existing.kana === kana) continue;
      copy.set(surface, { kana, roma: "" });
    }
    return copy;
  }

  function cell(hira) {
    if (!hira) return null;
    const roma = romaji(hira);
    if (!roma) throw new Error("gojuon missing romaji for " + hira);
    return { hira, kata: hiraToKata(hira), roma, speak: hira };
  }

  function row(label, cells) {
    return { label, cells: cells.map(cell) };
  }

  const sections = [
    {
      id: "seion",
      title: "清音",
      cols: 5,
      lead: "现代日语的假名表。画斜线的格子是这个位置没有音。",
      rows: [
        row("あ", ["あ", "い", "う", "え", "お"]),
        row("か", ["か", "き", "く", "け", "こ"]),
        row("さ", ["さ", "し", "す", "せ", "そ"]),
        row("た", ["た", "ち", "つ", "て", "と"]),
        row("な", ["な", "に", "ぬ", "ね", "の"]),
        row("は", ["は", "ひ", "ふ", "へ", "ほ"]),
        row("ま", ["ま", "み", "む", "め", "も"]),
        row("や", ["や", null, "ゆ", null, "よ"]),
        row("ら", ["ら", "り", "る", "れ", "ろ"]),
        row("わ", ["わ", null, null, null, "を"]),
        row("ん", ["ん", null, null, null, null]),
      ],
    },
    {
      id: "daku",
      title: "浊音",
      cols: 5,
      lead: "清音里四行加上浊点，一共二十个。",
      rows: [
        row("が", ["が", "ぎ", "ぐ", "げ", "ご"]),
        row("ざ", ["ざ", "じ", "ず", "ぜ", "ぞ"]),
        row("だ", ["だ", "ぢ", "づ", "で", "ど"]),
        row("ば", ["ば", "び", "ぶ", "べ", "ぼ"]),
      ],
    },
    {
      id: "handaku",
      title: "半浊音",
      cols: 5,
      lead: "半浊音五个。",
      rows: [row("ぱ", ["ぱ", "ぴ", "ぷ", "ぺ", "ぽ"])],
    },
    {
      id: "yoon",
      title: "拗音",
      cols: 3,
      lead: "い段后面加小的や、ゆ、よ。外来语里还有ファ、ティ这类，这里不列。",
      rows: [
        row("き", ["きゃ", "きゅ", "きょ"]),
        row("し", ["しゃ", "しゅ", "しょ"]),
        row("ち", ["ちゃ", "ちゅ", "ちょ"]),
        row("に", ["にゃ", "にゅ", "にょ"]),
        row("ひ", ["ひゃ", "ひゅ", "ひょ"]),
        row("み", ["みゃ", "みゅ", "みょ"]),
        row("り", ["りゃ", "りゅ", "りょ"]),
        row("ぎ", ["ぎゃ", "ぎゅ", "ぎょ"]),
        row("じ", ["じゃ", "じゅ", "じょ"]),
        row("び", ["びゃ", "びゅ", "びょ"]),
        row("ぴ", ["ぴゃ", "ぴゅ", "ぴょ"]),
      ],
    },
  ];

  const intro = "每一格从左到右写在同一行：罗马字、平假名、片假名。旁边的小喇叭慢读这一格的假名，语速 0.6。读的是假名，不是人工录音。单个假名有的浏览器会读得很短、发不清，这是语音引擎的限制。窄屏幕一行排不下时，整行往下排，三个字仍横着写，不改成上下三层。";
  const notes = [
    "や行只有や、ゆ、よ，わ行只有わ和を，ん单独一格。不要把空格读成任何一个音。",
    "小写的っ停一拍。学校读がっこう，罗马字 gakkou，后面的辅音写两遍。词尾的っ写成撇号，あっ是 a'。长音不并成一个字母：おう是 ou，おお是 oo，えい是 ei。片假名的ー重复前面的元音，コーヒー中间的平假名是こーひー，罗马字是 koohii。",
    "句子里单独的助词は，读音标在词的上方，中间写わ，罗马字 wa。助词へ中间写え，罗马字 e。助词を一般是 o。五十音格子不跟着助词改，三个字仍从左到右：ha 那一格不是 wa，he 那一格不是 e。不要把助词读法和格子读法当成同一个。罗马字不是英语读音，这里也不用汉字注音。",
  ];

  function escapeHtml(text) {
    return String(text ?? "").replace(/[&<>"']/g, (ch) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    }[ch]));
  }

  const SPEAKER = `<svg class="kana-speaker" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="currentColor" d="M4 9.5v5h3.5L12 18.5v-13L7.5 9.5H4zm10.2 2.5a3.2 3.2 0 0 0-1.7-2.8v5.6a3.2 3.2 0 0 0 1.7-2.8z"/></svg>`;

  function gridHtml(section) {
    const body = section.rows.map((line) => {
      const cells = line.cells.map((item) => {
        if (!item) {
          return `<div class="kana-cell is-blank" role="gridcell" aria-label="${escapeHtml(line.label)}行这个位置没有音"><span>空</span></div>`;
        }
        return `<button type="button" class="kana-cell" role="gridcell" data-speak="${escapeHtml(item.speak)}" aria-label="慢读${escapeHtml(item.hira)}，罗马字 ${escapeHtml(item.roma)}"><span class="kana-line"><span class="kana-roma">${escapeHtml(item.roma)}</span><span class="kana-hira">${escapeHtml(item.hira)}</span><span class="kana-kata">${escapeHtml(item.kata)}</span></span>${SPEAKER}</button>`;
      }).join("");
      return `<div class="kana-row"><span class="kana-label">${escapeHtml(line.label)}</span><div class="kana-cells">${cells}</div></div>`;
    }).join("");
    const cols = section.cols === 3 ? " cols-3" : "";
    return `<div class="kana-chart${cols}" role="grid" aria-label="${escapeHtml(section.title)}">${body}</div>`;
  }

  root.SeikatsuKana = {
    romaji,
    kataToHira,
    hiraToKata,
    annotate,
    prepare,
    buildLexicon,
    withPrefer,
    sections,
    intro,
    notes,
    gridHtml,
    PARTICLE,
  };
})(typeof globalThis !== "undefined" ? globalThis : window);
