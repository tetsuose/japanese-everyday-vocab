const PROGRESS_KEY = "seikatsu-jp-progress-v1";
const SETTINGS_KEY = "seikatsu-jp-settings-v1";

const state = {
  data: null,
  view: "study",
  list: "core",
  q: "",
  goshu: "",
  loan: "hide",
  status: "",
  drill: false,
  showReading: true,
  revealed: false,
  index: 0,
  listPage: 1,
  listScroll: false,
  groupId: null,
  error: "",
  markLockUntil: 0,
  forms: {},
  compare: null,
};

const $ = (id) => document.getElementById(id);
const app = $("app");

function loadProgress() {
  try {
    return JSON.parse(localStorage.getItem(PROGRESS_KEY) || "{}");
  } catch {
    return {};
  }
}

function saveProgress(progress) {
  localStorage.setItem(PROGRESS_KEY, JSON.stringify(progress));
}

function loadSettings() {
  try {
    return JSON.parse(localStorage.getItem(SETTINGS_KEY) || "{}");
  } catch {
    return {};
  }
}

function saveSettings() {
  localStorage.setItem(SETTINGS_KEY, JSON.stringify({
    view: state.view,
    list: state.list,
    goshu: state.goshu,
    loan: state.loan,
    status: state.status,
    drill: state.drill,
    showReading: state.showReading,
    groupId: state.groupId,
    index: state.index,
  }));
}

function wordById(id) {
  return state.data.byId.get(id);
}

function inList(word) {
  if (state.list === "core") return word.rank <= state.data.meta.coreSize;
  return word.rank <= state.data.meta.extendedSize || (word.groups && word.groups.length);
}

function matchesQuery(word, q) {
  if (!q) return true;
  const pack = state.forms && state.forms[word.id];
  const forms = pack ? (pack.items || []).flatMap((item) => [item.surface, item.kana, item.romaji]) : [];
  const blob = [
    word.word, word.kana, word.romaji, word.gloss, word.glossEn,
    word.example && word.example.ja, word.example && word.example.romaji,
    ...(word.kanaAlt || []), ...(word.kanaAltRomaji || []), ...(word.kanjiAlt || []),
    ...forms,
  ].join(" ").toLowerCase();
  return blob.includes(q);
}

function groupMembers(group) {
  if (!group) return [];
  if (group.phrases && group.phrases.length >= 2) return group.phrases;
  const words = (group.wordIds || []).map(wordById).filter(Boolean);
  const extra = group.supplements || [];
  if (!extra.length) return words;
  const deck = [];
  const pending = extra.slice();
  for (const word of words) {
    deck.push(word);
    for (let index = pending.length - 1; index >= 0; index -= 1) {
      if (pending[index].after === word.id) deck.push(pending.splice(index, 1)[0]);
    }
  }
  return deck.concat(pending);
}

function activeDeck() {
  if (!state.data) return [];
  if (state.view === "groups" && state.groupId) {
    return groupMembers(state.data.groupById.get(state.groupId));
  }
  return filtered();
}

function studyDeck() {
  const progress = loadProgress();
  return state.data.words.filter((word) => {
    if (!inList(word)) return false;
    if (state.goshu && word.goshu !== state.goshu) return false;
    if (state.loan === "hide" && word.englishLoan) return false;
    if (state.status === "none" && progress[word.id]) return false;
    if (state.status && state.status !== "none" && progress[word.id] !== state.status) return false;
    return true;
  }).sort((a, b) => a.rank - b.rank);
}

function filtered() {
  const progress = loadProgress();
  const q = state.q.trim().toLowerCase();
  let rows = state.data.words.filter((word) => {
    if (!inList(word)) return false;
    if (state.goshu && word.goshu !== state.goshu) return false;
    if (state.loan === "hide" && word.englishLoan) return false;
    if (state.status === "none" && progress[word.id]) return false;
    if (state.status && state.status !== "none" && progress[word.id] !== state.status) return false;
    return matchesQuery(word, q);
  });
  rows.sort((a, b) => {
    const tier = matchTier(a, q) - matchTier(b, q);
    if (tier) return tier;
    if (state.loan === "last" && a.englishLoan !== b.englishLoan) return a.englishLoan ? 1 : -1;
    return a.rank - b.rank;
  });
  return rows;
}

function matchTier(word, q) {
  if (!q) return 1;
  const pack = state.forms && state.forms[word.id];
  const forms = pack ? (pack.items || []).flatMap((item) => [item.surface, item.kana, item.romaji]) : [];
  const fields = [word.word, word.kana, word.romaji, ...(word.kanaAlt || []), ...(word.kanjiAlt || []), ...forms]
    .map((value) => String(value).toLowerCase());
  if (fields.some((value) => value === q)) return 0;
  if (fields.some((value) => value.includes(q)) || String(word.gloss || "").toLowerCase().includes(q)) return 1;
  return 2;
}

function membership(word) {
  if (word.rank <= state.data.meta.coreSize) return "生活核心";
  if (word.rank <= 8000) return "生活扩展";
  return "对比组";
}

function esc(text) {
  return String(text ?? "").replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[ch]));
}

const speechSession = { token: 0, timers: [] };

function clearSpeechTimers() {
  for (const id of speechSession.timers) window.clearTimeout(id);
  speechSession.timers = [];
}

function showSpeechNote(voice) {
  const note = $("speech-note");
  if (!note) return;
  if (voice) {
    note.hidden = true;
    return;
  }
  note.hidden = false;
  note.textContent = "没有找到 ja-JP 语音，仍会尝试朗读。系统里安装日语语音后，读音会更准。";
}

function speak(text, rate) {
  const note = $("speech-note");
  const synth = window.speechSynthesis;
  if (!text || !synth) {
    if (note) {
      note.hidden = false;
      note.textContent = "这台浏览器没有语音合成。换 Chrome 或 Edge，并安装日语语音。";
    }
    return;
  }
  const token = ++speechSession.token;
  clearSpeechTimers();
  const interrupted = Boolean(synth.speaking || synth.pending);
  // cancel() in the same turn as speak() makes Chrome drop the new rate.
  if (interrupted) synth.cancel();
  const utter = new SpeechSynthesisUtterance(text);
  const voice = SeikatsuSpeech.prepareUtterance(utter, rate, synth.getVoices());
  showSpeechNote(voice);
  const timer = window.setTimeout(() => {
    if (token !== speechSession.token) return;
    synth.speak(utter);
  }, interrupted ? 50 : 0);
  speechSession.timers.push(timer);
}

function renderCounts(rows) {
  const progress = loadProgress();
  let known = 0;
  let learning = 0;
  let later = 0;
  for (const word of state.data.words) {
    const status = progress[word.id];
    if (status === "known") known += 1;
    else if (status === "learning") learning += 1;
    else if (status === "later") later += 1;
  }
  const listName = state.list === "core" ? "生活核心" : "生活扩展";
  $("counts").textContent = `${listName}当前 ${rows.length} 词 · 认识了 ${known} · 生词本 ${learning} · 以后 ${later}`;
}

function readingVisible(scope) {
  if (scope !== "list" && state.drill && !state.revealed) return false;
  return state.showReading;
}

function yomiHtml(segments, visible, prefer) {
  const lexicon = SeikatsuKana.withPrefer(state.lexicon, prefer);
  const prepared = SeikatsuKana.prepare(Array.isArray(segments) ? segments : [], lexicon);
  if (!prepared.length) return "";
  return prepared.map((segment) => {
    const base = esc(segment.t);
    if (!segment.roma && !segment.r) return `<span class="plain">${base}</span>`;
    if (!visible) return `<span class="yomi bare"><span class="base">${base}</span></span>`;
    return `<span class="yomi"><span class="roma">${segment.roma ? esc(segment.roma) : ""}</span><span class="kana">${segment.r ? esc(segment.r) : ""}</span><span class="base">${base}</span></span>`;
  }).join("");
}

function mixedHtml(text, visible) {
  if (!text) return "";
  return yomiHtml([{ t: String(text) }], visible);
}

function readingHtml(word) {
  if (state.drill && !state.revealed) {
    return `<p class="reading"><span class="mask">读音</span> <button type="button" class="btn" data-reveal>看读音</button></p>`;
  }
  if (!readingVisible("card") || !(word.kanaAlt || []).length) return "";
  const alts = (word.kanaAlt || []).map((kana, index) => {
    const roma = (word.kanaAltRomaji || [])[index];
    return yomiHtml([{ t: kana, roma }], true);
  });
  return `<p class="reading"><small>也说 ${alts.join(" / ")}</small></p>`;
}

