import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const source = readFileSync(new URL("../web/progress.js", import.meta.url), "utf8");
const sandbox = {};
vm.createContext(sandbox);
vm.runInContext(source, sandbox);
const next = sandbox.SeikatsuProgress.nextIndexAfterMark;
const rows = (ids) => ids.map((id) => ({ id }));

test("a word that stays in the filtered list advances one", () => {
  assert.equal(next(rows(["a", "b", "c"]), 0, "a", rows(["a", "b", "c"])), 1);
});

test("a word that drops out leaves the following word in place", () => {
  assert.equal(next(rows(["a", "b", "c"]), 0, "a", rows(["b", "c"])), 0);
  assert.equal(next(rows(["a", "b", "c"]), 1, "b", rows(["a", "c"])), 1);
});

test("the last word stays when it remains, and does not wrap when it drops", () => {
  assert.equal(next(rows(["a", "b", "c"]), 2, "c", rows(["a", "b", "c"])), 2);
  assert.equal(next(rows(["a", "b", "c"]), 2, "c", rows(["a", "b"])), 1);
});

test("an empty list settles at the start", () => {
  assert.equal(next(rows(["a"]), 0, "a", []), 0);
  assert.equal(next([], 0, "a", []), 0);
});

test("a mismatched id does not advance", () => {
  assert.equal(next(rows(["a", "b"]), 0, "z", rows(["b"])), 0);
});
