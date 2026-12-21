import { test } from "node:test";
import assert from "node:assert/strict";
import { pct, partition } from "../src/format.ts";

test("undefined rates stay distinct from zero", () => {
  assert.equal(pct(null), "—");
  assert.equal(pct(0), "0.0%");
  assert.equal(pct(3 / 4), "75.0%");
});
test("event tabs form a disjoint partition", () => {
  const rows = [{ id: "a" }, { id: "b" }, { id: "c" }];
  assert.deepEqual(partition(["b"], rows, true), [rows[1]]);
  assert.deepEqual(partition(["b"], rows, false), [rows[0], rows[2]]);
});