const SPEAKER_ICON = `<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="currentColor" d="M4 9.5v5h3.5L12 18.5v-13L7.5 9.5H4zm10.2 2.5a3.2 3.2 0 0 0-1.7-2.8v5.6a3.2 3.2 0 0 0 1.7-2.8z"/></svg>`;

function speakerButton(word, kind) {
  const sentence = word.example && word.example.ja;
  const spoken = kind === "sentence"
    ? ((word.example && (word.example.speak || word.example.ja)) || "")
    : (word.speak || word.kana || word.word || "");
  const label = kind === "sentence" ? `慢读例句：${sentence || ""}` : `慢读单词：${word.word}`;
  if (word.phrase) {
    return `<button type="button" class="speaker" data-speak="${esc(spoken)}" aria-label="${esc(label)}" title="${esc(label)}">${SPEAKER_ICON}</button>`;
  }
  return `<button type="button" class="speaker" data-say="${kind}" data-word="${esc(word.id)}" aria-label="${esc(label)}" title="${esc(label)}">${SPEAKER_ICON}</button>`;
}

function bindSpeakers() {
  app.querySelectorAll("[data-say], [data-speak]").forEach((button) => {
    button.addEventListener("click", (event) => {
      event.stopPropagation();
      if (button.dataset.speak) {
        speak(button.dataset.speak, SeikatsuSpeech.SLOW_RATE);
        if (state.drill) {
          state.revealed = true;
          render();
        }
        return;
      }
      const word = wordById(button.dataset.word);
      if (word) say(word, button.dataset.say);
    });
  });
}

function primaryItem(word) {
  const pack = state.forms && state.forms[word.id];
  if (!pack) return null;
  return (pack.items || []).find((item) => item.primary) || null;
}

function formsHtml(word, visible) {
  if (state.drill && !state.revealed) return "";
  const pack = state.forms && state.forms[word.id];
  if (!pack || (!(pack.items || []).length && !pack.note)) return "";
  const items = (pack.items || []).map((item) => {
    const label = `慢读${item.label}：${item.surface}`;
    const sample = item.sample
      ? `<p class="form-sample"><span class="sentence"><span class="form-word">${yomiHtml(item.sample.ruby, visible)}</span><button type="button" class="speaker" data-speak="${esc(item.sample.speak || "")}" aria-label="${esc(`慢读例句：${item.sample.speak || ""}`)}" title="${esc(`慢读例句：${item.sample.speak || ""}`)}">${SPEAKER_ICON}</button></span><span class="zh">${mixedHtml(item.sample.zh, visible)}</span></p>`
      : "";
    return `<div class="form-item${item.primary ? " is-primary" : ""}">
      <p class="form-label">${esc(item.label)}${item.primary ? " · 开口" : ""}</p>
      <div class="form-line"><span class="form-word">${yomiHtml(item.ruby, visible)}</span><button type="button" class="speaker" data-speak="${esc(item.speak || item.kana)}" aria-label="${esc(label)}" title="${esc(label)}">${SPEAKER_ICON}</button></div>
      <p class="form-usage">${mixedHtml(item.usage || "", visible)}</p>
      ${sample}
      ${item.note ? `<p class="form-note">${mixedHtml(item.note, visible)}</p>` : ""}
    </div>`;
  }).join("");
  const formLead = "开口先看礼貌形。原形留在同一张卡上对照。每种形式都有一句自己的例句：能沿用这张卡的场景就改成这个形式，套不上就按这个词的意思和它要带的对象另写。否定和过去的中文跟礼貌形不同。自然发生的事不接「试试看」。例句填满不等于每句都已改完：从「爆胎」到「窃听」的短「今日、」已经按各词的意思改过。还故意留着的短句是「今天很有精神」，以及「今天不冷」「昨天很冷」。";
  return `<section class="forms">
    <h2>常见形式</h2>
    <p class="form-lead">${mixedHtml(formLead, visible)}</p>
    ${pack.note ? `<p class="form-note">${mixedHtml(pack.note, visible)}</p>` : ""}
    ${items ? `<div class="form-grid">${items}</div>` : ""}
  </section>`;
}

function sayLine(word, visible) {
  if (state.drill && !state.revealed) return "";
  const polite = primaryItem(word);
  if (!polite) return "";
  const label = `慢读礼貌形：${polite.surface}`;
  return `<p class="say-line"><span class="say-label">开口</span><span class="form-word">${yomiHtml(polite.ruby, visible)}</span><button type="button" class="speaker" data-speak="${esc(polite.speak || polite.kana)}" aria-label="${esc(label)}" title="${esc(label)}">${SPEAKER_ICON}</button></p>`;
}

function exampleHtml(word, visible) {
  const polite = primaryItem(word);
  const sample = polite && polite.sample && polite.sample.ruby ? polite.sample : null;
  if (sample) {
    const label = `慢读例句：${sample.speak || ""}`;
    return `<div class="example">
      <p class="ja">${yomiHtml(sample.ruby, visible)}<button type="button" class="speaker" data-speak="${esc(sample.speak || "")}" aria-label="${esc(label)}" title="${esc(label)}">${SPEAKER_ICON}</button></p>
      <p class="zh">${mixedHtml(sample.zh, visible)}</p>
    </div>`;
  }
  const politeLabel = word.plain ? `<p class="form-label">礼貌</p>` : "";
  return `<div class="example">
    ${politeLabel}
    <p class="ja">${word.example.ruby ? yomiHtml(word.example.ruby, visible) : esc(word.example.ja)}${speakerButton(word, "sentence")}</p>
    <p class="zh">${mixedHtml(word.example.zh, visible)}</p>
  </div>`;
}

function plainHtml(word, visible) {
  if (!word.plain) return "";
  const label = `慢读原形：${word.plain.ja || ""}`;
  return `<div class="example">
    <p class="form-label">原形</p>
    <p class="ja">${word.plain.ruby ? yomiHtml(word.plain.ruby, visible) : esc(word.plain.ja)}<button type="button" class="speaker" data-speak="${esc(word.plain.speak || "")}" aria-label="${esc(label)}" title="${esc(label)}">${SPEAKER_ICON}</button></p>
    <p class="zh">${mixedHtml(word.plain.zh, visible)}</p>
  </div>`;
}

function altWriteHtml(word, visible) {
  const alts = word.kanjiAlt || [];
  if (!alts.length) return "";
  const items = alts.map((alt, index) => {
    const body = word.kanjiAltRuby && word.kanjiAltRuby[index] ? yomiHtml(word.kanjiAltRuby[index], visible) : `<span class="plain">${esc(alt)}</span>`;
    return `<span class="alt-write"><span class="alt-label">也写</span><span class="alt-body">${body}</span></span>`;
  }).join("");
  return `<div class="alt-writes">${items}</div>`;
}

function headHtml(word) {
  const kanaOnly = word.word === word.kana && !(word.kanjiAlt || []).length;
  const speaker = speakerButton(word, "word");
  if (state.drill && !state.revealed && kanaOnly) {
    return `<p class="headword"><span class="mask">词</span>${speaker}</p>`;
  }
  const visible = readingVisible("card");
  const body = word.ruby ? yomiHtml(word.ruby, visible) : esc(word.word);
  return `<h2 class="headword">${body}${speaker}</h2>`;
}

function cardNav(pos, rows, where) {
  const atStart = pos <= 0;
  const atEnd = pos < 0 || pos >= rows.length - 1;
  return `<div class="card-nav${where === "top" ? " is-top" : ""}" data-card-nav="${where}">
        <button type="button" class="btn" data-move="-1" ${atStart ? "disabled" : ""}>上一个</button>
        <span>${pos >= 0 ? pos + 1 : "—"} / ${rows.length}</span>
        <button type="button" class="btn" data-move="1" ${atEnd ? "disabled" : ""}>下一个</button>
      </div>`;
}

