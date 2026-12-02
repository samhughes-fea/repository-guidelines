import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { extractGraph } from "../extractors/index.js";
import { cycles, orphans, blastRadius, cohesion, hierarchyConformance, fanInOut, fanIn, fanOut, unmapped, QUERIES } from "../queries/index.js";
import { exampleRepo, write, HAVE_EXAMPLE } from "./helpers.js";

const skip = !HAVE_EXAMPLE && "the worked example is not in this checkout";

test("the queries the brief names all exist", () => {
  assert.deepEqual(Object.keys(QUERIES).sort(), ["blast_radius", "cohesion", "cycles", "fan_in", "fan_out", "hierarchy_conformance", "orphans", "unmapped"]);
});

test("cycles: none in the worked example; found when two modules import each other", { skip }, () => {
  assert.deepEqual(cycles(extractGraph(exampleRepo({ history: false }))), []);
  const root = mkdtempSync(join(tmpdir(), "devloop-cycle-"));
  write(root, {
    "src/pkg/__init__.py": "",
    "src/pkg/alpha.py": "from .beta import b\n\ndef a() -> int:\n    return b()\n",
    "src/pkg/beta.py": "from .alpha import a\n\ndef b() -> int:\n    return 1\n",
    "src/pkg/gamma.py": "from .alpha import a\n",
  });
  assert.deepEqual(cycles(extractGraph(root, { history: false })), [["pkg.alpha", "pkg.beta"]]);
});

test("orphans: modules nothing imports", { skip }, () => {
  assert.deepEqual(orphans(extractGraph(exampleRepo({ history: false }))), { modules: ["ledger.export", "ledger.misc.audit", "ledger.misc.calendar"], directories: [] });
});

test("blast_radius: everything that depends on a node, nearest first", { skip }, () => {
  const r = blastRadius(extractGraph(exampleRepo({ history: false })), "ledger.utils");
  assert.deepEqual(r.modules, ["ledger", "ledger.accounts", "ledger.export", "ledger.misc.csvio", "ledger.reconcile", "tests.ledger.test_accounts", "tests.ledger.test_reconcile"]);
  assert.equal(r.affected.find((a) => a.node === "ledger.accounts").distance, 1);
  assert.ok(r.affected.find((a) => a.node === "ledger.reconcile").distance >= 2);
});

test("cohesion: co-change correlation from history", { skip }, () => {
  const g = extractGraph(exampleRepo());
  const c = cohesion(g, "src/ledger");
  const pair = (a, b) => c.pairs.find((p) => (p.a === a && p.b === b) || (p.a === b && p.b === a)).jaccard;
  assert.equal(pair("src/ledger/accounts.py", "src/ledger/reconcile.py"), 1);
  assert.equal(pair("src/ledger/accounts.py", "src/ledger/export.py"), 1 / 2, "the initial bulk commit is not evidence of co-change");
  assert.equal(cohesion(g, "src/ledger/misc").cohesion, 0);
  assert.equal(cohesion(extractGraph(exampleRepo({ history: false })), "src/ledger").cohesion, null);
});

test("hierarchy_conformance: tree distance per dependency, and boundary leaks", { skip }, () => {
  const h = hierarchyConformance(extractGraph(exampleRepo({ history: false })));
  const leak = h.filter((x) => x.leak);
  assert.deepEqual(leak.map((x) => [x.from, x.symbol]), [["ledger.export", "ledger.reconcile._round_totals"]]);
  const down = h.find((x) => x.from === "ledger.reconcile" && x.to === "ledger.misc.fx");
  assert.deepEqual([down.up, down.down, down.distance], [0, 1, 1]);
  const up = h.find((x) => x.from === "ledger.misc.csvio" && x.to === "ledger.utils");
  assert.deepEqual([up.up, up.down], [1, 0]);
});

test("fan_in and fan_out per module", { skip }, () => {
  const g = extractGraph(exampleRepo({ history: false }));
  const f = fanInOut(g);
  assert.deepEqual(f["ledger.utils"], { fan_in: 3, fan_out: 0 });
  assert.deepEqual(f["ledger.reconcile"], { fan_in: 2, fan_out: 3 });
  assert.equal(fanIn(g)["ledger.utils"], 3);
  assert.equal(fanOut(g)["ledger.reconcile"], 3);
});

test("unmapped: public symbols no doc names", { skip }, () => {
  const u = unmapped(extractGraph(exampleRepo({ history: false })));
  assert.ok(u.includes("ledger.utils.format_money"));
  assert.ok(u.includes("ledger.export.to_csv"));
  assert.ok(!u.includes("ledger.accounts.Account"));
  assert.ok(!u.includes("ledger.reconcile._round_totals"), "private symbols need no doc entry");
});
