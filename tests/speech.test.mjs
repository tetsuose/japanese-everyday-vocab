import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const source = readFileSync(new URL("../web/speech.js", import.meta.url), "utf8");
const sandbox = {};
vm.createContext(sandbox);
vm.runInContext(source, sandbox);
const speech = sandbox.SeikatsuSpeech;

const word = {
  speak: "する",
  kana: "する",
  example: { ja: "夜、宿題をする。", zh: "晚上做作业。" },
};

test("study playback is only the slow continuous rate", () => {
  assert.equal(speech.NORMAL_RATE, 1);
  assert.ok(speech.SLOW_RATE >= 0.5, "Safari keeps the previous rate when a later request drops below 0.5");
  assert.ok(speech.SLOW_RATE <= 2 / 3, "slow must be slow enough to hear on a short word");
  const spoken = speech.speechPlan(word, "word");
  const legacySlow = speech.speechPlan(word, "word-slow");
  assert.equal(spoken.text, "する");
  assert.equal(legacySlow.text, "する");
  assert.equal(spoken.text.includes(" "), false);
  assert.equal(spoken.rate, speech.SLOW_RATE);
  assert.equal(legacySlow.rate, speech.SLOW_RATE);
  assert.ok(speech.NORMAL_RATE / speech.SLOW_RATE >= 1.5);
});

test("sentence playback uses the whole example at the slow rate", () => {
  const sentence = speech.speechPlan(word, "sentence");
  const legacy = speech.speechPlan(word, "sentence-slow");
  assert.equal(sentence.text, "夜、宿題をする。");
  assert.equal(legacy.text, sentence.text);
  assert.equal(sentence.rate, speech.SLOW_RATE);
  assert.equal(legacy.rate, speech.SLOW_RATE);
});

test("word text falls back to kana and does not invent pauses", () => {
  const plan = speech.speechPlan({ kana: "ない", example: { ja: "今日は時間がない。" } }, "word-slow");
  assert.equal(plan.text, "ない");
  assert.equal(plan.rate, speech.SLOW_RATE);
});

test("Japanese voice preference avoids the Eddy voice that drops rate", () => {
  const eddy = { name: "Eddy", lang: "ja-JP", localService: true, default: true, voiceURI: "com.apple.eloquence.ja-JP.Eddy" };
  const kyoko = { name: "Kyoko", lang: "ja-JP", localService: true, default: false, voiceURI: "com.apple.voice.compact.ja-JP.Kyoko" };
  const english = { name: "Samantha", lang: "en-US", localService: true, default: true, voiceURI: "en" };
  assert.equal(speech.pickJapaneseVoice([eddy, english, kyoko]), kyoko);
  assert.equal(speech.pickJapaneseVoice([eddy]), eddy);
  assert.equal(speech.pickJapaneseVoice([english]), null);
});

test("rate is assigned after the voice", () => {
  const order = [];
  const utterance = {};
  Object.defineProperty(utterance, "lang", { set(value) { order.push(["lang", value]); } });
  Object.defineProperty(utterance, "voice", { set(value) { order.push(["voice", value.name]); } });
  Object.defineProperty(utterance, "rate", { set(value) { order.push(["rate", value]); } });
  const kyoko = { name: "Kyoko", lang: "ja-JP", localService: true, voiceURI: "kyoko" };
  speech.prepareUtterance(utterance, speech.SLOW_RATE, [kyoko]);
  assert.deepEqual(order, [
    ["lang", "ja-JP"],
    ["voice", "Kyoko"],
    ["rate", speech.SLOW_RATE],
  ]);
});

test("progress storage key is unchanged and the card only offers the two marks", () => {
  const app = readFileSync(new URL("../web/app.js", import.meta.url), "utf8");
  assert.match(app, /const PROGRESS_KEY = "seikatsu-jp-progress-v1"/);
  assert.match(app, /加入生词本/);
  assert.match(app, /data-speak/);
  assert.match(app, /SeikatsuSpeech\.SLOW_RATE/);
  assert.match(app, /SeikatsuProgress\.nextIndexAfterMark/);
  assert.match(app, /playUtterance\(word\.kana, SeikatsuSpeech\.SLOW_RATE/);
  assert.match(app, /slow: draft\.slow/);
  assert.equal(app.includes("0.72"), false);
  assert.equal(app.includes("0.92"), false);
  assert.equal(app.includes("慢一点"), false);
  assert.equal(app.includes("清除标记"), false);
  assert.equal(app.includes("word-slow"), false);
  assert.equal(app.includes("NORMAL_RATE"), false);
  assert.equal(app.includes("rate < 1"), false);
  assert.equal(app.includes("data-set=\"later\""), false);
  assert.equal(app.includes("event.key === \"3\""), false);
});
