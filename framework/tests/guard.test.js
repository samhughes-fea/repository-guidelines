import { test } from "node:test";
import assert from "node:assert/strict";
import { createJudgeTools, SpeculativeReadError, surfacedFiles, bundleHash } from "../src/guards/bundle-reader.js";
import { fixture } from "./helpers.js";

function mockJudge() {
  const bundle = fixture("context-bundle", "module.json");
  const fsReads = [];
  const { tools, log } = createJudgeTools({
    graphify: () => bundle,
    readFile: (p) => {
      fsReads.push(p);
      return `contents of ${p}`;
    },
  });
  return { bundle, tools, log, fsReads };
}

test("rule 13: before graphify, every read is refused", () => {
  const { tools, fsReads } = mockJudge();
  assert.throws(() => tools.read("src/ledger/accounts.py"), SpeculativeReadError);
  assert.deepEqual(fsReads, []);
});

test("rule 13: after graphify, outbound and docs files are readable", () => {
  const { tools, log, bundle } = mockJudge();
  tools.graphify("src/ledger/reconcile.py", { max_tokens: 4000 });
  assert.equal(tools.read("src/ledger/accounts.py"), "contents of src/ledger/accounts.py");
  assert.equal(tools.read("./docs/reference/reconcile.md"), "contents of docs/reference/reconcile.md");
  assert.deepEqual(log.reads, ["src/ledger/accounts.py", "docs/reference/reconcile.md"]);
  assert.equal(log.graphify[0].bundle_hash, bundleHash(bundle));
  assert.equal(log.graphify[0].tokens, 3120);
});

test("rule 13: a speculative read outside the bundle is refused and logged", () => {
  const { tools, log, fsReads } = mockJudge();
  tools.graphify("src/ledger/reconcile.py", { max_tokens: 4000 });
  for (const p of ["src/ledger/export.py", "src/ledger/../../etc/passwd", "README.md"]) {
    assert.throws(() => tools.read(p), SpeculativeReadError, p);
  }
  assert.equal(log.refused.length, 3);
  assert.ok(!fsReads.includes("src/ledger/export.py"), "an inbound-only file is not readable");
});

test("rule 13: the surfaced set is outbound + docs + the scope's own files", () => {
  const files = [...surfacedFiles(fixture("context-bundle", "module.json"))].sort();
  assert.deepEqual(files, ["docs/reference/reconcile.md", "src/ledger/accounts.py", "src/ledger/reconcile.py"]);
});
