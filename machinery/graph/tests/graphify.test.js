import { test } from "node:test";
import assert from "node:assert/strict";
import { SchemaSet } from "@devloop/contracts";
import { extractGraph } from "../extractors/index.js";
import { graphify, estimateTokens } from "../graphify/index.js";
import { exampleRepo, move, edit, write, HAVE_EXAMPLE } from "./helpers.js";

const skip = !HAVE_EXAMPLE && "the worked example is not in this checkout";
const schemas = new SchemaSet();
const valid = (b) => assert.deepEqual(schemas.validate("context-bundle", b).errors, []);

test("bundles are valid context-bundle/v1 for every scope kind", { skip }, () => {
  const g = extractGraph(exampleRepo());
  const scopes = ["src/ledger", "src/ledger/misc", "src/ledger/reconcile.py", "ledger.reconcile", "ledger.accounts.Account", ["src/ledger/export.py", "src/ledger/utils.py"]];
  const kinds = [];
  for (const s of scopes) {
    for (const opts of [{}, { max_tokens: 1500 }, { depth: 2, max_tokens: 3000 }, { raw: true }]) {
      const b = graphify(g, s, opts);
      valid(b);
      kinds.push(b.kind);
    }
  }
  assert.deepEqual([...new Set(kinds)].sort(), ["change_set", "directory", "module", "symbol"]);
});

test("graphify respects max_tokens", { skip }, () => {
  const g = extractGraph(exampleRepo());
  const full = graphify(g, "src/ledger", { depth: 2 });
  for (const max of [3000, 1500, 1000, 700, 500]) {
    const b = graphify(g, "src/ledger", { depth: 2, max_tokens: max });
    assert.equal(b.budget_max, max);
    assert.ok(b.budget_used <= max, `${b.budget_used} > ${max}`);
    assert.equal(b.budget_used, estimateTokens(b), "budget_used is the bundle's own cost");
    assert.ok(b.budget_used <= full.budget_used);
  }
  // Below the smallest bundle it can make, it says so instead of hiding it.
  const tiny = graphify(g, "src/ledger", { depth: 2, max_tokens: 50 });
  assert.ok(tiny.budget_used > tiny.budget_max, "an over-budget bundle reports budget_used > budget_max (context_bloat)");
  valid(tiny);
});

test("raw mode returns everything, unbudgeted", { skip }, () => {
  const g = extractGraph(exampleRepo());
  const raw = graphify(g, "src/ledger/reconcile.py", { raw: true });
  const sum = graphify(g, "src/ledger/reconcile.py", { max_tokens: 4000 });
  assert.equal(raw.raw, true);
  assert.equal(raw.budget_max, null);
  assert.ok(raw.budget_used > sum.budget_used);
  // Raw carries docstrings even where the name says enough.
  assert.equal(raw.symbols.find((s) => s.id === "ledger.reconcile.Match").summary, "The outcome of one reconciliation run.");
  assert.equal(sum.symbols.find((s) => s.id === "ledger.reconcile.Match").summary, undefined);
});

test("depth=2 returns aggregated subtree summaries with cohesion computed", { skip }, () => {
  const g = extractGraph(exampleRepo());
  const d1 = graphify(g, "src", { depth: 1, max_tokens: 4000 });
  const d2 = graphify(g, "src", { depth: 2, max_tokens: 4000 });
  assert.deepEqual(d1.layout.children, [{ path: "src/ledger", summary_source: "name_only" }]);
  const ledger = d2.layout.children.find((c) => c.path === "src/ledger");
  assert.equal(ledger.files, 8);
  assert.equal(typeof ledger.cohesion, "number");
  assert.equal(d2.layout.children.length, 1, "depth 2 summarises children; it does not list grandchildren");
  const d3 = graphify(g, "src", { depth: 3, max_tokens: 4000 });
  assert.deepEqual(d3.layout.children.map((c) => c.path), ["src/ledger", "src/ledger/misc"]);
  // A directory scope's own cohesion comes from co-change history.
  const top = graphify(g, "src/ledger", { depth: 2, max_tokens: 4000 });
  const misc = top.layout.children.find((c) => c.path === "src/ledger/misc");
  assert.equal(misc.summary_source, "inferred");
  assert.equal(misc.files, 4);
  assert.equal(misc.cohesion, 0, "the misc modules never change together");
  assert.ok(top.layout.cohesion > 0 && top.layout.cohesion < 1, String(top.layout.cohesion));
  assert.equal(top.symbols.some((s) => s.file.startsWith("src/ledger/misc/")), false, "child directories are summarised, never expanded");
});

test("summary_source: names that say enough, docstrings, neighbourhoods, and guesses", { skip }, () => {
  const g = extractGraph(exampleRepo());
  const ledger = graphify(g, "src/ledger", { max_tokens: 4000 });
  const by = Object.fromEntries(ledger.symbols.map((s) => [s.id, s]));
  assert.equal(by["ledger.accounts"].summary_source, "name_only");
  assert.equal(by["ledger.utils.round_half_even"].summary_source, "name_only");
  assert.equal(by["ledger.utils"].summary_source, "derived");
  assert.match(by["ledger.utils"].summary, /^members to_minor_units/);
  assert.equal(by["ledger.accounts.Account.balance_minor"].summary_source, "name_only");
  const misc = graphify(g, "src/ledger/misc", { max_tokens: 4000 });
  const proc = misc.symbols.find((s) => s.id === "ledger.misc.audit.proc");
  assert.equal(proc.summary_source, "inferred");
  assert.equal(proc.authoritative, false);
  assert.equal(proc.summary, undefined, "graphify never writes a guess");
});

