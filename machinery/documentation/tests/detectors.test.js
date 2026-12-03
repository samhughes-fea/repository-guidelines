import { test } from "node:test";
import assert from "node:assert/strict";
import { runDetectors, brokenRefs, checkFinding, signals } from "../index.js";
import { exampleTree, graphOf, write, move, edit, HAVE_EXAMPLE } from "./helpers.js";

const skip = !HAVE_EXAMPLE && "no worked example";
const row = (f) => `${f.detected_by.split(/[:@]/)[1]} ${f.subclass} ${f.module}`;

test("on the worked example the detectors file exactly the expected findings", { skip }, () => {
  const { findings } = runDetectors(graphOf(exampleTree()));
  assert.deepEqual(findings.map(row), [
    // coverage: the reference docs cover accounts and reconcile only
    "coverage doc_stale src/ledger/accounts.py",
    "coverage doc_stale src/ledger/export.py",
    "coverage doc_stale src/ledger/misc/audit.py",
    "coverage doc_stale src/ledger/misc/calendar.py",
    "coverage doc_stale src/ledger/misc/csvio.py",
    "coverage doc_stale src/ledger/misc/fx.py",
    "coverage doc_stale src/ledger/utils.py",
    // naming: the two buckets (Phase 4's doc-0001, doc-0002), the inferred proc,
    // the two-letter fx, and the modules no test mirrors
    "naming generic_bucket src/ledger/misc",
    "naming generic_bucket src/ledger/utils.py",
    "naming summary_unavailable src/ledger/misc/audit.py",
    "naming opaque_name src/ledger/misc/fx.py",
    "naming test_mirror_missing src/ledger/export.py",
    "naming test_mirror_missing src/ledger/misc/audit.py",
    "naming test_mirror_missing src/ledger/misc/calendar.py",
    "naming test_mirror_missing src/ledger/misc/csvio.py",
    "naming test_mirror_missing src/ledger/misc/fx.py",
    "naming test_mirror_missing src/ledger/utils.py",
    // layout: Phase 4's doc-0003 and doc-0002
    "layout boundary_leak src/ledger/export.py",
    "layout flat_namespace src/ledger/misc",
  ]);
  const leak = findings.find((f) => f.subclass === "boundary_leak");
  assert.equal(leak.evidence.graph_evidence.result[0].symbol, "ledger.reconcile._round_totals");
  assert.deepEqual(findings.find((f) => f.subclass === "summary_unavailable").evidence.graph_evidence.result.nodes, ["ledger.misc.audit.proc"]);
});

test("every detector finding is emit-ready: schema-valid, untriaged, with context_acquired", { skip }, () => {
  const { findings } = runDetectors(graphOf(exampleTree()));
  assert.ok(findings.length > 0);
  for (const f of findings) {
    assert.deepEqual(checkFinding(f), [], f.finding_id);
    assert.equal(f.disposition, undefined);
    assert.match(f.context_acquired.bundle_hash, /^sha256:[0-9a-f]{64}$/);
  }
  assert.deepEqual(findings.map((f) => f.finding_id).slice(0, 3), ["doc-0001", "doc-0002", "doc-0003"]);
});

test("detectors are deterministic: two runs give identical findings", { skip }, () => {
  const a = runDetectors(graphOf(exampleTree()));
  const b = runDetectors(graphOf(exampleTree()));
  assert.deepEqual(a, b);
});

test("the fixes clear their findings", { skip }, () => {
  const tree = exampleTree();
  move(tree, "src/ledger/utils.py", "src/ledger/money.py");
  for (const f of ["src/ledger/accounts.py", "src/ledger/export.py", "src/ledger/misc/csvio.py"]) edit(tree, f, [["utils import", "money import"]]);
  const rows = runDetectors(graphOf(tree)).findings.map(row);
  assert.ok(!rows.includes("naming generic_bucket src/ledger/utils.py"));
  assert.ok(!rows.some((r) => r.endsWith("src/ledger/money.py") && r.includes("generic_bucket")));
});

test("xref: a backticked reference that resolves to nothing is doc_stale", { skip }, () => {
  const tree = exampleTree();
  edit(tree, "docs/reference/reconcile.md", [["`Match.is_clean`", "`Match.is_tidy`"]]);
  const { findings } = runDetectors(graphOf(tree), { only: ["xref"] });
  assert.equal(findings.length, 1);
  assert.equal(findings[0].subclass, "doc_stale");
  assert.deepEqual(findings[0].evidence.graph_evidence.result.broken, [{ ref: "Match.is_tidy", line: 6 }]);
  assert.equal(findings[0].evidence.artifact_ref, "docs/reference/reconcile.md#L6");
  assert.deepEqual(checkFinding(findings[0]), []);
});

test("xref leaves prose, literals and file names alone", () => {
  const idx = { known: new Set(["reconcile", "Match", "ledger.reconcile"]), heads: new Set(["ledger", "Match"]) };
  const text = "Use `True`, run `make test`, see `notes.md` and `ledger.reconcile.py`.\nCall `reconcile()`; `gone()` and `Match.nothing` are broken; `other.thing` is not ours.";
  assert.deepEqual(brokenRefs(text, idx), [
    { ref: "gone()", line: 2 },
    { ref: "Match.nothing", line: 2 },
  ]);
});

