import { test } from "node:test";
import assert from "node:assert/strict";
import { extractGraph, EXTRACTORS } from "../extractors/index.js";
import { mkdtempSync, mkdirSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { exampleRepo, HAVE_EXAMPLE } from "./helpers.js";

const skip = !HAVE_EXAMPLE && "the worked example is not in this checkout";
const edges = (g, type) => g.edges.filter((e) => e.type === type).map((e) => `${e.from} -> ${e.to}`);

test("symbols: every module, class, function and method, with stable ids", { skip }, () => {
  const g = extractGraph(exampleRepo());
  const ids = (kind) => [...g.nodes.values()].filter((n) => n.kind === kind && !n.test).map((n) => n.id).sort();
  assert.deepEqual(ids("module"), ["ledger", "ledger.accounts", "ledger.export", "ledger.misc", "ledger.misc.audit", "ledger.misc.calendar", "ledger.misc.csvio", "ledger.misc.fx", "ledger.reconcile", "ledger.utils"]);
  assert.deepEqual(ids("class"), ["ledger.accounts.Account", "ledger.accounts.Entry", "ledger.misc.csvio.StatementLine", "ledger.reconcile.Match"]);
  assert.ok(ids("method").includes("ledger.accounts.Account.balance_minor"));
  assert.equal(ids("function").length, 21);
  const priv = g.nodes.get("ledger.reconcile._round_totals");
  assert.equal(priv.public, false);
  assert.equal(priv.signature, "(total_minor: int) -> int");
  assert.equal(g.nodes.get("ledger.accounts.Account.post").docstring, 'Record an amount given as text, for example "12.50".');
  assert.equal(g.nodes.get("ledger.misc.audit.proc").annotated, false);
});

test("symbol ids are stable across extractions", { skip }, () => {
  const root = exampleRepo({ history: false });
  assert.deepEqual([...extractGraph(root).nodes.keys()].sort(), [...extractGraph(root).nodes.keys()].sort());
});

test("dependencies: typed import, call and reference edges, resolved through imports", { skip }, () => {
  const g = extractGraph(exampleRepo({ history: false }));
  const imports = edges(g, "import");
  for (const e of ["ledger.accounts -> ledger.utils", "ledger.export -> ledger.reconcile", "ledger.reconcile -> ledger.misc.csvio", "ledger.misc.csvio -> ledger.utils", "tests.ledger.test_reconcile -> ledger.reconcile"]) assert.ok(imports.includes(e), e);
  const calls = edges(g, "call");
  for (const e of [
    "ledger.accounts.Account.post -> ledger.utils.to_minor_units",
    "ledger.accounts.Account.balance -> ledger.accounts.Account.balance_minor",
    "ledger.export.to_json -> ledger.reconcile._round_totals",
    "ledger.reconcile._amount_in -> ledger.misc.fx.convert_minor",
  ]) assert.ok(calls.includes(e), e);
  const refs = edges(g, "reference");
  assert.ok(refs.includes("ledger.export -> ledger.reconcile._round_totals"));
  assert.ok(refs.includes("ledger.reconcile.Match -> ledger.misc.csvio.StatementLine"));
  // Standard library names resolve to nothing: the graph holds only this tree.
  assert.ok(!g.edges.some((e) => e.to.startsWith("decimal") || e.to.startsWith("datetime")));
});

test("directories are nodes with parent -> child edges", { skip }, () => {
  const g = extractGraph(exampleRepo({ history: false }));
  assert.equal(g.nodes.get("dir:src/ledger/misc").kind, "directory");
  const contains = edges(g, "contains");
  assert.ok(contains.includes("dir:src -> dir:src/ledger"));
  assert.ok(contains.includes("dir:src/ledger -> dir:src/ledger/misc"));
  assert.ok(contains.includes("dir:src/ledger/misc -> ledger.misc.fx"));
  assert.ok(contains.includes("ledger.accounts.Account -> ledger.accounts.Account.post"));
});

test("recent changes join git history onto files", { skip }, () => {
  const g = extractGraph(exampleRepo());
  assert.equal(g.changes.length, 4);
  assert.equal(g.changes[0].subject, "fix: euro rate");
  assert.deepEqual(g.changes[0].files, ["src/ledger/misc/fx.py"]);
  assert.deepEqual(g.changes[1].files.sort(), ["src/ledger/accounts.py", "src/ledger/export.py", "src/ledger/reconcile.py"]);
  assert.deepEqual(extractGraph(exampleRepo({ history: false })).changes, []);
});

test("docs: each Markdown file is indexed by the symbols it names", { skip }, () => {
  const g = extractGraph(exampleRepo({ history: false }));
  const acc = g.docs.find((d) => d.file === "docs/reference/accounts.md");
  assert.deepEqual(acc.symbols, ["ledger.accounts.Account", "ledger.accounts.Account.balance", "ledger.accounts.Account.post", "ledger.accounts.Entry"]);
});

test("extractor names carry versions, for graph_evidence", () => {
  for (const v of Object.values(EXTRACTORS)) assert.match(v, /^[a-z-]+@\d+\.\d+\.\d+$/);
});

test("a source file that starts with a byte-order mark is read, as Python reads it", () => {
  const root = mkdtempSync(join(tmpdir(), "devloop-graph-bom-"));
  mkdirSync(join(root, "src", "pkg"), { recursive: true });
  writeFileSync(join(root, "src", "pkg", "__init__.py"), "\uFEFF# pkg\ndef f():\n    \"\"\"Return one.\"\"\"\n    return 1\n");
  const g = extractGraph(root, { history: false });
  assert.equal(g.nodes.get("pkg.f").docstring, "Return one.");
});
