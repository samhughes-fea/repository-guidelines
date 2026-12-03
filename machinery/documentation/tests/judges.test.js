import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { SpeculativeReadError } from "@devloop/contracts";
import { runJudge, loadJudge, checkFinding } from "../index.js";
import { exampleTree, graphOf, HAVE_EXAMPLE, REPO_ROOT } from "./helpers.js";

const skip = !HAVE_EXAMPLE && "no worked example";
const SCOPE = "src/ledger/reconcile.py";

/** A mock model: runs a script against the tools it is given and returns its output. */
const mock = (script) => {
  const calls = [];
  return {
    calls,
    async run(input) {
      calls.push(input);
      return script(input);
    },
  };
};

const ambiguity = (bundle) => ({
  module: SCOPE,
  subclass: "structural_ambiguity",
  severity: "medium",
  proposed_resolution: "design_note",
  evidence: {
    attempted_explanation: "reconcile pairs entries with lines, except when exporting.",
    why_it_failed: "Match.total_minor is exact or rounded depending on a flag the Match does not record.",
    graph_evidence: { query: "inbound(ledger.reconcile._round_totals)", result: bundle.inbound.filter((e) => e.to.endsWith("_round_totals")), extractor: "python-deps@0.1.0", authoritative: true },
  },
});

test("doc-auditor v1 carries the graphify protocol verbatim from the brief", () => {
  const brief = readFileSync(join(REPO_ROOT, "START_HERE.md"), "utf8");
  const quoted = brief
    .split("\n")
    .filter((l) => l.startsWith("> ") && /Before reasoning about anything|Do not rationalise vague prose/.test(l))
    .map((l) => l.slice(2));
  assert.equal(quoted.length, 2);
  const prompt = loadJudge("doc-auditor").prompt;
  for (const q of quoted) assert.ok(prompt.includes(q), q.slice(0, 40));
});

test("the tool surface is exactly graphify and read, from tools.json", { skip }, async () => {
  for (const judge of ["doc-auditor", "name-proposer"]) {
    const m = mock(() => ({}));
    await runJudge({ judge, graph: graphOf(exampleTree()), scope: SCOPE, model: m });
    assert.deepEqual(Object.keys(m.calls[0].tools).sort(), ["graphify", "read"]);
  }
});

test("protocol: the judge reads only files the bundle surfaced", { skip }, async () => {
  const tree = exampleTree();
  const m = mock(({ bundle, tools }) => {
    // A surfaced file (an outbound dependency) is readable.
    const dep = bundle.outbound.find((e) => e.file.endsWith("accounts.py")).file;
    assert.match(tools.read(dep), /class Account/);
    // export.py calls into reconcile, but only via inbound: not surfaced, refused.
    assert.throws(() => tools.read("src/ledger/export.py"), SpeculativeReadError);
    // A speculative path is refused too.
    assert.throws(() => tools.read("src/ledger/misc/audit.py"), SpeculativeReadError);
    // Narrower graphify, then the file is surfaced and readable (protocol step 4).
    tools.graphify("src/ledger/export.py", { max_tokens: 8000 });
    assert.match(tools.read("src/ledger/export.py"), /def to_json/);
    return { findings: [ambiguity(bundle)] };
  });
  const r = await runJudge({ judge: "doc-auditor", graph: graphOf(tree), scope: SCOPE, model: m, runId: "test-1" });
  assert.deepEqual(r.log.refused, ["src/ledger/export.py", "src/ledger/misc/audit.py"]);
  assert.deepEqual(r.log.reads, ["src/ledger/accounts.py", "src/ledger/export.py"]);
  assert.equal(r.log.graphify.length, 2);
  assert.deepEqual(r.refused, []);
  const [f] = r.findings;
  assert.equal(f.detected_by, "judge:doc-auditor@1.0.0");
  assert.deepEqual(f.agent, { role: "auditor", prompt_version: "doc-auditor@v1", run_id: "test-1" });
  assert.equal(f.context_acquired.bundle_hash, r.log.graphify[0].bundle_hash);
  assert.equal(f.disposition, undefined);
  assert.deepEqual(checkFinding(f), []);
});

test("protocol: an over-budget bundle files context_bloat and the model is never called", { skip }, async () => {
  const m = mock(() => {
    throw new Error("must not be called");
  });
  const r = await runJudge({ judge: "doc-auditor", graph: graphOf(exampleTree()), scope: "src/ledger", model: m, policy: { context: { budget_tokens: 100 } } });
  assert.equal(m.calls.length, 0);
  assert.equal(r.stopped, "over_budget");
  assert.equal(r.findings[0].subclass, "context_bloat");
  assert.ok(r.findings[0].evidence.measurement.value > 100);
  assert.deepEqual(checkFinding(r.findings[0]), []);
});

test("a judge finding needs deterministic evidence, an allowed class and an acquired scope", { skip }, async () => {
  const m = mock(({ bundle }) => ({
    findings: [
      { ...ambiguity(bundle), evidence: { attempted_explanation: "a", why_it_failed: "b" } }, // words only
      { ...ambiguity(bundle), subclass: "boundary_leak" }, // a detector's class
      { ...ambiguity(bundle), module: "src/ledger/misc/audit.py" }, // in no bundle
      { ...ambiguity(bundle), evidence: { ...ambiguity(bundle).evidence, why_it_failed: undefined } }, // emit-finding refuses
    ],
  }));
  const r = await runJudge({ judge: "doc-auditor", graph: graphOf(exampleTree()), scope: SCOPE, model: m });
  assert.equal(r.findings.length, 0);
  const why = r.refused.map((x) => x.problems.join(" | "));
  assert.match(why[0], /no deterministic evidence/);
  assert.match(why[1], /may not file boundary_leak/);
  assert.match(why[2], /in no bundle this run acquired/);
  assert.match(why[3], /why_it_failed/);
});

test("name-proposer: renames only", { skip }, async () => {
  const m = mock(() => ({
    proposals: [
      { from: "ledger.reconcile._round_totals", to: "round_to_whole_units", reason: "says what it does" },
      { from: "ledger.reconcile.reconcile", to: "ledger.matching.reconcile" }, // a move
      { from: "ledger.reconcile.Match", to: "MatchResult", split_into: ["Pairs", "Totals"] }, // structural
      { from: "ledger.misc.audit.proc", to: "filter_records" }, // not in the bundle
      { from: "ledger.reconcile._amount_in", to: "do" }, // not descriptive
    ],
    findings: [{ module: SCOPE, subclass: "opaque_name", evidence: { measurement: { metric: "x", value: 1 } } }],
  }));
  const r = await runJudge({ judge: "name-proposer", graph: graphOf(exampleTree()), scope: SCOPE, model: m });
  assert.deepEqual(r.proposals, [{ from: "ledger.reconcile._round_totals", to: "round_to_whole_units", reason: "says what it does" }]);
  assert.equal(r.findings.length, 0);
  const why = r.refused.map((x) => x.problems.join(" | "));
  assert.match(why[0], /may not file opaque_name/);
  assert.match(why[1], /not a bare name/);
  assert.match(why[2], /not a rename/);
  assert.match(why[3], /in no bundle/);
  assert.match(why[4], /not descriptive/);
});

test("doc-auditor may not propose renames", { skip }, async () => {
  const m = mock(() => ({ proposals: [{ from: "ledger.reconcile.reconcile", to: "match_entries" }] }));
  const r = await runJudge({ judge: "doc-auditor", graph: graphOf(exampleTree()), scope: SCOPE, model: m });
  assert.deepEqual(r.proposals, []);
  assert.match(r.refused[0].problems[0], /does not propose renames/);
});
