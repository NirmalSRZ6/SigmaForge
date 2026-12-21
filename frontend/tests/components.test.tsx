import React from "react";
import assert from "node:assert/strict";
import { test } from "node:test";
import { renderToStaticMarkup as render } from "react-dom/server";
import { Matrix } from "../src/Lab";
import { Badge, Pages, Select } from "../src/common";
import { Feedback } from "../src/Rules";

test("matrix displays true zero and undefined distinctly", () => {
  const html = render(
    React.createElement(Matrix, {
      metrics: { tp: 3, fp: 1, tn: 6, fn: 0, accuracy: 0.9, recall: 1, fpr: 1 / 7, fnr: 0, f1: null },
    }),
  );
  for (const phrase of ["TP 3", "FN 0", "90.0%", "14.3%", "0.0%", "—"]) assert(html.includes(phrase));
  assert.match(render(<Matrix metrics={null} />), /unavailable/);
});
test("feedback escapes untrusted display text and separates engine support", () => {
  const html = render(
    <Feedback
      check={{
        structure: "accepted",
        local: false,
        valid: false,
        errors: ["<training>"],
        warnings: [],
        advice: "Review",
        supported: "maps",
        unsupported: "pipes",
      }}
    />,
  );
  assert(html.includes("&lt;training&gt;") && html.includes("accepted") && html.includes("unavailable"));
});
test("pages, labels and severity render accessible states", () => {
  assert.match(render(<Pages items={[]} render={String} />), /No records/);
  assert.match(
    render(<Select label="Source" options={["SSH"]} value="SSH" change={() => {}} />),
    /aria-label="Source"/,
  );
  assert.match(render(<Badge value="critical" />), /badge critical/);
});
