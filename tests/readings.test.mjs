import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const data = JSON.parse(readFileSync(new URL("../web/data/vocab.json", import.meta.url), "utf8"));
const app = readFileSync(new URL("../web/app.js", import.meta.url), "utf8");
const html = readFileSync(new URL("../web/index.html", import.meta.url), "utf8");

const KANJI = /[\u4e00-\u9fff]/;
const KANA = /[\u3040-\u30ff]/;

function surface(segments) {
  return (segments || []).map((segment) => segment.t).join("");
}

function bareKanji(segments) {
  return (segments || []).filter((segment) => KANJI.test(segment.t) && !segment.r);
}

test("study settings default to showing readings and keep the progress key", () => {
  assert.match(app, /const PROGRESS_KEY = "seikatsu-jp-progress-v1"/);
  assert.match(app, /showReading: saved\.showReading == null \? true : Boolean\(saved\.showReading\)/);
  assert.match(html, /显示读音/);
  assert.match(html, /遮住读音/);
  assert.equal(app.includes("0.72"), false);
  assert.equal(app.includes("0.92"), false);
});

test("every headword, example, and group keeps its surface and a reading", () => {
  assert.equal(data.words.length, 8000);
  assert.equal(data.groups.length, 91);
  assert.equal(data.meta.coreSize, 3000);
  assert.ok(data.meta.reading);
  const ids = new Set();
  let headKanji = 0;
  let exampleKanji = 0;
  for (const word of data.words) {
    assert.equal(ids.has(word.id), false);
    ids.add(word.id);
    assert.equal(typeof word.rank, "number");
    assert.ok(word.gloss);
    assert.ok(word.kana);
    assert.ok(word.romaji);
    assert.equal(surface(word.ruby), word.word);
    assert.equal(bareKanji(word.ruby).length, 0);
    if (KANJI.test(word.word)) {
      headKanji += 1;
      assert.ok(word.ruby.some((segment) => segment.r));
    }
    assert.equal(surface(word.example.ruby), word.example.ja);
    assert.ok(word.example.zh);
    assert.ok(word.example.romaji);
    assert.equal(bareKanji(word.example.ruby).length, 0);
    if (KANJI.test(word.example.ja)) exampleKanji += 1;
    if (word.note) assert.equal(surface(word.noteRuby), word.note);
    for (const pieces of word.kanjiAltRuby || []) {
      assert.equal(bareKanji(pieces).length, 0);
    }
    for (const roma of word.kanaAltRomaji || []) assert.ok(roma);
  }
  assert.ok(headKanji > 1000);
  assert.ok(exampleKanji > 1000);
  for (const group of data.groups) {
    assert.ok(group.wordIds.length >= 2);
    assert.equal(surface(group.titleRuby), group.title);
    assert.equal(surface(group.noteRuby), group.note || "");
    if (KANA.test(group.title)) assert.ok(group.titleRomaji);
    for (const line of group.lines || []) {
      assert.equal(surface(line.ruby), line.ja);
      assert.equal(bareKanji(line.ruby).length, 0);
      assert.equal(KANJI.test(line.speak || ""), false);
    }
    for (const phrase of group.phrases || []) {
      assert.equal(surface(phrase.ruby), phrase.word);
      assert.equal(bareKanji(phrase.ruby).length, 0);
      assert.equal(surface(phrase.example.ruby), phrase.example.ja);
      assert.equal(bareKanji(phrase.example.ruby).length, 0);
      assert.equal(surface(phrase.plain.ruby), phrase.plain.ja);
      assert.equal(bareKanji(phrase.plain.ruby).length, 0);
      if (phrase.note) assert.equal(surface(phrase.noteRuby), phrase.note);
    }
    for (const card of group.supplements || []) {
      assert.equal(card.phrase, true);
      assert.equal(typeof card.rank, "undefined");
      assert.equal(surface(card.ruby), card.word);
      assert.equal(bareKanji(card.ruby).length, 0);
      assert.equal(surface(card.example.ruby), card.example.ja);
      assert.equal(surface(card.plain.ruby), card.plain.ja);
      assert.equal(surface(card.noteRuby), card.note);
    }
  }
});

test("known readings stay contextual", () => {
  const byWord = new Map(data.words.map((word) => [word.word, word]));
  assert.equal(byWord.get("今日").romaji, "kyou");
  assert.equal(byWord.get("学校").romaji, "gakkou");
  assert.equal(byWord.get("原因").romaji, "gen'in");
  assert.equal(byWord.get("コーヒー").romaji, "koohii");
  assert.equal(byWord.get("あっ").romaji, "a'");
  assert.equal(byWord.get("こんにちは").romaji, "konnichiwa");
  assert.equal(byWord.get("こんばんは").romaji, "konbanwa");
  assert.equal(byWord.get("では").romaji, "dewa");
  assert.equal(byWord.get("制覇").romaji, "seiha");
  assert.equal(byWord.get("コーヒー").ruby[0].roma, "koohii");
  assert.equal(byWord.get("今日").ruby[0].roma, "kyou");
  assert.equal(data.words.some((word) => word.romaji.includes("konnichiha") || word.example.romaji.includes("konnichiha")), false);
  assert.equal(byWord.get("見る").ruby.map((segment) => segment.r || segment.t).join(""), "みる");
  const today = byWord.get("今日").example;
  assert.match(today.romaji, /kyou wa gakkou/);
  assert.ok(today.ruby.some((segment) => segment.t === "は" && segment.r === "わ"));
  assert.ok(today.ruby.some((segment) => segment.t === "学校" && segment.r === "がっこう"));
});
