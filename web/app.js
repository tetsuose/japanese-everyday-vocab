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
  romaji: false,
  revealed: false,
  index: 0,
  groupId: null,
  error: "",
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
    romaji: state.romaji,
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
  const blob = [
    word.word, word.kana, word.romaji, word.gloss, word.glossEn,
    ...(word.kanaAlt || []), ...(word.kanjiAlt || []),
  ].join(" ").toLowerCase();
  return blob.includes(q);
}

function activeDeck() {
  if (!state.data) return [];
  if (state.view === "groups" && state.groupId) {
    const group = state.data.groupById.get(state.groupId);
    return group ? group.wordIds.map(wordById).filter(Boolean) : [];
  }
  return filtered();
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
    if (state.loan === "last" && a.englishLoan !== b.englishLoan) return a.englishLoan ? 1 : -1;
    return a.rank - b.rank;
  });
  return rows;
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
  $("counts").textContent = `${listName}当前 ${rows.length} 词 · 认识了 ${known} · 学习中 ${learning} · 以后 ${later}`;
}

function readingHtml(word) {
  if (state.drill && !state.revealed) {
    return `<p class="reading"><span class="mask">读音</span> <button type="button" class="btn" data-reveal>看读音</button></p>`;
  }
  const alt = (word.kanaAlt || []).length ? `<small>也说 ${(word.kanaAlt || []).map(esc).join(" / ")}</small>` : "";
  const roma = state.romaji ? `<span class="romaji">${esc(word.romaji || "")}</span>` : "";
  return `<p class="reading">${esc(word.kana)}${roma}${alt}</p>`;
}

function headHtml(word) {
  const kanaOnly = word.word === word.kana && !(word.kanjiAlt || []).length;
  if (state.drill && !state.revealed && kanaOnly) {
    return `<p class="headword"><span class="mask">词</span></p>`;
  }
  return `<h2 class="headword">${esc(word.word)}</h2>`;
}

