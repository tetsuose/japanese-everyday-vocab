import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import test from "node:test";
import vm from "node:vm";

const context = {};
vm.createContext(context);
vm.runInContext(fs.readFileSync(new URL("../web/gojuon.js", import.meta.url), "utf8"), context);
const Kana = context.SeikatsuKana;

const vocab = JSON.parse(fs.readFileSync(new URL("../web/data/vocab.json", import.meta.url), "utf8"));
const forms = JSON.parse(fs.readFileSync(new URL("../web/data/forms.json", import.meta.url), "utf8"));
const compare = JSON.parse(fs.readFileSync(new URL("../web/data/compare.json", import.meta.url), "utf8"));
const lexicon = Kana.buildLexicon(vocab.words);
const byId = new Map(vocab.words.map((word) => [word.id, word]));

function hasKana(text) {
  return /[\u3041-\u3096\u30A1-\u30F6ーゔヴ]/.test(text || "");
}

function prepared(text, prefer) {
  return Kana.prepare([{ t: text }], Kana.withPrefer(lexicon, prefer));
}

function bareKana(segments, prefer) {
  return Kana.prepare(segments, Kana.withPrefer(lexicon, prefer)).filter((segment) => hasKana(segment.t) && !segment.roma && !segment.r);
}

test("romaji matches the pipeline, including chart mora and sokuon", () => {
  const samples = ["あ", "を", "は", "へ", "ん", "がっこう", "あっ", "コーヒー", "しゅ", "じゃ", "ぱ", "ぢ", "づ", "きょう", "げんいん", "はつか", "ついたち", "せいは", "じゅっさい", "てぃ"];
  const raw = execFileSync("python3", ["-c", "import json,sys\nsys.path.insert(0,'pipeline')\nimport readings\nwords=json.load(sys.stdin)\njson.dump([readings.romaji(w) for w in words], sys.stdout, ensure_ascii=False)"], {
    input: JSON.stringify(samples),
    encoding: "utf8",
  });
  assert.deepEqual(samples.map((text) => Kana.romaji(text)), JSON.parse(raw));
});