function cardHtml(word, rows) {
  const progress = loadProgress();
  const status = progress[word.id] || "";
  const related = (word.related || []).map(wordById).filter(Boolean);
  const groups = (word.groups || []).map((id) => state.data.groupById.get(id)).filter(Boolean);
  const pos = rows.findIndex((item) => item.id === word.id);
  const visible = readingVisible("card");
  return `
    <article class="card">
      ${cardNav(pos, rows, "top")}
      <div class="meta-row">
        ${word.phrase
          ? `<span class="tag">对比组</span>${word.posLabel ? `<span class="tag">${esc(word.posLabel)}</span>` : ""}`
          : `<span class="tag">频率 #${word.rank}</span>
        <span class="tag ${word.rank <= state.data.meta.coreSize ? "core" : ""}">${esc(membership(word))}</span>
        <span class="tag">${esc(word.goshu)}</span>
        <span class="tag">${esc(word.posLabel || "")}</span>
        ${word.englishLoan ? `<span class="tag loan">英语读音${word.wasei ? " · 和制" : ""}</span>` : ""}`}
      </div>
      ${altWriteHtml(word, visible)}
      ${headHtml(word)}
      ${sayLine(word, visible)}
      ${readingHtml(word)}
      <p class="gloss">${state.drill && !state.revealed ? "" : esc(word.gloss)}</p>
      ${word.note ? `<p class="note">${word.noteRuby ? yomiHtml(word.noteRuby, visible, { [word.word]: word.kana }) : mixedHtml(word.note, visible)}</p>` : ""}
      ${exampleHtml(word, visible)}
      ${plainHtml(word, visible)}
      ${formsHtml(word, visible)}
      ${related.length ? `<div class="related"><h2>一起记</h2><div class="rel">${related.map((item) => `
        <div class="chip">
          <button type="button" class="chip-word" data-jump="${esc(item.id)}"><b>${item.ruby ? yomiHtml(item.ruby, visible) : esc(item.word)}</b></button>
          ${speakerButton(item, "word")}
          <button type="button" class="chip-gloss" data-jump="${esc(item.id)}"><span>${esc(item.gloss)}</span></button>
        </div>
      `).join("")}</div></div>` : ""}
      ${groups.length ? `<div class="related"><h2>对比组</h2><div class="rel">${groups.map((group) => `
        <button type="button" data-group="${esc(group.id)}"><b>${group.titleRuby ? yomiHtml(group.titleRuby, visible) : esc(group.title)}</b><span>整组一起看</span></button>
      `).join("")}</div></div>` : ""}
      <div class="status-row">
        <button type="button" data-set="known" class="${status === "known" ? "is-on" : ""}">认识了</button>
        <button type="button" data-set="learning" class="${status === "learning" ? "is-on" : ""}">加入生词本</button>
      </div>
      ${cardNav(pos, rows, "bottom")}
    </article>`;
}

function renderStudy() {
  const rows = filtered();
  renderCounts(rows);
  if (!rows.length) {
    app.innerHTML = `<div class="panel empty"><h2>没有符合的词</h2><p>把英语借词改成「显示」，或清空搜索。核心词表大约是频率前 ${state.data.meta.coreSize}。</p></div>`;
    return;
  }
  if (state.index >= rows.length) state.index = 0;
  if (state.index < 0) state.index = 0;
  const word = rows[state.index];
  app.innerHTML = cardHtml(word, rows);
  app.querySelectorAll("[data-reveal]").forEach((button) => {
    button.addEventListener("click", () => {
      state.revealed = true;
      render();
    });
  });
  bindSpeakers();
  app.querySelectorAll("[data-jump]").forEach((button) => {
    button.addEventListener("click", () => jumpTo(button.dataset.jump));
  });
  app.querySelectorAll("[data-group]").forEach((button) => {
    button.addEventListener("click", () => openGroup(button.dataset.group));
  });
  app.querySelectorAll("[data-set]").forEach((button) => {
    button.addEventListener("click", () => markAndAdvance(word.id, button.dataset.set));
  });
  app.querySelectorAll("[data-move]").forEach((button) => {
    button.addEventListener("click", () => move(Number(button.dataset.move)));
  });
}

function say(word, kind) {
  const plan = SeikatsuSpeech.speechPlan(word, kind);
  speak(plan.text, plan.rate);
  if (state.drill) {
    state.revealed = true;
    render();
  }
}

function jumpTo(id) {
  const rows = filtered();
  const found = rows.findIndex((word) => word.id === id);
  state.view = "study";
  state.revealed = false;
  if (found >= 0) state.index = found;
  else {
    const word = wordById(id);
    if (word && word.rank > state.data.meta.coreSize) state.list = "extended";
    const again = filtered();
    state.index = Math.max(0, again.findIndex((item) => item.id === id));
  }
  syncControls();
  render();
}

function move(delta) {
  const rows = filtered();
  state.index = Math.min(rows.length - 1, Math.max(0, state.index + delta));
  state.revealed = false;
  saveSettings();
  render();
}

function cardRows() {
  if (state.view === "groups" && state.groupId) {
    return groupMembers(state.data.groupById.get(state.groupId));
  }
  return filtered();
}

function markAndAdvance(id, status) {
  if (status !== "known" && status !== "learning") return;
  if (Date.now() < state.markLockUntil) return;
  const before = cardRows();
  if (!before.length) return;
  const index = Math.min(Math.max(state.index, 0), before.length - 1);
  if (!before[index] || before[index].id !== id) return;
  const progress = loadProgress();
  progress[id] = status;
  try {
    saveProgress(progress);
  } catch {
    return;
  }
  state.markLockUntil = Date.now() + 400;
  state.index = SeikatsuProgress.nextIndexAfterMark(before, index, id, cardRows());
  state.revealed = false;
  render();
}

const LIST_PAGE_SIZE = 80;

function listBounds(total, page, size) {
  const count = Math.max(0, total | 0);
  const step = size > 0 ? size : 80;
  const pages = count > 0 ? Math.ceil(count / step) : 0;
  let current = Number.isFinite(page) ? Math.trunc(page) : 1;
  if (pages === 0) current = 1;
  else current = Math.min(Math.max(1, current), pages);
  const start = pages === 0 ? 0 : (current - 1) * step;
  const end = pages === 0 ? 0 : Math.min(count, start + step);
  return { page: current, pages, start, end, total: count, from: count ? start + 1 : 0, to: end };
}

function listPageItems(current, pages) {
  if (pages <= 0) return [];
  if (pages === 1) return [1];
  const keep = new Set([1, pages]);
  for (let n = current - 1; n <= current + 1; n += 1) {
    if (n >= 1 && n <= pages) keep.add(n);
  }
  if (current <= 3) {
    keep.add(2);
    keep.add(3);
  }
  if (current >= pages - 2) {
    keep.add(pages - 1);
    keep.add(pages - 2);
  }
  const sorted = [...keep].filter((n) => n >= 1 && n <= pages).sort((a, b) => a - b);
  const items = [];
  let previous = 0;
  for (const n of sorted) {
    if (previous && n - previous > 1) items.push(null);
    items.push(n);
    previous = n;
  }
  return items;
}

function resetListPage() {
  state.listPage = 1;
  if (state.view === "list") state.listScroll = true;
}

function listPager(bounds, where) {
  const items = listPageItems(bounds.page, bounds.pages);
  const atStart = bounds.page <= 1;
  const atEnd = bounds.pages === 0 || bounds.page >= bounds.pages;
  const numbers = items.map((item) => (
    item == null
      ? `<li class="list-ellipsis" aria-hidden="true">…</li>`
      : `<li><button type="button" class="list-page${item === bounds.page ? " is-on" : ""}" data-list-page="${item}" aria-label="第 ${item} 页，共 ${bounds.pages} 页"${item === bounds.page ? ' aria-current="page"' : ""}>${item}</button></li>`
  )).join("");
  const place = where === "bottom" ? "下方" : "上方";
  return `<nav class="list-pager${where === "bottom" ? " is-bottom" : " is-top"}" data-list-nav="${where}" data-page="${bounds.page}" data-pages="${bounds.pages}" data-from="${bounds.from}" data-to="${bounds.to}" data-total="${bounds.total}" aria-label="词表翻页，${place}">
      <div class="list-pager-row">
        <button type="button" class="btn" data-list-page="prev" aria-label="上一页"${atStart ? " disabled" : ""}>上一页</button>
        <ol class="list-pages">${numbers}</ol>
        <button type="button" class="btn" data-list-page="next" aria-label="下一页"${atEnd ? " disabled" : ""}>下一页</button>
      </div>
      <p class="list-range">第 ${bounds.page} / ${bounds.pages} 页 · 第 ${bounds.from}–${bounds.to} 条，共 ${bounds.total} 条</p>
    </nav>`;
}

