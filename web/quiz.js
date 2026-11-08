/* Daily study loop adapted from Lexiday TOEFL (guiyu2333/lexiday-toefl @ dab0445).
   Japanese meaning and listening checks only. Old card marks stay in seikatsu-jp-progress-v1. */
const SeikatsuQuiz = (() => {
  const QUIZ_KEY = "seikatsu-jp-quiz-v1";
  const DAY = 86400000;
  const RELATIVE = [0, 1, 2, 4, 7, 16, 30];

  function seededRandom(seed) {
    let value = seed >>> 0;
    return () => {
      value += 0x6D2B79F5;
      let t = value;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function glossAliases(gloss) {
    return String(gloss || "")
      .split(/[；;，,、\n/]/)
      .map((part) => part.replace(/（[^）]*）|\([^)]*\)/g, "").replace(/[…\.。!?！？\s]/g, "").toLowerCase())
      .filter((part) => part.length >= 1 && part.length <= 40);
  }

  function coreGloss(gloss) {
    return glossAliases(gloss)[0] || String(gloss || "").trim();
  }

  function gradeRecall(gloss, response) {
    const text = String(response || "").normalize("NFKC").trim().toLowerCase().replace(/[\s。.!！?？]/g, "");
    if (!text || ["不知道", "不认识", "想不起来", "忘了", "不记得"].includes(text)) return "unknown";
    const normalize = (value) => (value.length > 2 ? value.replace(/[的地]$/, "") : value);
    return glossAliases(gloss).some((alias) => normalize(alias) === normalize(text)) ? "correct" : "unresolved";
  }

  function meaningChoices(word, words, seed) {
    const answer = coreGloss(word.gloss);
    if (!answer) return null;
    const random = seededRandom(seed);
    const pool = words.filter((item) => item.id !== word.id && coreGloss(item.gloss) && coreGloss(item.gloss) !== answer);
    const same = pool.filter((item) => item.posLabel && item.posLabel === word.posLabel);
    const ordered = [...same, ...pool.filter((item) => !same.includes(item))];
    const options = [answer];
    for (const item of ordered) {
      const meaning = coreGloss(item.gloss);
      if (!options.includes(meaning)) options.push(meaning);
      if (options.length === 4) break;
    }
    if (options.length < 4) return null;
    const mixed = options.slice();
    for (let index = mixed.length - 1; index > 0; index -= 1) {
      const swap = Math.floor(random() * (index + 1));
      [mixed[index], mixed[swap]] = [mixed[swap], mixed[index]];
    }
    return { options: mixed, correctIndex: mixed.indexOf(answer) };
  }

  function emptyQuiz() {
    return { version: 1, records: {}, events: [], session: null, feedback: null, draft: null };
  }

  function validMemory(value) {
    return value && Number.isInteger(value.stage) && value.stage >= 0 && value.stage <= 6
      && Number.isFinite(value.due) && Number.isFinite(value.passes) && Number.isFinite(value.lapses);
  }

  function validQuiz(value) {
    if (!value || value.version !== 1 || !value.records || Array.isArray(value.records) || !Array.isArray(value.events)) return false;
    if (value.events.length > 800) return false;
    if (value.session) {
      const session = value.session;
      if (!Array.isArray(session.tasks) || session.tasks.length > 80 || !Number.isInteger(session.index)) return false;
      if (session.index < 0 || session.index > session.tasks.length) return false;
    }
    return Object.values(value.records).every((record) => !record.meaning || validMemory(record.meaning));
  }

  function loadQuiz(storage) {
    try {
      const parsed = JSON.parse(storage.getItem(QUIZ_KEY) || "null");
      return validQuiz(parsed) ? parsed : emptyQuiz();
    } catch {
      return emptyQuiz();
    }
  }

  function saveQuiz(quiz, storage) {
    storage.setItem(QUIZ_KEY, JSON.stringify(quiz));
    return quiz;
  }

  function nextMemory(old, correct, now, introducedAt) {
    const anchor = old?.lastAt || introducedAt;
    const gap = anchor ? Math.max(0, now - anchor) : 0;
    const repeat = !!old?.lastAt && gap < DAY * 0.5;
    const stage = correct ? Math.min(6, (old?.stage ?? 0) + (repeat ? 0 : 1)) : Math.max(0, (old?.stage ?? 1) - 1);
    const due = correct ? now + RELATIVE[stage] * DAY : now + 600000;
    return {
      passes: (old?.passes ?? 0) + (correct ? 1 : 0),
      lapses: (old?.lapses ?? 0) + (correct ? 0 : 1),
      stage,
      due,
      lastAt: now,
      lastResult: correct,
    };
  }

  function checkKind(index, listening) {
    const cycle = listening ? ["listening", "choice", "recall"] : ["choice", "recall"];
    return cycle[index % cycle.length];
  }

  function buildSession(words, progress, quiz, now = Date.now(), seed = now >>> 0, listening = true) {
    const current = quiz.session;
    if (current && current.index < current.tasks.length) return quiz;
    const known = new Set(Object.entries(progress || {}).filter(([, status]) => status === "known").map(([id]) => id));
    const random = seededRandom(seed);
    const tasks = [];
    let serial = 0;
    const used = new Set();
    const add = (word, kind, origin, extra = {}) => {
      const task = { id: `${now}-${seed}-${serial}`, wordId: word.id, kind, origin, seed: Math.floor(random() * 4294967296), ...extra };
      serial += 1;
      tasks.push(task);
      used.add(word.id);
      return task;
    };
    const due = words.filter((word) => {
      const memory = quiz.records[word.id]?.meaning;
      return memory && memory.due <= now && !used.has(word.id);
    }).sort((a, b) => quiz.records[a.id].meaning.due - quiz.records[b.id].meaning.due || a.rank - b.rank);
    due.slice(0, 8).forEach((word, index) => add(word, checkKind(index, listening), "review"));
    const fresh = words.filter((word) => !known.has(word.id) && !quiz.records[word.id]?.introducedAt && !used.has(word.id))
      .sort((a, b) => a.rank - b.rank);
    const taught = fresh.slice(0, 6).map((word) => add(word, "teach", "new"));
    taught.forEach((task, index) => {
      const word = words.find((item) => item.id === task.wordId);
      if (word) add(word, checkKind(index, listening), "new");
    });
    if (!tasks.length) return { ...quiz, session: null, feedback: null };
    return {
      ...quiz,
      feedback: null,
      draft: null,
      session: { id: `${now}-${seed}`, tasks, index: 0, startedAt: now },
    };
  }

  function submitTask(quiz, taskId, result, now = Date.now()) {
    const session = quiz.session;
    const task = session?.tasks[session.index];
    if (!task || task.id !== taskId || quiz.events.some((event) => event.taskId === taskId)) return quiz;
    const kind = task.kind === "recall" && result.kind === "choice" ? "choice" : task.kind;
    const measured = kind !== "teach" && result.correct !== null && !result.assisted && !task.retry;
    const records = { ...quiz.records };
    const record = { ...(records[task.wordId] || {}) };
    if (kind === "teach") {
      if (!record.introducedAt) record.introducedAt = now;
    } else if (measured) {
      record.meaning = nextMemory(record.meaning, !!result.correct, now, record.introducedAt);
    }
    records[task.wordId] = record;
    const tasks = session.tasks.slice();
    if (kind !== "teach" && !task.retry && result.correct === false && !result.assisted && tasks.length < 70) {
      tasks.splice(session.index + 1, 0, { ...task, id: `${task.id}-repair`, kind: "teach", origin: "correction", retry: true });
      const retryAt = Math.min(tasks.length, session.index + 4);
      tasks.splice(retryAt, 0, { ...task, id: `${task.id}-retry`, kind: task.kind === "listening" ? "listening" : "recall", origin: "correction", retry: true });
    }
    const events = quiz.events.concat([{
      taskId: task.id,
      wordId: task.wordId,
      kind,
      origin: task.origin,
      at: now,
      correct: result.correct,
      assisted: !!result.assisted,
      retry: !!task.retry,
    }]).slice(-800);
    return {
      ...quiz,
      records,
      events,
      draft: null,
      feedback: {
        taskId: task.id,
        wordId: task.wordId,
        kind,
        correct: result.correct,
        assisted: !!result.assisted,
        skipped: result.correct === null && kind !== "teach",
        response: result.response || "",
        scheduled: measured,
        due: record.meaning?.due ?? null,
      },
      session: { ...session, tasks, index: session.index + 1 },
    };
  }

  function reviewLabel(due, now) {
    const gap = due - now;
    if (!(gap > 0)) return "现在";
    if (gap <= 20 * 60 * 1000) return "约 10 分钟后";
    const days = Math.round(gap / DAY);
    if (days >= 1) return `约 ${days} 天后`;
    return `约 ${Math.max(1, Math.round(gap / 3600000))} 小时后`;
  }

  function clearFeedback(quiz) {
    return { ...quiz, feedback: null };
  }

  const api = {
    QUIZ_KEY,
    DAY,
    seededRandom,
    glossAliases,
    coreGloss,
    gradeRecall,
    meaningChoices,
    emptyQuiz,
    validQuiz,
    loadQuiz,
    saveQuiz,
    nextMemory,
    buildSession,
    submitTask,
    reviewLabel,
    clearFeedback,
  };
  globalThis.SeikatsuQuiz = api;
  return api;
})();
