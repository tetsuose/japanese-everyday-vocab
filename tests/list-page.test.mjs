import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const app = readFileSync(new URL("../web/app.js", import.meta.url), "utf8");
const start = app.indexOf("function listBounds");
const end = app.indexOf("function resetListPage");
const context = {};
vm.runInNewContext(`${app.slice(start, end)}\nthis.listBounds = listBounds;\nthis.listPageItems = listPageItems;`, context);

const { listBounds, listPageItems } = context;
const plain = (value) => JSON.parse(JSON.stringify(value));

test("pages of 80 keep order, clamp, and the last partial page", () => {
  assert.deepEqual(plain(listBounds(0, 4, 80)), { page: 1, pages: 0, start: 0, end: 0, total: 0, from: 0, to: 0 });
  assert.deepEqual(plain(listBounds(80, 1, 80)), { page: 1, pages: 1, start: 0, end: 80, total: 80, from: 1, to: 80 });
  assert.deepEqual(plain(listBounds(81, 2, 80)), { page: 2, pages: 2, start: 80, end: 81, total: 81, from: 81, to: 81 });
  assert.deepEqual(listBounds(2909, 37, 80).page, 37);
  const last = listBounds(2909, 99, 80);
  assert.equal(last.pages, 37);
  assert.equal(last.page, 37);
  assert.equal(last.from, 2881);
  assert.equal(last.to, 2909);
  assert.equal(last.end - last.start, 29);
  const middle = listBounds(2909, 10, 80);
  assert.equal(middle.from, 721);
  assert.equal(middle.to, 800);
  const seen = [];
  for (let page = 1; page <= last.pages; page += 1) {
    const bounds = listBounds(2909, page, 80);
    seen.push([bounds.from, bounds.to]);
  }
  assert.equal(seen[0][0], 1);
  assert.equal(seen.at(-1)[1], 2909);
  for (let index = 1; index < seen.length; index += 1) {
    assert.equal(seen[index][0], seen[index - 1][1] + 1);
  }
});

test("page numbers stay compact and use ellipses away from the ends", () => {
  assert.deepEqual(plain(listPageItems(1, 0)), []);
  assert.deepEqual(plain(listPageItems(1, 1)), [1]);
  assert.deepEqual(plain(listPageItems(1, 36)), [1, 2, 3, null, 36]);
  assert.deepEqual(plain(listPageItems(18, 36)), [1, null, 17, 18, 19, null, 36]);
  assert.deepEqual(plain(listPageItems(36, 36)), [1, null, 34, 35, 36]);
  assert.deepEqual(plain(listPageItems(2, 5)), [1, 2, 3, null, 5]);
});