function cardHtml(word, rows) {
  const progress = loadProgress();
  const status = progress[word.id] || "";
  const related = (word.related || []).map(wordById).filter(Boolean);
  const groups = (word.groups || []).map((id) => state.data.groupById.get(id)).filter(Boolean);
  const pos = rows.findIndex((item) => item.id === word.id);
  return `
    <article class="card">
      <div class="meta-row">
        <span class="tag">频率 #${word.rank}</span>
        <span class="tag ${word.rank <= state.data.meta.coreSize ? "core" : ""}">${esc(membership(word))}</span>
        <span class="tag">${esc(word.goshu)}</span>
        <span class="tag">${esc(word.posLabel || "")}</span>
        ${word.englishLoan ? `<span class="tag loan">英语读音${word.wasei ? " · 和制" : ""}</span>` : ""}
        ${(word.kanjiAlt || []).map((alt) => `<span class="tag">也写 ${esc(alt)}</span>`).join("")}
      </div>
      ${headHtml(word)}
      ${readingHtml(word)}
      <p class="gloss">${state.drill && !state.revealed ? "" : esc(word.gloss)}</p>
      ${word.note ? `<p class="note">${esc(word.note)}</p>` : ""}
      <div class="audio-row">
        <button type="button" class="btn primary" data-say="word">读单词</button>
        <button type="button" class="btn" data-say="word-slow">慢一点</button>
        <button type="button" class="btn" data-say="sentence">读例句</button>
        <button type="button" class="btn" data-say="sentence-slow">例句慢读</button>
      </div>
      <div class="example">
        <p class="ja">${esc(word.example.ja)}</p>
        <p class="zh">${esc(word.example.zh)}</p>
      </div>
      ${related.length ? `<div class="related"><h2>一起记</h2><div class="rel">${related.map((item) => `
        <button type="button" data-jump="${esc(item.id)}"><b>${esc(item.word)}</b><span>${esc(item.kana)} · ${esc(item.gloss)}</span></button>
      `).join("")}</div></div>` : ""}
      ${groups.length ? `<div class="related"><h2>对比组</h2><div class="rel">${groups.map((group) => `
        <button type="button" data-group="${esc(group.id)}"><b>${esc(group.title)}</b><span>整组一起看</span></button>
      `).join("")}</div></div>` : ""}
      <div class="status-row">
        <button type="button" data-set="known" class="${status === "known" ? "is-on" : ""}">认识了</button>
        <button type="button" data-set="learning" class="${status === "learning" ? "is-on" : ""}">学习中</button>
        <button type="button" data-set="later" class="${status === "later" ? "is-on" : ""}">以后</button>
        <button type="button" data-set="">清除标记</button>
      </div>
      <div class="card-nav">
        <button type="button" class="btn" data-move="-1" ${pos <= 0 ? "disabled" : ""}>上一个</button>
        <span>${pos >= 0 ? pos + 1 : "—"} / ${rows.length}</span>
        <button type="button" class="btn" data-move="1" ${pos < 0 || pos >= rows.length - 1 ? "disabled" : ""}>下一个</button>
      </div>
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
  app.querySelector("[data-reveal]")?.addEventListener("click", () => {
    state.revealed = true;
    render();
  });
  app.querySelectorAll("[data-say]").forEach((button) => {
    button.addEventListener("click", () => say(word, button.dataset.say));
  });
  app.querySelectorAll("[data-jump]").forEach((button) => {
    button.addEventListener("click", () => jumpTo(button.dataset.jump));
  });
  app.querySelectorAll("[data-group]").forEach((button) => {
    button.addEventListener("click", () => openGroup(button.dataset.group));
  });
  app.querySelectorAll("[data-set]").forEach((button) => {
    button.addEventListener("click", () => setStatus(word.id, button.dataset.set));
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

function setStatus(id, status) {
  const progress = loadProgress();
  if (!status) delete progress[id];
  else progress[id] = status;
  saveProgress(progress);
  render();
}

function renderList() {
  const rows = filtered();
  renderCounts(rows);
  const progress = loadProgress();
  const shown = rows.slice(0, state.listLimit || 80);
  if (!rows.length) {
    app.innerHTML = `<div class="panel empty"><h2>没有符合的词</h2><p>换一个筛选，或者把英语借词改成显示。</p></div>`;
    return;
  }
  app.innerHTML = `
    <div class="list">
      ${shown.map((word) => `
        <button type="button" class="row" data-open="${esc(word.id)}">
          <span class="rank">#${word.rank}</span>
          <span class="w">${esc(word.word)} <small>${esc(word.kana)}</small></span>
          <span class="g">${esc(word.gloss)}</span>
          <span class="tags">${esc(word.goshu)}${word.englishLoan ? " · 英语读音" : ""}${progress[word.id] ? " · " + labelStatus(progress[word.id]) : ""}</span>
        </button>`).join("")}
    </div>
    ${shown.length < rows.length ? `<p><button type="button" class="btn" id="more">再显示 80 个（还有 ${rows.length - shown.length}）</button></p>` : ""}`;
  app.querySelectorAll("[data-open]").forEach((button) => {
    button.addEventListener("click", () => jumpTo(button.dataset.open));
  });
  $("more")?.addEventListener("click", () => {
    state.listLimit = (state.listLimit || 80) + 80;
    render();
  });
}

function labelStatus(status) {
  return { known: "认识了", learning: "学习中", later: "以后" }[status] || "";
}

function renderGroups() {
  const rows = filtered();
  renderCounts(rows);
  const groups = state.data.groups.filter((group) => group.wordIds.length >= 2);
  if (state.groupId) {
    const group = state.data.groupById.get(state.groupId);
    if (!group) {
      state.groupId = null;
    } else {
      const members = group.wordIds.map(wordById).filter(Boolean);
      const current = members[Math.min(state.index, members.length - 1)] || members[0];
      app.innerHTML = `
        <section class="group-study">
          <button type="button" class="btn" id="back-groups">返回全部对比组</button>
          <h2>${esc(group.title)}</h2>
          <p class="note">${esc(group.note || "")}</p>
          <div class="member-row">
            ${members.map((word) => `
              <button type="button" data-focus="${esc(word.id)}" class="${word.id === current.id ? "is-on" : ""}">
                <b>${esc(word.word)}</b><span>${esc(word.kana)}</span>
              </button>`).join("")}
          </div>
          <button type="button" class="btn primary" id="play-group">按顺序读这一组</button>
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
      $("play-group").addEventListener("click", () => playGroup(members));
      wireCard(current, members);
      return;
    }
  }
  app.innerHTML = `
    <div class="groups">
      ${groups.map((group) => `
        <button type="button" class="group-card" data-group="${esc(group.id)}">
          <strong>${esc(group.title)}</strong>
          <p>${esc(group.note || "")}</p>
        </button>`).join("")}
    </div>`;
  app.querySelectorAll("[data-group]").forEach((button) => {
    button.addEventListener("click", () => openGroup(button.dataset.group));
  });
}