test("naming: a module that depends only on another directory is name_content_mismatch", { skip }, () => {
  // billing/ sounds like one boundary; fx belongs with the ledger that uses it.
  const tree = exampleTree();
  move(tree, "src/ledger/misc/fx.py", "src/ledger/billing/fx.py");
  move(tree, "src/ledger/misc/audit.py", "src/ledger/billing/audit.py");
  write(tree, { "src/ledger/billing/__init__.py": "" });
  edit(tree, "src/ledger/reconcile.py", [[".misc.fx", ".billing.fx"]]);
  const { findings } = runDetectors(graphOf(tree), { only: ["naming", "layout"] });
  const mismatch = findings.filter((f) => f.subclass === "name_content_mismatch");
  assert.deepEqual(mismatch.map((f) => f.module), ["src/ledger/billing/fx.py"]);
  assert.equal(mismatch[0].evidence.graph_evidence.result.depends_with, "src/ledger");
  // The tree lies, and the layout detector says so too.
  const deco = findings.filter((f) => f.subclass === "decorative_hierarchy");
  assert.deepEqual(deco.map((f) => [f.module, f.severity]), [["src/ledger/billing", "high"]]);
});

test("naming: a file of many unrelated public functions is a generic_bucket candidate", { skip }, () => {
  const tree = exampleTree();
  const fns = Array.from({ length: 11 }, (_, i) => `def compute_total_${i}(amount: int) -> int:\n    return amount + ${i}\n`).join("\n\n");
  write(tree, { "src/ledger/settlement.py": fns });
  const f = runDetectors(graphOf(tree), { only: ["naming"] }).findings.find((x) => x.module === "src/ledger/settlement.py" && x.subclass === "generic_bucket");
  assert.ok(f);
  assert.deepEqual(f.evidence.graph_evidence.result, { symbols: 11, limit: 10, components: 11 });
});

test("naming: the policy sets the path-segment minimum and the banned words", { skip }, () => {
  const g = graphOf(exampleTree());
  const short = runDetectors(g, { only: ["naming"], policy: { naming: { path_segments: 4 } } }).findings;
  assert.ok(short.some((f) => f.subclass === "opaque_name" && f.module === "src/ledger/accounts.py" && f.evidence.graph_evidence.query.includes("segment")));
  const ledgerBanned = runDetectors(g, { only: ["naming"], policy: { naming: { forbid: ["ledger"] } } }).findings;
  assert.ok(ledgerBanned.some((f) => f.subclass === "generic_bucket" && f.module === "src/ledger"));
  assert.ok(!ledgerBanned.some((f) => f.subclass === "generic_bucket" && f.module === "src/ledger/utils.py"));
});

test("naming: the growth signal counts commits per module", { skip }, () => {
  const g = graphOf(exampleTree({ history: true }), { history: true });
  const top = signals(g).slice(0, 2);
  assert.deepEqual(top.map((s) => s.module).sort(), ["src/ledger/misc/audit.py", "src/ledger/misc/fx.py"]);
  assert.ok(top.every((s) => s.commits === 4));
});

test("layout: a cycle is circular_dependency with a proposed break point", { skip }, () => {
  const tree = exampleTree();
  edit(tree, "src/ledger/utils.py", [["from decimal import", "from .accounts import Account  # noqa\nfrom decimal import"]]);
  const f = runDetectors(graphOf(tree), { only: ["layout"] }).findings.find((x) => x.subclass === "circular_dependency");
  assert.ok(f);
  assert.deepEqual(f.evidence.graph_evidence.result.cycle, ["ledger.accounts", "ledger.utils"]);
  assert.ok(["ledger.accounts", "ledger.utils"].includes(f.proposed_break_point.from));
  assert.deepEqual(checkFinding(f), []);
});

test("layout: depth, fanout and single-module directories", { skip }, () => {
  const tree = exampleTree();
  move(tree, "src/ledger/misc/fx.py", "src/ledger/rates/fx.py");
  write(tree, { "src/ledger/rates/__init__.py": '"""Exchange rates."""\n' });
  edit(tree, "src/ledger/reconcile.py", [[".misc.fx", ".rates.fx"]]);
  const g = graphOf(tree);
  const rows = runDetectors(g, { only: ["layout"], policy: { layout: { depth_max: 2 } } }).findings.map(row);
  assert.ok(rows.includes("layout over_partitioning src/ledger/rates"));
  assert.ok(rows.includes("layout deep_nesting src/ledger/misc/audit.py"));
  assert.ok(!rows.includes("layout deep_nesting src/ledger/accounts.py"));
  const tight = runDetectors(g, { only: ["layout"], policy: { layout: { fanout: { min: 3, max: 4 } } } }).findings.map(row);
  assert.ok(tight.includes("layout imbalanced_fanout src/ledger"));
});

test("layout: co-change history below the threshold is directory_cohesion", { skip }, () => {
  const g = graphOf(exampleTree({ history: true }), { history: true });
  // fx and audit always change alone, so misc/ has no co-change at all.
  const f = runDetectors(g, { only: ["layout"] }).findings.find((x) => x.subclass === "directory_cohesion" && x.module === "src/ledger/misc");
  assert.ok(f);
  assert.ok(f.evidence.graph_evidence.result.cohesion < 0.2);
  assert.equal(f.proposed_resolution, "design_note");
});

test("layout: a budget the scope cannot fit is context_bloat", { skip }, () => {
  const { findings } = runDetectors(graphOf(exampleTree()), { only: ["layout"], policy: { context: { budget_tokens: 200 } } });
  const bloat = findings.filter((f) => f.subclass === "context_bloat");
  assert.ok(bloat.some((f) => f.module === "src/ledger"));
  for (const f of bloat) {
    assert.ok(f.evidence.measurement.value > 200);
    assert.equal(f.evidence.measurement.threshold, 200);
  }
});
