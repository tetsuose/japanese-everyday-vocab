import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const context = {};
vm.createContext(context);
vm.runInContext(readFileSync(new URL("../web/quiz.js", import.meta.url), "utf8"), context);
const Quiz = context.SeikatsuQuiz;

const words = ["苹果", "香蕉", "猫", "狗", "桌子", "椅子", "书", "水"].map((gloss, index) => ({
  id: `w${index}`,
  rank: index + 1,
  gloss,
  posLabel: "名词",
}));

assert.equal(Quiz.gradeRecall("做；干", "做"), "correct");
assert.equal(Quiz.gradeRecall("做；干", "不知道"), "unknown");
assert.equal(Quiz.gradeRecall("做；干", "随便写"), "unresolved");
assert.equal(Quiz.coreGloss("苹果；水果"), "苹果");

const choice = Quiz.meaningChoices(words[0], words, 7);
assert.equal(choice.options.length, 4);
assert.equal(new Set(choice.options).size, 4);
assert.equal(choice.options[choice.correctIndex], "苹果");
assert.deepEqual(Quiz.meaningChoices(words[0], words, 7), choice);

const now = Date.parse("2026-11-08T00:00:00Z");
const progress = { w0: "known", w1: "learning" };
let quiz = Quiz.buildSession(words, progress, Quiz.emptyQuiz(), now, 11, true);
assert.equal(quiz.session.tasks.some((task) => task.wordId === "w0"), false);
assert.equal(quiz.session.tasks[0].kind, "teach");
const firstTeach = quiz.session.tasks[0].wordId;
const firstCheck = quiz.session.tasks.findIndex((task) => task.kind !== "teach" && task.wordId === firstTeach);
assert.ok(firstCheck > 1, "a new word is checked after the other introductions");
const resumed = Quiz.buildSession(words, progress, quiz, now + 1000, 99, true);
assert.equal(resumed.session.id, quiz.session.id);
assert.equal(resumed.session.tasks[0].id, quiz.session.tasks[0].id);

quiz = Quiz.submitTask(quiz, quiz.session.tasks[0].id, { correct: null }, now);
assert.equal(quiz.feedback.kind, "teach");
quiz = Quiz.clearFeedback(quiz);
while (quiz.session.tasks[quiz.session.index].kind === "teach") {
  const current = quiz.session.tasks[quiz.session.index];
  quiz = Quiz.clearFeedback(Quiz.submitTask(quiz, current.id, { correct: null }, now));
}
const check = quiz.session.tasks[quiz.session.index];
quiz = Quiz.submitTask(quiz, check.id, { correct: false, kind: check.kind }, now + 1000);
assert.equal(quiz.records[check.wordId].meaning.stage, 0);
assert.equal(quiz.records[check.wordId].meaning.due, now + 1000 + 600000);
assert.equal(quiz.session.tasks[quiz.session.index].kind, "teach");
assert.equal(quiz.session.tasks[quiz.session.index].origin, "correction");
const again = Quiz.submitTask(quiz, check.id, { correct: true }, now + 2000);
assert.equal(again.events.length, quiz.events.length);

const retry = quiz.session.tasks.find((task) => task.retry && task.kind !== "teach");
let cursor = quiz;
while (cursor.session.tasks[cursor.session.index].id !== retry.id) {
  const current = cursor.session.tasks[cursor.session.index];
  cursor = Quiz.clearFeedback(Quiz.submitTask(cursor, current.id, { correct: null }, now + 3000));
}
const before = cursor.records[retry.wordId].meaning.passes;
cursor = Quiz.submitTask(cursor, retry.id, { correct: true, kind: retry.kind }, now + 4000);
assert.equal(cursor.records[retry.wordId].meaning.passes, before);

const memory = Quiz.nextMemory({ stage: 2, due: now, passes: 2, lapses: 0, lastAt: now - 1000, lastResult: true }, true, now, now - Quiz.DAY);
assert.equal(memory.stage, 2);
const nextDay = Quiz.nextMemory(memory, true, now + Quiz.DAY, now);
assert.equal(nextDay.stage, 3);

const storage = new Map();
const store = {
  getItem: (key) => storage.get(key) ?? null,
  setItem: (key, value) => storage.set(key, value),
};
store.setItem("seikatsu-jp-progress-v1", JSON.stringify(progress));
Quiz.saveQuiz(Quiz.emptyQuiz(), store);
assert.equal(store.getItem("seikatsu-jp-progress-v1"), JSON.stringify(progress));
store.setItem(Quiz.QUIZ_KEY, "{");
assert.equal(Quiz.loadQuiz(store).version, 1);
assert.equal(Quiz.validQuiz({ version: 1, records: {}, events: [], session: { tasks: [], index: 2 } }), false);

const app = readFileSync(new URL("../web/app.js", import.meta.url), "utf8");
assert.equal(app.includes("0.72"), false);
assert.equal(app.includes("0.92"), false);
assert.match(app, /seikatsu-jp-progress-v1/);
assert.match(app, /SeikatsuQuiz/);
assert.match(app, /function studyDeck/);
assert.match(app, /const rows = studyDeck\(\)/);
console.log("quiz tests ok");
