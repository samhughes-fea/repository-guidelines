import { test } from "node:test";
import assert from "node:assert/strict";
import { SchemaSet, KINDS } from "../src/validators/schemas.js";
import { makeRepo, fixtures, fixture, clone, realSchema } from "./helpers.js";

const set = new SchemaSet();

test("every kind has a v1 schema that compiles", () => {
  for (const kind of KINDS) {
    assert.ok(set.latest(kind) >= 1, kind);
    assert.ok(set.compile(kind, 1));
  }
});

test("provenance v2 names no author and still accepts v1 as N-1", () => {
  assert.equal(set.latest("provenance"), 2);
  const doc = fixture("provenance", "commit-v2.json");
  assert.deepEqual(set.validate("provenance", doc).errors, []);
  const tagged = { ...doc, tags: { "co-authored-by": ["agent@1.0.0"] } };
  const r = set.validate("provenance", tagged);
  assert.equal(r.ok, false);
  assert.match(r.errors.join("\n"), /tags/);
  assert.deepEqual(set.validate("provenance", fixture("provenance", "commit.json")).errors, []);
});

for (const kind of KINDS) {
  test(`round-trip: every example ${kind} validates, before and after a JSON round-trip`, () => {
    for (const [name, doc] of fixtures(kind)) {
      const r1 = set.validate(kind, doc);
      assert.deepEqual(r1.errors, [], `${name}`);
      const r2 = set.validate(kind, JSON.parse(JSON.stringify(doc)));
      assert.deepEqual(r2.errors, [], `${name} after round-trip`);
    }
  });
}

test("rule 2: a finding without schema_version is rejected", () => {
  const f = fixture("finding", "doc-0001-opaque-name.json");
  delete f.schema_version;
  const r = set.validate("finding", f);
  assert.equal(r.ok, false);
  assert.match(r.errors[0], /schema_version is required/);
});

test("rule 2: an unknown schema_version is rejected", () => {
  for (const v of ["2.0.0", "0.9.0", "1", "v1.0.0", 1]) {
    const f = { ...fixture("finding", "doc-0001-opaque-name.json"), schema_version: v };
    const r = set.validate("finding", f);
    assert.equal(r.ok, false, `accepted ${v}`);
    assert.match(r.errors.join("\n"), /schema_version/);
  }
});

test("rule 2: a minor newer than the validator knows is rejected", () => {
  const f = { ...fixture("finding", "doc-0001-opaque-name.json"), schema_version: "1.4.0" };
  const r = set.validate("finding", f);
  assert.equal(r.ok, false);
  assert.match(r.errors[0], /newer than this validator/);
});

test("rule 2: validators accept N and N-1, and reject N-2", () => {
  // A schema directory with three majors of a toy finding.
  const mk = (major) => ({
    $schema: "https://json-schema.org/draft/2020-12/schema",
    $id: `https://example.invalid/finding/v${major}.json`,
    "x-schema-version": `${major}.0.0`,
    type: "object",
    required: ["schema_version"],
    properties: { schema_version: { type: "string", pattern: `^${major}\\.` } },
  });
  const root = makeRepo({ "finding/v1.json": mk(1), "finding/v2.json": mk(2), "finding/v3.json": mk(3) });
  const s = new SchemaSet(root);
  assert.deepEqual(s.accepted("finding"), [3, 2]);
  assert.equal(s.validate("finding", { schema_version: "3.0.0" }).ok, true, "N");
  assert.equal(s.validate("finding", { schema_version: "2.0.0" }).ok, true, "N-1");
  const old = s.validate("finding", { schema_version: "1.0.0" });
  assert.equal(old.ok, false, "N-2");
  assert.match(old.errors[0], /unknown/);
});

test("finding: structural_ambiguity requires attempted_explanation and why_it_failed", () => {
  const f = fixture("finding", "doc-0002-structural-ambiguity.json");
  delete f.evidence.why_it_failed;
  assert.equal(set.validate("finding", f).ok, false);
  const g = fixture("finding", "doc-0002-structural-ambiguity.json");
  delete g.evidence.attempted_explanation;
  assert.equal(set.validate("finding", g).ok, false);
});

test("finding: circular_dependency requires proposed_break_point", () => {
  const f = fixture("finding", "doc-0003-circular-dependency.json");
  delete f.proposed_break_point;
  assert.equal(set.validate("finding", f).ok, false);
});

test("finding: a judge's finding requires agent and context_acquired", () => {
  for (const field of ["agent", "context_acquired"]) {
    const f = fixture("finding", "doc-0002-structural-ambiguity.json");
    delete f[field];
    assert.equal(set.validate("finding", f).ok, false, field);
  }
});

test("finding: unknown fields are rejected (additions go through a schema change)", () => {
  const f = { ...fixture("finding", "doc-0001-opaque-name.json"), confidence: 0.9 };
  const r = set.validate("finding", f);
  assert.equal(r.ok, false);
  assert.match(r.errors.join("\n"), /confidence/);
});

test("finding: every field in the brief is in the schema", () => {
  const p = realSchema("finding").properties;
  const fields = ["schema_version", "finding_id", "module", "domain", "subclass", "detected_by", "agent", "session_id", "disposition", "resolution_window", "evidence", "context_acquired", "proposed_resolution", "proposed_break_point", "cross_refs", "status", "resolved_by", "severity"];
  for (const f of fields) assert.ok(f in p, f);
  const ev = Object.keys(p.evidence.properties).sort();
  assert.deepEqual(ev, ["artifact_ref", "attempted_explanation", "event_ref", "graph_evidence", "measurement", "mutation_evidence", "why_it_failed"]);
  assert.deepEqual(Object.keys(p.evidence.properties.graph_evidence.properties).sort(), ["authoritative", "extractor", "query", "result"]);
  assert.deepEqual(Object.keys(p.context_acquired.properties).sort(), ["bundle_hash", "query", "summary_source", "tokens"]);
  assert.deepEqual(Object.keys(p.agent.properties).sort(), ["prompt_version", "role", "run_id"]);
  assert.deepEqual(p.proposed_resolution.enum, ["doc_fix", "code_fix", "design_note", "test_fix", "benchmark_add", "regenerate_graph"]);
  assert.deepEqual(p.disposition.enum, ["accepted", "rejected_as_noise", "deferred"]);
  assert.deepEqual(p.resolution_window.enum, ["pre_merge", "post_merge"]);
});

test("scorecard: the disposition breakdown must sum to findings_total", () => {
  const s = fixture("scorecard", "2026-q1.json");
  s.domains.documentation.findings_total = 13;
  const r = set.validate("scorecard", s);
  assert.equal(r.ok, false);
  assert.match(r.errors.join("\n"), /sums to 12/);
});

test("context-bundle: paths may not leave the repository", () => {
  const b = fixture("context-bundle", "module.json");
  b.outbound[0].file = "../secrets.txt";
  assert.equal(set.validate("context-bundle", b).ok, false);
  const c = clone(fixture("context-bundle", "module.json"));
  c.docs[0].file = "/etc/passwd";
  assert.equal(set.validate("context-bundle", c).ok, false);
});

test("policy: the minimal policy is a manifest pin and a scope", () => {
  const p = fixture("policy", "minimal.json");
  delete p.scope;
  assert.equal(set.validate("policy", p).ok, false);
});