function renderList() {
  const rows = filtered();
  renderCounts(rows);
  const before = state.listPage;
  const bounds = listBounds(rows.length, state.listPage, LIST_PAGE_SIZE);
  state.listPage = bounds.page;
  const progress = loadProgress();
  if (!rows.length) {
    const scroll = state.listScroll;
    state.listScroll = false;
    app.innerHTML = `<div class="panel empty" id="word-list"><h2>没有符合的词</h2><p>换一个筛选，或者把英语借词改成显示。</p><p class="list-range">第 0 / 0 页 · 共 0 条</p></div>`;
    if (scroll) {
      const start = document.getElementById("word-list");
      if (start) start.scrollIntoView({ block: "start", inline: "nearest" });
    }
    return;
  }
  const shown = rows.slice(bounds.start, bounds.end);
  const reading = readingVisible("list");
  app.innerHTML = `
    <div id="word-list">
      ${listPager(bounds, "top")}
      <div class="list">
        ${shown.map((word) => `
          <div class="row">
            <button type="button" class="row-word" data-open="${esc(word.id)}">
              <span class="rank">#${word.rank}</span>
              <span class="w">${word.ruby ? yomiHtml(word.ruby, reading) : esc(word.word)}</span>
            </button>
            ${speakerButton(word, "word")}
            <button type="button" class="row-meta" data-open="${esc(word.id)}">
              <span class="g">${esc(word.gloss)}</span>
              <span class="tags">${esc(word.goshu)}${word.englishLoan ? " · 英语读音" : ""}${progress[word.id] ? " · " + labelStatus(progress[word.id]) : ""}</span>
            </button>
          </div>`).join("")}
      </div>
      ${listPager(bounds, "bottom")}
    </div>`;
  bindSpeakers();
  app.querySelectorAll("[data-open]").forEach((button) => {
    button.addEventListener("click", () => jumpTo(button.dataset.open));
  });
  app.querySelectorAll("[data-list-page]").forEach((button) => {
    button.addEventListener("click", () => {
      if (button.disabled) return;
      const raw = button.dataset.listPage;
      let page = state.listPage;
      if (raw === "prev") page -= 1;
      else if (raw === "next") page += 1;
      else page = Number(raw);
      if (page === state.listPage) return;
      state.listPage = page;
      state.listScroll = true;
      render();
    });
  });
  if (state.listScroll || bounds.page !== before) {
    state.listScroll = false;
    const start = document.getElementById("word-list");
    if (start) start.scrollIntoView({ block: "start", inline: "nearest" });
  }
}

function labelStatus(status) {
  return { known: "认识了", learning: "生词本", later: "以后" }[status] || "";
}

function groupLinesHtml(group) {
  const lines = group.lines || [];
  if (!lines.length || (state.drill && !state.revealed)) return "";
  const visible = readingVisible("card");
  return `<div class="group-lines">
    <p class="form-label">各用一句</p>
    ${lines.map((line) => {
      const label = `慢读例句：${line.ja || ""}`;
      return `<div class="example">
        <p class="ja">${line.ruby ? yomiHtml(line.ruby, visible) : esc(line.ja)}<button type="button" class="speaker" data-speak="${esc(line.speak || "")}" aria-label="${esc(label)}" title="${esc(label)}">${SPEAKER_ICON}</button></p>
        <p class="zh">${mixedHtml(line.zh, visible)}</p>
      </div>`;
    }).join("")}
  </div>`;
}

function renderGroups() {
  const rows = filtered();
  renderCounts(rows);
  const groups = state.data.groups.filter((group) => groupMembers(group).length >= 2);
  if (state.groupId) {
    const group = state.data.groupById.get(state.groupId);
    if (!group) {
      state.groupId = null;
    } else {
      const members = groupMembers(group);
      const current = members[Math.min(state.index, members.length - 1)] || members[0];
      app.innerHTML = `
        <section class="group-study">
          <button type="button" class="btn" id="back-groups">返回全部对比组</button>
          <h2>${group.titleRuby ? yomiHtml(group.titleRuby, readingVisible("card")) : esc(group.title)}</h2>
          ${state.drill && !state.revealed ? `<p class="reading"><button type="button" class="btn" data-reveal>看读音</button></p>` : ""}
          <p class="note">${group.noteRuby ? yomiHtml(group.noteRuby, readingVisible("card")) : esc(group.note || "")}</p>
          ${groupLinesHtml(group)}
          <div class="member-row">
            ${members.map((word) => `
              <div class="member ${word.id === current.id ? "is-on" : ""}">
                <button type="button" data-focus="${esc(word.id)}">
                  <b>${word.ruby ? yomiHtml(word.ruby, readingVisible("card")) : esc(word.word)}</b>
                </button>
                ${speakerButton(word, "word")}
              </div>`).join("")}
          </div>
          <button type="button" class="btn primary" id="play-group">按顺序慢读这一组</button>
        </section>
        ${cardHtml(current, members)}`;
      $("back-groups").addEventListener("click", () => {
        state.groupId = null;
        state.index = 0;
        render();
      });
      app.querySelectorAll("[data-focus]").forEach((button) => {
        button.addEventListener("click", () => {
          state.index = members.findIndex((word) => word.id === button.dataset.focus);
          state.revealed = false;
          render();
        });
      });
      $("play-group").addEventListener("click", () => playGroup(members, group));
      wireCard(current, members);
      return;
    }
  }
  app.innerHTML = `
    <div class="groups">
      ${groups.map((group) => `
        <button type="button" class="group-card" data-group="${esc(group.id)}">
          <strong>${group.titleRuby ? yomiHtml(group.titleRuby, state.showReading) : esc(group.title)}</strong>
          <p>${group.noteRuby ? yomiHtml(group.noteRuby, state.showReading) : esc(group.note || "")}</p>
        </button>`).join("")}
    </div>`;
  app.querySelectorAll("[data-group]").forEach((button) => {
    button.addEventListener("click", () => openGroup(button.dataset.group));
  });
}

function wireCard(word, rows) {
  app.querySelectorAll("[data-reveal]").forEach((button) => {
    button.addEventListener("click", () => {
      state.revealed = true;
      render();
    });
  });
  bindSpeakers();
  app.querySelectorAll("[data-jump]").forEach((button) => {
    button.addEventListener("click", () => jumpTo(button.dataset.jump));
  });
  app.querySelectorAll("[data-group]").forEach((button) => {
    button.addEventListener("click", () => openGroup(button.dataset.group));
  });
  app.querySelectorAll("[data-set]").forEach((button) => {
    button.addEventListener("click", () => markAndAdvance(word.id, button.dataset.set));
  });
  app.querySelectorAll("[data-move]").forEach((button) => {
    button.addEventListener("click", () => {
      const members = rows;
      state.index = Math.min(members.length - 1, Math.max(0, state.index + Number(button.dataset.move)));
      state.revealed = false;
      render();
    });
  });
}

function playGroup(members, group) {
  const synth = window.speechSynthesis;
  if (!synth) return;
  const token = ++speechSession.token;
  clearSpeechTimers();
  const queue = [];
  (group && group.lines || []).forEach((line) => {
    if (line.speak) queue.push({ text: line.speak, rate: SeikatsuSpeech.SLOW_RATE, slow: true });
  });
  members.forEach((word) => {
    queue.push(SeikatsuSpeech.speechPlan(word, "word"));
    queue.push(SeikatsuSpeech.speechPlan(word, "sentence"));
    if (word.plain && word.plain.speak) queue.push({ text: word.plain.speak, rate: SeikatsuSpeech.SLOW_RATE, slow: true });
  });
  const step = () => {
    if (token !== speechSession.token || !queue.length) return;
    const plan = queue.shift();
    const utter = new SpeechSynthesisUtterance(plan.text);
    SeikatsuSpeech.prepareUtterance(utter, SeikatsuSpeech.SLOW_RATE, synth.getVoices());
    utter.onend = () => { if (token === speechSession.token) step(); };
    utter.onerror = () => { if (token === speechSession.token) step(); };
    synth.speak(utter);
  };
  const interrupted = Boolean(synth.speaking || synth.pending);
  if (interrupted) synth.cancel();
  const timer = window.setTimeout(step, interrupted ? 50 : 0);
  speechSession.timers.push(timer);
}