test("gojuon covers the modern grid and leaves real blanks empty", () => {
  const basic = Kana.sections.find((section) => section.id === "seion");
  const filled = [];
  let blanks = 0;
  for (const section of Kana.sections) {
    for (const line of section.rows) {
      for (const item of line.cells) {
        if (!item) blanks += 1;
        else filled.push(item);
      }
    }
  }
  assert.equal(filled.length, 104);
  assert.equal(blanks, 9);
  assert.equal(basic.rows.find((line) => line.label === "や").cells.filter(Boolean).length, 3);
  assert.equal(basic.rows.find((line) => line.label === "わ").cells.filter(Boolean).map((item) => item.hira).join(""), "わを");
  assert.equal(basic.rows.find((line) => line.label === "ん").cells.filter(Boolean).length, 1);
  const ha = basic.rows.find((line) => line.label === "は").cells[0];
  const he = basic.rows.find((line) => line.label === "は").cells[3];
  const wo = basic.rows.find((line) => line.label === "わ").cells[4];
  assert.equal(ha.roma, "ha");
  assert.equal(he.roma, "he");
  assert.equal(wo.roma, "o");
  assert.equal(ha.speak, "は");
  assert.equal(ha.kata, "ハ");
  assert.equal(wo.kata, "ヲ");
  for (const item of filled) {
    assert.equal(item.speak, item.hira);
    assert.equal(item.kata, Kana.hiraToKata(item.hira));
    assert.equal(item.roma, Kana.romaji(item.hira));
  }
  const html = Kana.gridHtml(basic);
  assert.match(html, /kana-line"><span class="kana-roma">ha<\/span><span class="kana-hira">は<\/span><span class="kana-kata">ハ/);
  assert.doesNotMatch(html, /class="yomi"/);
  assert.match(html, /data-speak="は"/);
  assert.equal((html.match(/is-blank/g) || []).length, 9);
  assert.match(Kana.intro, /0\.6/);
  assert.match(Kana.intro, /不是人工录音/);
  assert.match(Kana.intro, /从左到右/);
  assert.doesNotMatch(Kana.intro, /上面是罗马字/);
  assert.match(Kana.notes.join("\n"), /ha 那一格不是 wa/);
  assert.doesNotMatch(Kana.notes.join("\n"), /上面/);
  assert.match(Kana.notes.join("\n"), /がっこう/);
  assert.match(Kana.notes.join("\n"), /こーひー/);
  assert.match(Kana.notes.join("\n"), /wa/);
  assert.doesNotMatch(Kana.notes.join("\n") + Kana.intro, /哈|啊咿|哦/);
});

test("rendered gaps keep romaji and a kana tier without marking Chinese", () => {
  const coffee = Kana.prepare(byId.get("j1049180").ruby, lexicon)[0];
  assert.equal(coffee.roma, "koohii");
  assert.equal(coffee.r, "こーひー");
  const falling = Kana.prepare(byId.get("j2831062").example.ruby, lexicon);
  const verb = falling.find((segment) => segment.t.includes("っ"));
  assert.equal(verb.t, "ってる");
  assert.equal(verb.roma, "tteru");
  assert.equal(verb.r, undefined);
  const chopped = Kana.prepare([{ t: "やっ", roma: "ya'" }, { t: "て", roma: "te" }, { t: "まがっ", roma: "maga'" }, { t: "て", roma: "te" }], lexicon);
  assert.deepEqual([...chopped.map((segment) => segment.t)], ["やって", "まがって"]);
  assert.deepEqual([...chopped.map((segment) => segment.roma)], ["yatte", "magatte"]);
  const turn = Kana.prepare([{ t: "に", roma: "ni" }, { t: "まがっ", roma: "maga'" }, { t: "て", roma: "te" }], lexicon);
  assert.deepEqual([...turn.map((segment) => segment.t)], ["に", "まがって"]);
  assert.equal(turn[1].roma, "magatte");
  const particle = Kana.prepare([{ t: "は", r: "わ", roma: "wa" }], lexicon)[0];
  assert.equal(particle.roma, "wa");
  assert.equal(particle.r, "わ");
  const plain = prepared("认识了");
  assert.equal(plain.some((segment) => segment.roma || segment.r), false);
  assert.equal(prepared("四月份才读しがつ").some((segment) => segment.t.includes("四") && (segment.roma || segment.r)), false);
  assert.equal(prepared("一个东西ひとつ").some((segment) => segment.t.includes("西") && (segment.roma || segment.r)), false);
  assert.equal(prepared("て形いて").some((segment) => segment.r === "かたち"), false);
  assert.equal(prepared("读音也像あって").some((segment) => segment.t.includes("像") && (segment.roma || segment.r)), false);
  assert.equal(prepared("人用「人」，常用「つ」").some((segment) => segment.t.includes("人") && (segment.roma || segment.r)), false);
  const sweet = prepared("点心「最中」读もなか。这里读さいちゅう。");
  assert.equal(sweet.some((segment) => segment.t === "最中"), false);
  assert.ok(sweet.some((segment) => segment.t.includes("もなか") || segment.roma === "monaka" || segment.t === "も"));
  const month = prepared("四月しがつ，二十号是はつか。");
  assert.ok(month.some((segment) => segment.t === "しがつ" && segment.roma === "shigatsu"));
  assert.ok(month.some((segment) => segment.t === "はつか" && segment.roma === "hatsuka"));
  const zero = prepared("零常说ゼロ，也说れい。") ;
  assert.ok(zero.some((segment) => segment.t === "ゼロ" && segment.r === "ぜろ" && segment.roma === "zero"));
  assert.equal(zero.some((segment) => segment.t === "零"), false);
  const good = byId.get("j1605820");
  const goodRuby = Kana.prepare(good.noteRuby, Kana.withPrefer(lexicon, { [good.word]: good.kana }));
  assert.equal(goodRuby.filter((segment) => segment.t === "いい").length, 2);
  assert.equal(goodRuby.some((segment) => (segment.t || "").includes("用い")), false);
  const chan = byId.get("j1007660");
  const chanRuby = Kana.prepare(chan.noteRuby, Kana.withPrefer(lexicon, { [chan.word]: chan.kana }));
  assert.ok(chanRuby.some((segment) => segment.t === "さん" && segment.roma === "san"));
  const wear = byId.get("j1423000");
  const wearRuby = Kana.prepare(wear.noteRuby, Kana.withPrefer(lexicon, { [wear.word]: wear.kana }));
  assert.ok(wearRuby.some((segment) => segment.t === "被る" && segment.r === "かぶる"));
  assert.ok(wearRuby.some((segment) => segment.t === "穿く" && segment.r === "はく"));
  const street = byId.get("j1432920");
  const streetRuby = Kana.prepare(street.noteRuby, Kana.withPrefer(lexicon, { [street.word]: street.kana }));
  assert.ok(streetRuby.some((segment) => segment.t === "通り" && segment.r === "とおり"));
});

test("stored notes, form copy, and comparison notes no longer leave kana bare", () => {
  for (const word of vocab.words) {
    if (word.noteRuby) {
      const prefer = { [word.word]: word.kana };
      const left = bareKana(word.noteRuby, prefer);
      if (left.length) throw new Error(`${word.id} ${JSON.stringify(left)}`);
    }
    if (word.example && word.example.ruby) {
      const left = bareKana(word.example.ruby);
      if (left.length) throw new Error(`ex ${word.id} ${JSON.stringify(left)} ${word.example.ja}`);
    }
  }
  for (const pack of Object.values(forms)) {
    if (!pack || !pack.items) continue;
    for (const text of [pack.note, ...pack.items.flatMap((item) => [item.usage, item.note, item.sample && item.sample.zh])]) {
      if (!text || !hasKana(text)) continue;
      const left = bareKana([{ t: text }]);
      if (left.length) throw new Error(`form ${JSON.stringify(left)} :: ${text.slice(0, 80)}`);
    }
  }
  const texts = [compare.lead];
  for (const section of compare.sections) {
    texts.push(section.lead, section.example && section.example.zh, section.example2 && section.example2.zh);
    for (const row of section.rows || []) texts.push(row.note);
    for (const item of section.items || []) {
      texts.push(item.zh, item.altNote, item.writeNote, item.example && item.example.zh);
    }
  }
  for (const text of texts) {
    if (!text || !hasKana(text)) continue;
    const left = bareKana([{ t: String(text) }]);
    if (left.length) throw new Error(`cmp ${JSON.stringify(left)} :: ${String(text).slice(0, 80)}`);
  }
});

test("the page renders those paths and does not reveal a listening prompt", () => {
  const app = fs.readFileSync(new URL("../web/app.js", import.meta.url), "utf8");
  const html = fs.readFileSync(new URL("../web/index.html", import.meta.url), "utf8");
  const css = fs.readFileSync(new URL("../web/app.css", import.meta.url), "utf8");
  assert.match(app, /mixedHtml\(row\.note, true\)/);
  assert.match(app, /mixedHtml\(section\.lead \|\| "", true\)/);
  assert.match(app, /mixedHtml\(item\.usage \|\| "", visible\)/);
  assert.match(app, /mixedHtml\(data\.lead, true\)/);
  assert.match(app, /class="kana"/);
  assert.match(app, /task\.kind === "listening" && !draft\.revealed && !draft\.fallback \? ""/);
  assert.match(app, /yomi bare/);
  assert.match(app, /state\.view === "kana"/);
  assert.match(html, /data-view="kana">五十音/);
  assert.match(html, /gojuon\.js\?v=20261108-kana3/);
  assert.match(css, /\.kana-chart/);
  assert.match(css, /\.kana-line \{\s*display: inline-flex;\s*flex-direction: row;/);
  assert.match(css, /\.kana-hira \{ font-size: 32px;/);
  assert.match(css, /\.yomi \{\s*display: inline-flex;\s*flex-direction: column;/);
  assert.doesNotMatch(css, /\.kana-cell \.yomi \.roma \{ font-size: 10px;/);
  assert.match(css, /\.kana-cell\.is-blank/);
  assert.match(fs.readFileSync(new URL("../web/speech.js", import.meta.url), "utf8"), /const SLOW_RATE = 0\.6/);
});
