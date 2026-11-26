import { test } from "node:test";
import assert from "node:assert/strict";
import { checkCompat } from "../src/validators/compat.js";
import { checkPublished } from "../src/validators/published.js";
import { KINDS } from "../src/validators/schemas.js";
import { realSchema, clone, makeRepo, writeFiles, sh } from "./helpers.js";

const bump = (s, v = "1.1.0") => ({ ...s, "x-schema-version": v });

test("rule 1: an unchanged schema is compatible", () => {
  for (const kind of KINDS) {
    const s = realSchema(kind);
    assert.deepEqual(checkCompat(s, clone(s)).breaking, [], kind);
  }
});

test("rule 1: removing a field fails", () => {
  const old = realSchema("finding");
  const next = bump(clone(old));
  delete next.properties.severity;
  next.required = next.required.filter((r) => r !== "severity");
  const { breaking } = checkCompat(old, next);
  assert.ok(breaking.some((b) => b === "/severity removed"), breaking.join("\n"));
});

test("rule 1: removing a nested field fails", () => {
  const old = realSchema("finding");
  const next = bump(clone(old));
  delete next.properties.evidence.properties.graph_evidence.properties.authoritative;
  const { breaking } = checkCompat(old, next);
  assert.ok(breaking.some((b) => b.includes("graph_evidence/authoritative removed")));
});

test("rule 1: an optional field with a default, plus a minor bump, is additive", () => {
  const old = realSchema("finding");
  const next = bump(clone(old));
  next.properties.confidence_band = { enum: ["low", "high"], default: "low" };
  const r = checkCompat(old, next);
  assert.deepEqual(r.breaking, []);
  assert.deepEqual(r.additive, ["/confidence_band added"]);
});

test("rule 1: a new field without a default fails", () => {
  const old = realSchema("finding");
  const next = bump(clone(old));
  next.properties.confidence_band = { enum: ["low", "high"] };
  assert.ok(checkCompat(old, next).breaking.some((b) => b.includes("without a default")));
});

test("rule 1: an additive change without a minor bump fails", () => {
  const old = realSchema("finding");
  const next = clone(old);
  next.properties.confidence_band = { enum: ["low", "high"], default: "low" };
  assert.ok(checkCompat(old, next).breaking.some((b) => b.includes("without a version bump")));
});

test("rule 1: making a field required, removing an enum value, or tightening a bound fails", () => {
  const old = realSchema("finding");
  const a = bump(clone(old));
  a.required.push("session_id");
  assert.ok(checkCompat(old, a).breaking.some((b) => b === "/session_id became required"));
  const b = bump(clone(old));
  b.properties.severity.enum = ["low", "medium", "high", "critical"];
  assert.ok(checkCompat(old, b).breaking.some((x) => x.includes('enum value "info" removed')));
  const c = bump(clone(old));
  c.properties.context_acquired.properties.tokens.minimum = 1;
  assert.ok(checkCompat(old, c).breaking.some((x) => x.includes("minimum tightened")));
});

test("rule 1: changing the major in place fails (it belongs in v2.json)", () => {
  const old = realSchema("policy");
  const next = bump(clone(old), "2.0.0");
  assert.ok(checkCompat(old, next).breaking.some((b) => b.includes("major changed in place")));
});

test("rule 1: against git, a published schema may not lose a field or be deleted", () => {
  const finding = realSchema("finding");
  const policy = realSchema("policy");
  const root = makeRepo({ "framework/schemas/finding/v1.json": finding, "framework/schemas/policy/v1.json": policy }, { git: true });
  sh(root, "tag", "contracts-v0.1.0");
  assert.deepEqual(checkPublished(root, "contracts-v0.1.0").problems, []);

  const next = bump(clone(finding));
  delete next.properties.cross_refs;
  writeFiles(root, { "framework/schemas/finding/v1.json": next });
  sh(root, "rm", "-q", "framework/schemas/policy/v1.json");
  const { problems, compared } = checkPublished(root, "contracts-v0.1.0");
  assert.equal(compared, 2);
  assert.ok(problems.some((p) => p.includes("/cross_refs removed")), problems.join("\n"));
  assert.ok(problems.some((p) => p.includes("policy/v1.json: published") && p.includes("deleted")));
});