function openGroup(id) {
  state.view = "groups";
  state.groupId = id;
  state.index = 0;
  state.revealed = false;
  syncControls();
  render();
}

function scheduleLine(feedback) {
  const when = feedback.due
    ? `${SeikatsuQuiz.reviewLabel(feedback.due, Date.now())}（${new Date(feedback.due).toLocaleString("zh-Hans", { month: "numeric", day: "numeric", hour: "2-digit", minute: "2-digit" })}）`
    : "";
  if (!feedback.scheduled) {
    return when
      ? `这次不改复习时间。已安排的下次复习是${when}。打开检验页才会遇到到期的词，页面不会到点提醒。`
      : "这次不改复习时间。打开检验页才会遇到到期的词，页面不会到点提醒。";
  }
  return `下次复习：${when}。到时打开检验页才会出现，页面不会到点提醒。`;
}

function playUtterance(text, rate, done) {
  const synth = window.speechSynthesis;
  if (!text || !synth) {
    done("error");
    return;
  }
  const token = ++speechSession.token;
  clearSpeechTimers();
  const interrupted = Boolean(synth.speaking || synth.pending);
  if (interrupted) synth.cancel();
  const utter = new SpeechSynthesisUtterance(text);
  SeikatsuSpeech.prepareUtterance(utter, rate, synth.getVoices());
  utter.onend = () => { if (token === speechSession.token) done("end"); };
  utter.onerror = () => { if (token === speechSession.token) done("error"); };
  const timer = window.setTimeout(() => {
    if (token !== speechSession.token) return;
    synth.speak(utter);
  }, interrupted ? 50 : 0);
  speechSession.timers.push(timer);
}

function renderQuiz() {
  const rows = studyDeck();
  renderCounts(rows);
  const store = localStorage;
  let quiz = SeikatsuQuiz.loadQuiz(store);
  const progress = loadProgress();
  const task = quiz.session && quiz.session.tasks[quiz.session.index];
  const visible = state.showReading && !(state.drill && !state.revealed);

  if (quiz.feedback) {
    const word = wordById(quiz.feedback.wordId);
    const label = quiz.feedback.kind === "teach" ? "先记住，稍后会再问" : quiz.feedback.skipped ? "已跳过，不计分" : quiz.feedback.assisted ? "这次用了辅助，不计独立通过" : quiz.feedback.correct ? "记住了" : "先记住，稍后还会再问";
    const calm = quiz.feedback.kind === "teach" || (quiz.feedback.correct && !quiz.feedback.assisted && !quiz.feedback.skipped);
    app.innerHTML = `
      <article class="card quiz-card quiz-feedback">
        <span class="pill ${calm ? "" : "miss"}">${esc(label)}</span>
        ${word ? `<h2 class="headword quiz-prompt">${yomiHtml(word.ruby, true)}${speakerButton(word, "word")}</h2><p class="gloss">${esc(word.gloss)}</p><div class="example"><p class="ja">${yomiHtml(word.example.ruby, true)}${speakerButton(word, "sentence")}</p><p class="zh">${mixedHtml(word.example.zh, true)}</p></div>` : ""}
        ${quiz.feedback.response ? `<p class="note">你的回答：${esc(quiz.feedback.response)}</p>` : ""}
        <p class="note">${esc(scheduleLine(quiz.feedback))}</p>
        <button type="button" class="btn primary" id="quiz-next">${quiz.session && quiz.session.index < quiz.session.tasks.length ? "下一题" : "今天先到这里"}</button>
      </article>`;
    $("quiz-next").addEventListener("click", () => {
      SeikatsuQuiz.saveQuiz(SeikatsuQuiz.clearFeedback(quiz), store);
      render();
    });
    bindSpeakers();
    return;
  }

  if (!task) {
    const known = Object.values(progress).filter((status) => status === "known").length;
    app.innerHTML = `
      <article class="card quiz-card">
        <h2>继续学习</h2>
        <p>先认识词，隔几张再回想意思。听音题先不看字。到期的词会排在新词前面。下次时间写在每题反馈上，到点后要自己再打开这一页，没有提醒。已经标成认识了的 ${known} 个词仍留在原来的进度里，不会被清掉。</p>
        <button type="button" class="btn primary" id="quiz-start">${quiz.events.length ? "继续下一组" : "开始今天的检验"}</button>
      </article>`;
    $("quiz-start").addEventListener("click", () => {
      const summaries = rows.map((word) => ({ id: word.id, rank: word.rank, gloss: word.gloss, posLabel: word.posLabel || "" }));
      const next = SeikatsuQuiz.buildSession(summaries, progress, quiz, Date.now(), Date.now() >>> 0, true);
      SeikatsuQuiz.saveQuiz(next, store);
      state.quizHeard = "";
      render();
    });
    return;
  }

  const word = wordById(task.wordId);
  if (!word) {
    SeikatsuQuiz.saveQuiz(SeikatsuQuiz.submitTask(quiz, task.id, { correct: null, assisted: false }), store);
    render();
    return;
  }
  const draft = quiz.draft && quiz.draft.taskId === task.id ? quiz.draft : { taskId: task.id, text: "", plays: 0, slow: false, revealed: false, fallback: false };
  const choice = task.kind === "choice" || task.kind === "listening" || draft.fallback
    ? SeikatsuQuiz.meaningChoices(word, rows, task.seed) : null;
  const heard = state.quizHeard === task.id;
  const position = `${quiz.session.index + 1} / ${quiz.session.tasks.length}`;
  const prompt = task.kind === "teach" ? "先认识，稍后会关掉答案再问你" : task.kind === "listening" && !draft.fallback ? "先听，再选中文意思" : task.kind === "recall" && !draft.fallback ? "不看选项，写出核心意思" : "选出中文意思";
  app.innerHTML = `
    <article class="card quiz-card">
      <p class="note">${esc(position)} · ${esc(prompt)}</p>
      ${task.kind === "listening" && !draft.revealed && !draft.fallback ? "" : `<h2 class="headword quiz-prompt">${yomiHtml(word.ruby, task.kind === "listening" ? draft.revealed : visible)}${speakerButton(word, "word")}</h2>`}
      ${task.kind === "teach" ? `<p class="gloss">${esc(word.gloss)}</p><div class="example"><p class="ja">${yomiHtml(word.example.ruby, visible)}${speakerButton(word, "sentence")}</p><p class="zh">${mixedHtml(word.example.zh, visible)}</p></div>` : ""}
      ${task.kind === "listening" && !draft.fallback ? `<div class="listening-stage">
        <button type="button" class="speaker" id="quiz-play" aria-label="${heard ? "再听一次，这次算辅助" : "慢读这道题，不显示日语"}" title="${heard ? "再听一次，这次算辅助" : "慢读这道题，不显示日语"}">${SPEAKER_ICON}</button>
        <p class="note" id="quiz-audio-note">${heard ? "可以作答了。再听一次算辅助。" : "播放结束后才能选择。"}</p>
      </div>` : ""}
      ${task.kind === "recall" && !draft.fallback ? `<form class="answer-form" id="quiz-recall">
        <input id="quiz-text" maxlength="40" autocomplete="off" placeholder="一个简短的中文意思" value="${esc(draft.text)}">
        <button type="button" class="btn primary" id="quiz-recall-submit">提交</button>
      </form>` : ""}
      ${choice ? `<div class="quiz-options">${choice.options.map((option, index) => `<button type="button" data-option="${index}" ${task.kind === "listening" && !draft.fallback && !heard ? "disabled" : ""}><span>${String.fromCharCode(65 + index)}</span>${esc(option)}</button>`).join("")}</div>` : ""}
      ${draft.fallback && draft.text ? `<p class="note">原回答已保留，这题改用选择，不算答错：${esc(draft.text)}</p>` : ""}
      <div class="audio-row">
        ${task.kind === "teach" ? `<button type="button" class="btn primary" id="quiz-teach">开始记忆，稍后测试</button>` : `<button type="button" class="btn" id="quiz-unknown" ${task.kind === "listening" && !draft.fallback && !heard ? "disabled" : ""}>想不起来</button>`}
        ${task.kind !== "teach" ? `<button type="button" class="btn" id="quiz-skip">跳过</button>` : ""}
        ${task.kind === "listening" && heard ? `<button type="button" class="btn" id="quiz-reveal">看原文</button>` : ""}
      </div>
    </article>`;

  const persistDraft = (patch) => {
    const current = quiz.draft && quiz.draft.taskId === task.id ? quiz.draft : draft;
    quiz = { ...quiz, draft: { ...current, ...patch, taskId: task.id } };
    SeikatsuQuiz.saveQuiz(quiz, store);
    return quiz.draft;
  };
  const finish = (result) => {
    const saved = quiz.draft && quiz.draft.taskId === task.id ? quiz.draft : draft;
    const assisted = !!(saved.slow || saved.plays > 1 || saved.revealed);
    SeikatsuQuiz.saveQuiz(SeikatsuQuiz.submitTask(quiz, task.id, { ...result, assisted: result.assisted || assisted }), store);
    state.quizHeard = "";
    render();
  };
  bindSpeakers();
  $("quiz-teach")?.addEventListener("click", () => finish({ correct: null }));
  $("quiz-unknown")?.addEventListener("click", () => finish({ correct: false, response: draft.text }));
  $("quiz-skip")?.addEventListener("click", () => finish({ correct: null, assisted: false }));
  $("quiz-reveal")?.addEventListener("click", () => { persistDraft({ revealed: true }); render(); });
  $("quiz-text")?.addEventListener("input", (event) => persistDraft({ text: event.target.value }));
  $("quiz-recall-submit")?.addEventListener("click", () => {
    const text = $("quiz-text").value;
    const grade = SeikatsuQuiz.gradeRecall(word.gloss, text);
    if (grade === "unresolved") {
      persistDraft({ text, fallback: true });
      render();
      return;
    }
    finish({ correct: grade === "correct", kind: "recall", response: text });
  });
  app.querySelectorAll("[data-option]").forEach((button) => {
    button.addEventListener("click", () => {
      const index = Number(button.dataset.option);
      finish({ correct: index === choice.correctIndex, kind: "choice", response: choice.options[index] });
    });
  });
  const playLesson = () => {
    const nextDraft = persistDraft({ plays: draft.plays + 1, slow: draft.slow });
    draft.plays = nextDraft.plays;
    draft.slow = nextDraft.slow;
    const note = $("quiz-audio-note");
    if (note) note.textContent = "正在播放…";
    playUtterance(word.kana, SeikatsuSpeech.SLOW_RATE, (status) => {
      if (status !== "end") {
        if (note) note.textContent = "播放没有成功。可以跳过，不算答错。";
        return;
      }
      playUtterance(word.example.ja, SeikatsuSpeech.SLOW_RATE, () => {
        state.quizHeard = task.id;
        render();
      });
    });
  };
  $("quiz-play")?.addEventListener("click", () => playLesson());
}

