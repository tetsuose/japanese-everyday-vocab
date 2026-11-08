import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const css = readFileSync(new URL("../web/app.css", import.meta.url), "utf8");
const app = readFileSync(new URL("../web/app.js", import.meta.url), "utf8");

test("alternate writing uses one size outside the metadata pills", () => {
  assert.match(app, /class="alt-writes"/);
  assert.match(app, /class="alt-write"/);
  assert.doesNotMatch(app, /class="tag alt-write"/);
  assert.match(app, /class="alt-label">也写</);
  assert.match(app, /class="alt-body"/);
  assert.match(app, /<span class="kana">\$\{segment\.r \? esc\(segment\.r\) : ""\}<\/span>/);
  assert.match(css, /\.alt-write \{\s*display: inline-flex;[\s\S]*?flex-wrap: nowrap;/);
  assert.match(css, /\.alt-write \.alt-label,\s*\.alt-write \.alt-body,\s*\.alt-write \.plain,\s*\.alt-write \.yomi \.base,\s*\.alt-write \.yomi \.roma,\s*\.alt-write \.yomi \.kana \{\s*font-size: 14px;/);
  assert.doesNotMatch(css, /\.tag\.alt-write/);
  assert.match(css, /\.row \.yomi \.base, \.member-row \.yomi \.base, \.rel \.yomi \.base \{ font-size: 20px; \}/);
  assert.match(css, /\.headword \.yomi \.base \{ font-size: 1em; \}/);
  assert.match(css, /\.form-line \.yomi \.base, \.form-sample \.yomi \.base,/);
  assert.match(css, /\.example \.ja \.yomi \.base, \.note \.yomi \.base[\s\S]*font-size: 22px; \}/);
  assert.match(css, /\.quiz-prompt \.yomi \.base \{ font-size: clamp\(36px, 8vw, 64px\); \}/);
  assert.match(readFileSync(new URL("../web/index.html", import.meta.url), "utf8"), /app\.css\?v=/);
});