function wireCard(word, rows) {
  app.querySelector("[data-reveal]")?.addEventListener("click", () => {
    state.revealed = true;
    render();
  });
  app.querySelectorAll("[data-say]").forEach((button) => {
    button.addEventListener("click", () => say(word, button.dataset.say));
  });
  app.querySelectorAll("[data-jump]").forEach((button) => {
    button.addEventListener("click", () => jumpTo(button.dataset.jump));
  });
  app.querySelectorAll("[data-group]").forEach((button) => {
    button.addEventListener("click", () => openGroup(button.dataset.group));
  });
  app.querySelectorAll("[data-set]").forEach((button) => {
    button.addEventListener("click", () => setStatus(word.id, button.dataset.set));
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

function playGroup(members) {
  const synth = window.speechSynthesis;
  if (!synth) return;
  const token = ++speechSession.token;
  clearSpeechTimers();
  synth.cancel();
  let delay = 50;
  members.forEach((word) => {
    for (const kind of ["word", "sentence"]) {
      const plan = SeikatsuSpeech.speechPlan(word, kind);
      const wait = delay;
      const timer = window.setTimeout(() => {
        if (token !== speechSession.token) return;
        const utter = new SpeechSynthesisUtterance(plan.text);
        SeikatsuSpeech.prepareUtterance(utter, plan.rate, synth.getVoices());
        synth.speak(utter);
      }, wait);
      speechSession.timers.push(timer);
      delay += kind === "word" ? 900 : 2200;
    }
  });
}

function openGroup(id) {
  state.view = "groups";
  state.groupId = id;
  state.index = 0;
  state.revealed = false;
  syncControls();
  render();
}

function renderAbout() {
  const meta = state.data.meta;
  const counts = meta.counts || {};
  $("counts").textContent = "";
  app.innerHTML = `
    <article class="about">
      <h2>这两张表是什么</h2>
      <p>生活核心是这套频率排名的前 ${meta.coreSize} 词。生活扩展是前 ${Math.min(8000, meta.extendedSize)} 词，里面已经包含核心，不是另外一份补集。排名数字就是频率从高到低的名次。少数对比组里的词如果排在 8000 名之后，卡片上会标「对比组」，名次仍是真实名次。</p>
      <h2>频率怎么来的</h2>
      <p>${esc(meta.frequency.combination)} 语料：${meta.frequency.corpora.map(esc).join("、")}。词形用 MeCab + IPAdic 归成词典形后，把同一词的概率加总，再按大小排序。只保留 JMdict 标为常见的词，所以切分错误不太会把生僻词顶上来。</p>
      <h2>语种和英语借词</h2>
      <p>和语、汉语（音读）、外来语、混种语是根据汉字和读音估计的，不规则的词有手工校正。默认隐藏「英语读音」的外来语，例如 コーヒー、メニュー、テレビ。葡萄牙语来的パン、德语来的アルバイト不会被这层滤掉。和制英语会多一个「和制」标记，意思可能和英语不一样。</p>
      <p>现在这份词表：和语 ${counts["和語"] || 0}，汉语 ${counts["漢語"] || 0}，外来语 ${counts["外来語"] || 0}，混种语 ${counts["混種語"] || 0}，其中英语读音 ${counts.englishLoan || 0}。对比组 ${counts.curatedGroups || 0} 个。</p>
      <h2>来源和许可</h2>
      <p>${esc(meta.attribution)}</p>
      <p>词典：${esc(meta.dictionary.source)}。频率：${esc(meta.frequency.source)}。</p>
      <h2>进度存在哪</h2>
      <p>认识了、学习中、以后都写在这个浏览器的 localStorage 里，键名是 ${PROGRESS_KEY}。没有账号，也不会上传。</p>
    </article>`;
}

function render() {
  document.querySelectorAll(".views button").forEach((button) => {
    button.classList.toggle("is-on", button.dataset.view === state.view);
  });
  if (!state.data) {
    app.innerHTML = `<div class="panel error"><h2>词表还没加载</h2><p>${esc(state.error || "请用仓库里的 serve.py 打开，不要直接双击 html。")}</p></div>`;
    return;
  }
  if (state.view === "list") renderList();
  else if (state.view === "groups") renderGroups();
  else if (state.view === "about") renderAbout();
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
  $("romaji").checked = state.romaji;
  $("q").value = state.q;
}

function bind() {
  document.querySelectorAll(".views button").forEach((button) => {
    button.addEventListener("click", () => {
      state.view = button.dataset.view;
      state.listLimit = 80;
      render();
    });
  });
  document.querySelectorAll("[data-list]").forEach((button) => {
    button.addEventListener("click", () => {
      state.list = button.dataset.list;
      state.index = 0;
      state.revealed = false;
      render();
    });
  });
  $("q").addEventListener("input", () => {
    state.q = $("q").value;
    state.index = 0;
    state.listLimit = 80;
    render();
  });
  for (const id of ["goshu", "loan", "status"]) {
    $(id).addEventListener("change", () => {
      state[id] = $(id).value;
      state.index = 0;
      state.revealed = false;
      render();
    });
  }
  $("drill").addEventListener("change", () => {
    state.drill = $("drill").checked;
    state.revealed = false;
    render();
  });
  $("romaji").addEventListener("change", () => {
    state.romaji = $("romaji").checked;
    render();
  });
  document.addEventListener("keydown", (event) => {
    const typing = event.target && (event.target.tagName === "INPUT" || event.target.tagName === "SELECT" || event.target.tagName === "TEXTAREA");
    if (typing || !state.data) return;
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
    } else if (event.key === "1" || event.key === "2" || event.key === "3") {
      const word = deck[state.index];
      if (!word) return;
      setStatus(word.id, { 1: "known", 2: "learning", 3: "later" }[event.key]);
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
    romaji: Boolean(saved.romaji),
    groupId: saved.groupId || null,
    index: Number.isFinite(saved.index) ? saved.index : 0,
  });
  syncControls();
  try {
    const response = await fetch("data/vocab.json");
    if (!response.ok) throw new Error("找不到 data/vocab.json");
    const data = await response.json();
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