function cmpSpeaker(text, label) {
  return `<button type="button" class="speaker" data-speak="${esc(text)}" aria-label="${esc(label)}" title="${esc(label)}">${SPEAKER_ICON}</button>`;
}

function cmpWord(item) {
  if (!item) return `<span class="cmp-empty">—</span>`;
  const label = `慢读：${item.surface}，${item.reading}`;
  const alt = item.alt
    ? `<p class="cmp-alt"><span>${mixedHtml(item.altNote || "也说", true)}</span><span class="cmp-word">${yomiHtml(item.altRuby, true)}${cmpSpeaker(item.altSpeak, `慢读另一读法：${item.alt}`)}</span></p>`
    : "";
  const write = item.writeRuby
    ? `<p class="cmp-alt"><span>${mixedHtml(item.writeNote || "也写", true)}</span><span class="cmp-word">${yomiHtml(item.writeRuby, true)}</span></p>`
    : "";
  const en = item.en ? `<span class="cmp-en">${esc(item.en)}</span>` : "";
  const role = item.role ? `<span class="cmp-role">${esc(item.role)}</span>` : "";
  const zh = item.zh ? `<span class="zh">${mixedHtml(item.zh, true)}</span>` : "";
  return `<div class="cmp-cell${item.special ? " is-special" : ""}">${en}${role}<div class="cmp-word">${yomiHtml(item.ruby, true)}${cmpSpeaker(item.speak, label)}</div>${zh}${alt}${write}${cmpExample(item.example)}</div>`;
}

function cmpExample(example) {
  if (!example) return "";
  return `<p class="cmp-example"><span class="cmp-word">${yomiHtml(example.ruby, true)}${cmpSpeaker(example.speak, `慢读例句：${example.ja}`)}</span><span class="zh">${mixedHtml(example.zh, true)}</span></p>`;
}

function cmpTable(section) {
  const width = section.headers.length;
  const head = section.headers.map((header) => `<th>${esc(header)}</th>`).join("");
  const body = section.rows.map((row) => {
    const cells = row.cells.map((item, index) => `<td data-label="${esc(section.headers[index] || "")}">${cmpWord(item)}</td>`).join("");
    const note = row.note ? `<tr class="cmp-note-row"><td colspan="${width}">${mixedHtml(row.note, true)}</td></tr>` : "";
    return `<tr${row.special ? ` class="is-special"` : ""}>${cells}</tr>${note}`;
  }).join("");
  return `<div class="cmp-scroll"><table class="cmp-table"><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>`;
}

function cmpCards(section) {
  return `<div class="cmp-cards">${section.items.map((item) => `<div class="cmp-card${item.special ? " is-special" : ""}">${cmpWord(item)}</div>`).join("")}</div>`;
}

function cmpStack(section) {
  return `<div class="cmp-stack">${section.items.map((item) => `<article class="cmp-stack-item${item.special ? " is-special" : ""}">${cmpWord(item)}</article>`).join("")}</div>`;
}

function renderCompare() {
  $("counts").textContent = "";
  if (!state.compare) {
    app.innerHTML = `<div class="panel error"><h2>数字时间还没加载</h2><p>学习页不受影响。请刷新后再开「数字时间」。</p></div>`;
    return;
  }
  const data = state.compare;
  const sections = data.sections.map((section) => {
    const body = section.layout === "cards" ? cmpCards(section) : section.layout === "stack" ? cmpStack(section) : cmpTable(section);
    return `<section class="cmp-section" id="cmp-${esc(section.id)}">
      <h3>${esc(section.title)}</h3>
      <p class="cmp-lead">${mixedHtml(section.lead || "", true)}</p>
      ${cmpExample(section.example)}
      ${cmpExample(section.example2)}
      ${body}
    </section>`;
  }).join("");
  app.innerHTML = `<article class="compare">
    <header class="compare-head">
      <h2>${esc(data.title)}</h2>
      <p>${mixedHtml(data.lead, true)}</p>
    </header>
    ${sections}
  </article>`;
  bindSpeakers();
}

function renderKana() {
  $("counts").textContent = "";
  const blocks = SeikatsuKana.sections.map((section) => `
    <section class="kana-section">
      <h3>${esc(section.title)}</h3>
      ${section.lead ? `<p class="kana-note">${mixedHtml(section.lead, true)}</p>` : ""}
      ${SeikatsuKana.gridHtml(section)}
    </section>`).join("");
  const notes = SeikatsuKana.notes.map((text) => `<p class="kana-note">${mixedHtml(text, true)}</p>`).join("");
  app.innerHTML = `<article class="kana-page">
    <header class="compare-head">
      <h2>五十音</h2>
      <p class="kana-note">${mixedHtml(SeikatsuKana.intro, true)}</p>
    </header>
    ${blocks}
    ${notes}
  </article>`;
  bindSpeakers();
}