test("the bundle lists the boundary: inbound, outbound, tests and docs", { skip }, () => {
  const g = extractGraph(exampleRepo());
  const b = graphify(g, "src/ledger/reconcile.py", { max_tokens: 4000 });
  const out = b.outbound.map((e) => `${e.type} ${e.to} ${e.file}`);
  assert.ok(out.includes("import ledger.misc.csvio src/ledger/misc/csvio.py"));
  assert.ok(out.includes("call ledger.misc.fx.convert_minor src/ledger/misc/fx.py"));
  assert.ok(b.inbound.some((e) => e.from === "ledger.export.to_json" && e.to === "ledger.reconcile._round_totals" && e.file === "src/ledger/export.py"));
  assert.deepEqual(b.tests, [{ file: "tests/ledger/test_reconcile.py", covers: ["ledger.reconcile.reconcile"] }]);
  assert.deepEqual(b.docs, [{ file: "docs/reference/reconcile.md", symbols: ["ledger.reconcile", "ledger.reconcile.Match", "ledger.reconcile.Match.is_clean", "ledger.reconcile.reconcile"] }]);
  assert.deepEqual(b.recent.map((c) => c.subject), ["feat: export totals", "fix: matching window", "feat: the ledger"]);
  assert.deepEqual(b.hot_path.slice(0, 2), ["ledger.reconcile._amount_in", "ledger.reconcile._round_totals"]);
});

test("a rename of an opaque module shrinks the next bundle (success criterion 5, preview)", { skip }, () => {
  const before = exampleRepo({ history: false });
  const after = exampleRepo({ history: false });
  move(after, "src/ledger/utils.py", "src/ledger/money.py");
  for (const f of ["src/ledger/accounts.py", "src/ledger/export.py", "src/ledger/misc/csvio.py"]) edit(after, f, [["from .utils", "from .money"], ["from ..utils", "from ..money"]]);
  const a = graphify(extractGraph(before), "src/ledger", { max_tokens: 4000 });
  const b = graphify(extractGraph(after), "src/ledger", { max_tokens: 4000 });
  assert.equal(a.symbols.find((s) => s.id === "ledger.utils").summary_source, "derived");
  assert.equal(b.symbols.find((s) => s.id === "ledger.money").summary_source, "name_only");
  assert.ok(b.budget_used < a.budget_used, `${b.budget_used} >= ${a.budget_used}`);
});

test("moving files out of a bucket directory upgrades inferred to name_only (success criterion 6, preview)", { skip }, () => {
  const before = exampleRepo({ history: false });
  const after = exampleRepo({ history: false });
  move(after, "src/ledger/misc/csvio.py", "src/ledger/statements/csvio.py");
  write(after, { "src/ledger/statements/__init__.py": "" });
  edit(after, "src/ledger/reconcile.py", [[".misc.csvio", ".statements.csvio"]]);
  edit(after, "tests/ledger/test_reconcile.py", [["ledger.misc.csvio", "ledger.statements.csvio"]]);
  const a = graphify(extractGraph(before), "src/ledger", { depth: 2, max_tokens: 4000 });
  const b = graphify(extractGraph(after), "src/ledger", { depth: 2, max_tokens: 4000 });
  assert.equal(a.layout.children.find((c) => c.path === "src/ledger/misc").summary_source, "inferred");
  assert.equal(b.layout.children.find((c) => c.path === "src/ledger/statements").summary_source, "name_only");
});

test("include narrows the bundle", { skip }, () => {
  const g = extractGraph(exampleRepo());
  const b = graphify(g, "src/ledger", { include: ["symbols"], max_tokens: 4000 });
  assert.deepEqual([b.inbound, b.outbound, b.recent], [[], [], []]);
  assert.equal(b.layout, undefined);
  valid(b);
});

test("an unknown scope is an error, not an empty bundle", { skip }, () => {
  assert.throws(() => graphify(extractGraph(exampleRepo({ history: false })), "src/nowhere"), /unknown scope/);
});

test("a descriptive directory name over unrelated modules is not trusted (decorative hierarchy)", { skip }, () => {
  // billing/ sounds like one boundary, but fx and audit share nothing.
  const tree = exampleRepo({ history: false });
  move(tree, "src/ledger/misc/fx.py", "src/ledger/billing/fx.py");
  move(tree, "src/ledger/misc/audit.py", "src/ledger/billing/audit.py");
  write(tree, { "src/ledger/billing/__init__.py": "" });
  edit(tree, "src/ledger/reconcile.py", [[".misc.fx", ".billing.fx"]]);
  const lying = graphify(extractGraph(tree), "src/ledger", { depth: 2, max_tokens: 4000 });
  const billing = lying.layout.children.find((c) => c.path === "src/ledger/billing");
  assert.equal(billing.summary_source, "derived");
  assert.match(billing.summary, /contains/);
  // One module that the rest depends on is a boundary the name may vouch for.
  move(tree, "src/ledger/billing/audit.py", "src/ledger/audit.py");
  const honest = graphify(extractGraph(tree), "src/ledger", { depth: 2, max_tokens: 4000 });
  assert.equal(honest.layout.children.find((c) => c.path === "src/ledger/billing").summary_source, "name_only");
});
