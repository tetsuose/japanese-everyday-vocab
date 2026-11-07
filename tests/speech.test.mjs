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

test("slow speech is one continuous utterance, at least 1.5x as long as normal", () => {
  assert.equal(speech.NORMAL_RATE, 1);
  assert.ok(speech.SLOW_RATE >= 0.5, "Safari keeps the previous rate when a later request drops below 0.5");
  assert.ok(speech.SLOW_RATE <= 2 / 3, "slow must be slow enough to hear on a short word");
  const normal = speech.speechPlan(word, "word");
  const slow = speech.speechPlan(word, "word-slow");
  assert.equal(normal.text, "する");
  assert.equal(slow.text, "する");
  assert.equal(normal.text, slow.text);
  assert.equal(slow.text.includes(" "), false);
  assert.equal(normal.rate, speech.NORMAL_RATE);
  assert.equal(slow.rate, speech.SLOW_RATE);
  const durationRatio = normal.rate / slow.rate;
  assert.ok(durationRatio >= 1.5, `duration ratio ${durationRatio}`);
});

test("sentence slow uses the whole example, not a character split", () => {
  const normal = speech.speechPlan(word, "sentence");
  const slow = speech.speechPlan(word, "sentence-slow");
  assert.equal(normal.text, "夜、宿題をする。");
  assert.equal(slow.text, normal.text);
  assert.equal(slow.rate, speech.SLOW_RATE);
  assert.equal(normal.rate / slow.rate >= 1.5, true);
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

test("progress storage key is unchanged", () => {
  const app = readFileSync(new URL("../web/app.js", import.meta.url), "utf8");
  assert.match(app, /const PROGRESS_KEY = "seikatsu-jp-progress-v1"/);
  assert.equal(app.includes("0.72"), false);
  assert.equal(app.includes("0.92"), false);
});