function renderAbout() {
  const meta = state.data.meta;
  const counts = meta.counts || {};
  $("counts").textContent = "";
  const para = (text) => `<p>${mixedHtml(text, true)}</p>`;
  app.innerHTML = `
    <article class="about">
      <h2>这两张表是什么</h2>
      ${para(`生活核心是这套频率排名的前 ${meta.coreSize} 词。生活扩展是前 ${Math.min(8000, meta.extendedSize)} 词，里面已经包含核心，不是另外一份补集。排名数字就是频率从高到低的名次。少数对比组里的词如果排在 8000 名之后，卡片上会标「对比组」，名次仍是真实名次。`)}
      <h2>频率怎么来的</h2>
      ${para(`${meta.frequency.combination} 语料：${meta.frequency.corpora.join("、")}。词形用 MeCab + IPAdic 归成词典形后，把同一词的概率加总，再按大小排序。只保留 JMdict 标为常见的词，所以切分错误不太会把生僻词顶上来。`)}
      <h2>语种和英语借词</h2>
      ${para("和语、汉语（音读）、外来语、混种语是根据汉字和读音估计的，不规则的词有手工校正。默认隐藏「英语读音」的外来语，例如 コーヒー、メニュー、テレビ。葡萄牙语来的パン、德语来的アルバイト不会被这层滤掉。和制英语会多一个「和制」标记，意思可能和英语不一样。")}
      ${para(`现在这份词表：和语 ${counts["和語"] || 0}，汉语 ${counts["漢語"] || 0}，外来语 ${counts["外来語"] || 0}，混种语 ${counts["混種語"] || 0}，其中英语读音 ${counts.englishLoan || 0}。手写对比组 ${counts.curatedGroups || 0} 个，列表里还有词典反义组。`)}
      <h2>来源和许可</h2>
      ${para(meta.attribution)}
      ${para(`词典：${meta.dictionary.source}。频率：${meta.frequency.source}。`)}
      <h2>读音怎么标</h2>
      ${para("词头、例句、对比组、常见形式和中文说明里的日语，默认都标罗马字和平假名。汉字上的假名是这一整词、在这句里的读法。片假名在罗马字下面再标对应的平假名。")}
      ${para("读音写在对应词的正上方。有汉字时，罗马字在最上一层，平假名在中间，整词对齐。今日的读音是きょう，不会拆成两个字的字典音。平假名只在上方标罗马字。片假名中间再写平假名，コーヒー中间是こーひー，罗马字是 koohii。词和词之间会按读音长短拉开，避免盖到旁边。")}
      ${para("罗马字一个假名一个音：おう是 ou，おお是 oo，えい是 ei。长音符号ー重复前面的元音。促音っ把后面的辅音写两遍，学校读がっこう，罗马字 gakkou。词尾的っ写成撇号，あっ是 a'。拨音ん写成 n，后面是元音或 y 时写成 n'，原因读げんいん，罗马字 gen'in。助词は中间是わ、罗马字 wa，助词へ中间是え、罗马字 e，助词を一般是 o。问候和固定说法同样：こんにちは是 konnichiwa，こんばんは是 konbanwa，では、または、実は同样。名词里的假名不改成助词，制覇读せいは，罗马字 seiha。")}
      ${para("导航上的「五十音」是假名表。每一格从左到右是罗马字、平假名、片假名，不改成上下三层。格子里的 ha、he、o 不跟着助词改成 wa、e。点格子慢读假名，语速 0.6，不是人工录音。")}
      ${para("「显示读音」关掉后，上方的假名和罗马字一起隐藏。「遮住读音」用来自测：学习卡片上的读音先盖住，点「看读音」或朗读之后再出现。词表只看「显示读音」。检验里的听音题在作答前不显示日语，这是题目要求，不是读音没标上。")}
      ${para("单词和例句后面各有一个小喇叭，只按慢速 0.6 朗读。听音题的喇叭不显示日语。第一次听完再作答仍算独立作答；再听一次才算辅助。")}
      <h2>数字时间</h2>
      ${para("导航上的「数字时间」把数字、星期、月份、几号、人数、东西和岁数摆在一起看。四月读しがつ，四人读よにん，一个东西是ひとつ，一个小件是いっこ，二十岁读はたち。二十号和二十天都读はつか，二十日間读はつかかん；一天才和一号不同，读いちにち。问什么时候、哪里、谁、怎么样，东西在哪，以及往哪个方向移动，都在「对比组」里，上下都有上一个、下一个。问状态用どう，问方法用どうやって。みぎにあります是位置，みぎにまがってください是礼貌请求。数字时间单独存放，不改八千词的编号、排名、认识了和检验。")}
      <h2>常见形式</h2>
      ${para("学习卡上开口先给礼貌形：动词是ます，い形容词、な形容词和判断句是です，名词加する时说します。原形留在同一张卡上对照，频率、词条和排序不变。类型来自词典标注。同音的另一个词仍是另一张卡。喇叭只按慢速 0.6。点「认识了」或「加入生词本」才会到下一个词。")}
      ${para("每种已经展示的形式，尽量各配一句自己的例句。能沿用这张卡原来的生活场景，就改成这个形式；语法或意思套不上，就按这个词的意思另写一句。否定不是把肯定句换个标签。过去也不一律加「了」：动作做完可以说「了」，状态和形容词的过去说「昨天」或「当时」。「今天没有时间」是现在没有；「今天不是没有时间」是把「没有」再否定一次；「昨天没有时间」才是过去。书写是同一个词的另一种写法，读音和意思不变。也读是读音不同、意思不变。")}
      ${para("现在列出来的 11848 个形式都有例句。自动检查确认：这个形式出现在句子里，假名和罗马字对齐，否定和过去的中文跟礼貌形不同。景色展开不再接「试试看」，「不用担心」不再接「所以很为难」，形容词不再一律「一看就知道」。动词不再写成没有对象的「今天」加这个词；排名 2500 以内、词典例句本身不是「する」谓语的名词，也改成了带对象的句子。前面改过的例子还在：例如「影响很大」不再写成「今天很大」，「巴士七点出发」不再写成「今天出发」。「我以为昨天会下雨」不再在句尾多一个「了」。较靠前的「する」名词里，已经补上对象或场合的还有「收藏邮票」「七点到家」；な形容词里「这家店很有名」也不再写成「今天很有名」。「今天很有精神」是词典里的普通说法，礼貌形留着，没有为了把计数改成零而换掉。这一批先改掉「を」后面直接接「です／じゃない／だった／で」的な形容词，例如「这个说明是明确的」「涨价的幅度很大」；原来的「把理由说清楚」「日程大幅度后移」仍留在词典例句里。147 句「これは……な話です」改成了各自修饰的名词，例如「喜欢的食物」。词典标了サ変、但这张卡不教那个动词的，不再列「します」：骚动、判决、措置、损害、叛乱讲的是那件事；班次、记者团、照明是另一个意思。会计这张卡是这份工作，结账的「会計する」是另一个意思。津贴这张卡不列处理伤口的「手当する」。显示屏不列「ディスプレイする」。既存、虚拟、幻想、在日和终极改列「の」。同盟和协定仍列「します」，因为这个意思本身就这么说，也可以说「を結ぶ」。性侵写成「按被害人的说法，加害者会反复对同一个人实施性侵」，日语是非过去，中文用「会」。从「袭击」到「涂鸦」已经补上对象或场合，例如「因为不景气，公司会解雇员工」「在车站前的钟下面会合」。词典里本来就有的普通形留着，例如「想了个能促进对话的游戏」「两国代表预定下个月会谈」。上一批总数是 11863：补回同盟和协定的 4 个「します／する」，同时津贴和显示屏少列 4 个，不是为了把计数改小。从「一括」到「广播」，按每张卡的意思补上了对象或场合。检定考试不列检验意义上的「検定する」。工作待遇不列接待人的「待遇する」，改列「待遇の」。所以上一批是 11860。合战、学问、游戏、评议、推移、指令、争端、志向这些「する」偏书面或新闻，形式仍留着，说明写在卡上。拷问、洗脑、包围、卖淫、报复、监禁仍是教材或新闻里的记述。探索、参选、识别、横穿、混合的普通形本来就是具体句子，没有改掉。从「爆胎」到「窃听」，266 个「する」按这张卡的对象或场合写了句子。净化、寄生、参选、侮辱、贡献、退出、开花、疗养、早起、留下、继续、执着、观览、回乡、辞谢这 15 个的普通形本来就是具体句子，没有为了统一而改掉。角色、快车、检票口、反应、护罩不列另一个意思的「します」。新婚改列「新婚の」，因为几乎不说「新婚する」。那一批是 11849。通称、展望、通用、住处、娱乐、出生、音信、欢喜、发源、名称、嗜好、婚姻、进度、特制、类别、所在、先驱这些「する」偏书面或少说，形式仍留着，日常说法写在卡上。射杀、纵火、盗窃、枪击、窃听、掠夺仍是新闻、教材或剧情里的记述。另外读过一批更早的「ます」。能改的是「する」名词：日语还没做完，中文却写成已经做完，这些中文改成了「会」。动词的否定和过去仍从同一句中文推。先保住带对象的日语句子，再把非过去的「ます」改成「会」，所以「计划会突然变」的否定仍是「予定が急に変わらない」，没有退回「今日は当たらない」。停电原来用「昨夜」配「します」，改成夜里会停电。承知原来用「已经」配「します」，改成我知道这件事。执行和分娩原来用「昨天」「昨晚」配「します」，改成法院会执行判决、妹妹会平安分娩。出道原来用「去年」配「します」，改成明年会出道。翻新原来用「上个月」配「します」，改成下个月会重新装修。飞跃原来用「从去年起」配「します」，改成从明年起会大幅跃升。增加仍是「比去年」，中文补上「会」。碰头商量不再把「予定を」接在「打ち合わせする」前面。先驱不说「先駆けします」，礼貌说法是「この分野の先駆けです」。支援的对象是人。航班、弯道、洗发水、吐司的卡片例句是名词，相关的「する」仍列着，说明写在卡上。这不是把八千个词逐条人工审过。「来ないよいます」已经去掉。好像说「来ないようです」。喝醉是另一个词「酔う」，说「酔います」。比分的「対」不再写成「飲みたい」。出发的「たち」不再写成「子供達」。还故意留着的短句是「今日は元気です」「今日は寒くない」「昨日は寒かった」。人可以尝试的动作仍可以用「てみる」。填满 11848 句不等于句句都正确。")}
      <h2>检验怎么学</h2>
      ${para("检验页按 Lexiday 托福词站的学习环改编：先看词、听读音，隔几张再回想中文意思；听音题先不看字。独立答对后，下次间隔依次是 1、2、4、7、16、30 天。距离上次独立作答不到 12 小时，阶段不升，仍按当前这一档从现在重算。独立答错降一级，约 10 分钟后到期，并在这一组里插进说明和稍后重试。重试、再听一次、看原文和跳过都不改下次时间。第一次听完后作答仍算独立作答。每题反馈写着下次复习。到期的词会在你再次打开检验页时排到新词前面。页面存在这个浏览器里，不会到点提醒。已标「认识了」的词不再当新词，这个标记不会被测验清掉。反馈上的「下一题」只进入下一道测验，不会改卡片标记。")}
      <h2>进度存在哪</h2>
      ${para(`认识了和生词本写在这个浏览器的 localStorage 里，键名是 ${PROGRESS_KEY}。生词本沿用原来的「学习中」。旧的「以后」还留着，进度筛选里可以查看。卡片上点认识了或加入生词本之后会进入下一个词。这个标记不改检验成绩。检验队列写在 ${SeikatsuQuiz.QUIZ_KEY}。读音开关存在 ${SETTINGS_KEY}。`)}
    </article>`;
}

