import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { checkFinding, emitFindings, newFindings } from "../index.js";
import { WORKED_EXAMPLE, HAVE_EXAMPLE, tmp, exampleTree, move } from "./helpers.js";

const CLI = fileURLToPath(new URL("../bin/cli.js", import.meta.url));
const skip = !HAVE_EXAMPLE && "no worked example";
const example = (id) => JSON.parse(readFileSync(join(WORKED_EXAMPLE, "findings", `${id}.json`), "utf8"));
const without = (obj, path) => {
  const copy = structuredClone(obj);
  const keys = path.split(".");
  const last = keys.pop();
  delete keys.reduce((o, k) => o[k], copy)[last];
  return copy;
};

test("the worked example's findings are emit-ready", { skip }, () => {
  for (const id of ["doc-0001", "doc-0002", "doc-0003", "doc-0004", "doc-0005"]) assert.deepEqual(checkFinding(example(id)), [], id);
});

test("refuses a finding without context_acquired", { skip }, () => {
  const p = checkFinding(without(example("doc-0003"), "context_acquired"));
  assert.ok(p.some((x) => /context_acquired is missing/.test(x)));
});

test("refuses structural_ambiguity without attempted_explanation or why_it_failed", { skip }, () => {
  for (const k of ["attempted_explanation", "why_it_failed"]) {
    const p = checkFinding(without(example("doc-0004"), `evidence.${k}`));
    assert.ok(p.some((x) => x.includes(k)), k);
  }
});

test("refuses circular_dependency without proposed_break_point", { skip }, () => {
  const f = { ...example("doc-0003"), subclass: "circular_dependency" };
  assert.ok(checkFinding(f).some((x) => /proposed_break_point/.test(x)));
  assert.deepEqual(checkFinding({ ...f, proposed_break_point: { from: "ledger.a", to: "ledger.b" } }), []);
});

test("refuses schema failures and LLM-only evidence", { skip }, () => {
  assert.ok(checkFinding({ ...example("doc-0001"), schema_version: "9.0.0" }).length);
  assert.ok(checkFinding({ ...example("doc-0001"), severity: "huge" }).length);
  const llm = { ...example("doc-0001"), evidence: { graph_evidence: { query: "q", extractor: "llm:summary", authoritative: false } } };
  assert.ok(checkFinding(llm).length);
  assert.deepEqual(checkFinding(null), ["not a JSON object"]);
});

test("a batch is all or nothing: one bad finding writes none", { skip }, () => {
  const store = tmp();
  const r = emitFindings([example("doc-0001"), without(example("doc-0002"), "context_acquired")], store);
  assert.deepEqual(r.written, []);
  assert.deepEqual(r.refused.map((x) => x.finding_id), ["doc-0002"]);
  assert.deepEqual(readdirSync(store), []);
});

test("writes a valid batch, is idempotent, and never overwrites a different finding", { skip }, () => {
  const store = join(tmp(), ".docs-findings");
  const batch = [example("doc-0001"), example("doc-0004")];
  assert.equal(emitFindings(batch, store).written.length, 2);
  assert.deepEqual(readdirSync(store).sort(), ["doc-0001.json", "doc-0004.json"]);
  assert.deepEqual(emitFindings(batch, store).refused, []);
  const changed = { ...example("doc-0001"), severity: "high" };
  assert.ok(emitFindings([changed], store).refused[0].problems.some((p) => /not overwritten/.test(p)));
  assert.ok(emitFindings([example("doc-0005"), example("doc-0005")], store).refused[0].problems.some((p) => /twice/.test(p)));
});

test("the CLI exits 1 and writes nothing when it refuses", { skip }, () => {
  const dir = tmp();
  const good = join(dir, "good.json");
  const bad = join(dir, "bad.json");
  writeFileSync(good, JSON.stringify(example("doc-0003")));
  writeFileSync(bad, JSON.stringify(without(example("doc-0004"), "evidence.why_it_failed")));
  const store = join(dir, "store");
  let code = 0;
  let stderr = "";
  try {
    execFileSync("node", [CLI, "emit-finding", good, bad, "--store", store], { encoding: "utf8", stdio: "pipe" });
  } catch (e) {
    code = e.status;
    stderr = e.stderr;
  }
  assert.equal(code, 1);
  assert.match(stderr, /refused doc-0004: structural_ambiguity needs evidence\.why_it_failed/);
  assert.equal(existsSync(store), false);
  execFileSync("node", [CLI, "emit-finding", good, "--store", store], { stdio: "pipe" });
  assert.deepEqual(readdirSync(store), ["doc-0003.json"]);
});

test("detect --store files only what the store does not hold, numbered after it", { skip }, () => {
  const tree = exampleTree();
  const store = join(tree, ".docs-findings");
  const run = () => JSON.parse(execFileSync("node", [CLI, "detect", tree, "--no-history", "--store", store], { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] }));
  const first = run();
  assert.ok(first.findings.length > 10);
  assert.equal(readdirSync(store).length, first.findings.length);
  // A second run finds the same things and files nothing new.
  assert.deepEqual(run().findings, []);
  // A new problem is filed after the highest ID already held.
  writeFileSync(join(tree, "src/ledger/helpers.py"), "def stamp_entry(entry: str) -> str:\n    return entry\n");
  const third = run().findings;
  assert.ok(third.length > 0);
  assert.ok(third.some((f) => f.subclass === "generic_bucket" && f.module === "src/ledger/helpers.py"));
  assert.equal(third[0].finding_id, `doc-${String(first.findings.length + 1).padStart(4, "0")}`);
});

test("newFindings keeps a dismissed finding dismissed", { skip }, () => {
  const store = tmp();
  const held = { ...example("doc-0003"), finding_id: "doc-0042", disposition: "rejected_as_noise" };
  writeFileSync(join(store, "doc-0042.json"), JSON.stringify(held));
  const again = { ...example("doc-0003"), finding_id: "doc-0001", detected_by: "detector:graph/hierarchy-conformance@0.9.0" };
  assert.deepEqual(newFindings([again], store), []);
  const other = { ...example("doc-0001") };
  assert.deepEqual(newFindings([other], store).map((f) => f.finding_id), ["doc-0043"]);
});

test("detect reads its sources and docs from the policy's scope", { skip }, () => {
  const tree = exampleTree();
  move(tree, "src", "lib");
  writeFileSync(join(tree, "policy.yml"), 'schema_version: "1.0.0"\nmanifest: "2027-q1"\nscope:\n  modules: ["lib/**"]\n  docs_root: docs\n');
  const out = JSON.parse(execFileSync("node", [CLI, "detect", tree, "--no-history", "--policy", join(tree, "policy.yml")], { encoding: "utf8" }));
  assert.ok(out.findings.some((f) => f.subclass === "boundary_leak" && f.module === "lib/ledger/export.py"));
  const none = JSON.parse(execFileSync("node", [CLI, "detect", tree, "--no-history"], { encoding: "utf8" }));
  assert.deepEqual(none.findings, []);
});