function render() {
  document.querySelectorAll(".views button").forEach((button) => {
    button.classList.toggle("is-on", button.dataset.view === state.view);
  });
  const sideTable = state.view === "compare" || state.view === "kana";
  $("toolbar").hidden = sideTable;
  $("counts").hidden = sideTable;
  const keys = document.querySelector(".keys");
  if (keys) keys.hidden = sideTable;
  if (!state.data) {
    app.innerHTML = `<div class="panel error"><h2>词表还没加载</h2><p>${esc(state.error || "请用仓库里的 serve.py 打开，不要直接双击 html。")}</p></div>`;
    return;
  }
  if (state.view === "list") renderList();
  else if (state.view === "groups") renderGroups();
  else if (state.view === "about") renderAbout();
  else if (state.view === "quiz") renderQuiz();
  else if (state.view === "compare") renderCompare();
  else if (state.view === "kana") renderKana();
  else renderStudy();
  saveSettings();
}

function syncControls() {
  document.querySelectorAll("[data-list]").forEach((button) => {
    button.classList.toggle("is-on", button.dataset.list === state.list);
  });
  $("goshu").value = state.goshu;
  $("loan").value = state.loan;
  $("status").value = state.status;
  $("drill").checked = state.drill;
  $("show-reading").checked = state.showReading;
  $("q").value = state.q;
}

function bind() {
  document.querySelectorAll(".views button").forEach((button) => {
    button.addEventListener("click", () => {
      const enteringList = button.dataset.view === "list";
      state.view = button.dataset.view;
      state.revealed = false;
      if (enteringList) state.listScroll = true;
      render();
    });
  });
  document.querySelectorAll("[data-list]").forEach((button) => {
    button.addEventListener("click", () => {
      state.list = button.dataset.list;
      state.index = 0;
      state.revealed = false;
      resetListPage();
      render();
    });
  });
  $("q").addEventListener("input", () => {
    state.q = $("q").value;
    state.index = 0;
    state.revealed = false;
    resetListPage();
    render();
  });
  for (const id of ["goshu", "loan", "status"]) {
    $(id).addEventListener("change", () => {
      state[id] = $(id).value;
      state.index = 0;
      state.revealed = false;
      resetListPage();
      render();
    });
  }
  $("drill").addEventListener("change", () => {
    state.drill = $("drill").checked;
    state.revealed = false;
    render();
  });
  $("show-reading").addEventListener("change", () => {
    state.showReading = $("show-reading").checked;
    render();
  });
  document.addEventListener("keydown", (event) => {
    const typing = event.target && (event.target.tagName === "INPUT" || event.target.tagName === "SELECT" || event.target.tagName === "TEXTAREA");
    if (typing || !state.data) return;
    if (event.target.closest && event.target.closest("[data-list-nav]")) return;
    const deck = activeDeck();
    if (!deck.length) return;
    if (event.key === "ArrowRight") {
      event.preventDefault();
      state.index = Math.min(deck.length - 1, Math.max(0, state.index + 1));
      state.revealed = false;
      render();
    } else if (event.key === "ArrowLeft") {
      event.preventDefault();
      state.index = Math.min(deck.length - 1, Math.max(0, state.index - 1));
      state.revealed = false;
      render();
    } else if (event.code === "Space") {
      event.preventDefault();
      const word = deck[state.index];
      if (word) say(word, event.shiftKey ? "sentence" : "word");
    } else if (event.key === "1" || event.key === "2") {
      const onCard = state.view === "study" || (state.view === "groups" && state.groupId);
      if (!onCard) return;
      const word = cardRows()[state.index];
      if (!word) return;
      event.preventDefault();
      markAndAdvance(word.id, event.key === "1" ? "known" : "learning");
    }
  });
  if (window.speechSynthesis) {
    speechSynthesis.onvoiceschanged = () => {};
    speechSynthesis.getVoices();
  }
}

async function main() {
  bind();
  const saved = loadSettings();
  Object.assign(state, {
    view: saved.view || "study",
    list: saved.list || "core",
    goshu: saved.goshu || "",
    loan: saved.loan || "hide",
    status: saved.status || "",
    drill: Boolean(saved.drill),
    showReading: saved.showReading == null ? true : Boolean(saved.showReading),
    groupId: saved.groupId || null,
    index: Number.isFinite(saved.index) ? saved.index : 0,
  });
  syncControls();
  try {
    const [response, formsResponse, compareResponse] = await Promise.all([
      fetch("data/vocab.json?v=20261108-grp2"),
      fetch("data/forms.json?v=20261108-sense12"),
      fetch("data/compare.json?v=20261108-num1"),
    ]);
    if (!response.ok) throw new Error("找不到 data/vocab.json");
    const data = await response.json();
    state.forms = formsResponse.ok ? await formsResponse.json() : {};
    state.compare = compareResponse.ok ? await compareResponse.json() : null;
    state.lexicon = SeikatsuKana.buildLexicon(data.words);
    data.byId = new Map(data.words.map((word) => [word.id, word]));
    data.groupById = new Map(data.groups.map((group) => [group.id, group]));
    state.data = data;
    $("toolbar").hidden = false;
  } catch (error) {
    state.error = "读不到词表。请在项目文件夹运行 python3 serve.py，然后打开 http://127.0.0.1:8741 。直接双击 html 时，浏览器会拦住 JSON。";
    console.error(error);
  }
  render();
}

main();
