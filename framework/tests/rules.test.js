// One test per non-negotiable rule: each builds a repository that breaks the
// rule and asserts the check fails, and one that keeps it and asserts it holds.

import { test } from "node:test";
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { checkRepo, RULES } from "../src/rules/index.js";
import { makeRepo, writeFiles, sh, fixture, realSchema, clone, REPO_ROOT } from "./helpers.js";

const run = (root, id, opts = {}) => checkRepo(root, { ...opts, only: [id] })[0].problems;
const fails = (root, id, re, opts) => {
  const p = run(root, id, opts);
  assert.ok(p.length > 0, `rule ${id} held on a violating repository`);
  if (re) assert.ok(p.some((x) => re.test(x)), `rule ${id}: ${p.join("\n")}`);
};
const holds = (root, id, opts) => assert.deepEqual(run(root, id, opts), [], `rule ${id}`);

test("there are fourteen rules", () => {
  assert.deepEqual(RULES.map((r) => r.id), [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14]);
});

test("rule 1: a published schema mutated in place fails", () => {
  const root = makeRepo({ "framework/schemas/finding/v1.json": realSchema("finding") }, { git: true });
  sh(root, "tag", "contracts-v0.1.0");
  holds(root, 1);
  const next = clone(realSchema("finding"));
  delete next.properties.module;
  writeFiles(root, { "framework/schemas/finding/v1.json": next });
  fails(root, 1, /\/module removed/);
});

test("rule 2: a stored finding without schema_version fails", () => {
  const ok = fixture("finding", "doc-0001-opaque-name.json");
  holds(makeRepo({ "findings/doc-0001.json": ok }), 2);
  const bad = { ...ok };
  delete bad.schema_version;
  fails(makeRepo({ "findings/doc-0001.json": bad }), 2, /no schema_version/);
  fails(makeRepo({ "conventions/documentation/worked-example/findings/x.json": { ...ok, schema_version: "9.0.0" } }), 2, /unknown/);
});

test("rule 3: machinery that floats its contracts pin fails", () => {
  const pkg = (range) => ({ name: "@devloop/graph", dependencies: { "@devloop/contracts": range } });
  holds(makeRepo({ "machinery/graph/package.json": pkg("^1") }), 3);
  holds(makeRepo({ "machinery/graph/package.json": pkg("^0.1.0") }), 3);
  for (const range of ["*", "latest", ">=1", "^1 || ^2", "file:../../framework", "1.x", "~1.2.0", "^0"]) {
    fails(makeRepo({ "machinery/graph/package.json": pkg(range) }), 3, /@devloop\/contracts/);
  }
});

test("rule 4: a consumer policy pinning components instead of a manifest fails", () => {
  const yml = (body) => ({ ".docs-policy.yml": body });
  holds(makeRepo(yml('schema_version: "1.0.0"\nmanifest: 2026-q1\nscope: {modules: [src], docs_root: docs}\n')), 4);
  fails(makeRepo(yml('schema_version: "1.0.0"\nscope: {modules: [src], docs_root: docs}\ncontracts: v0.1.0\n')), 4, /manifest|contracts/);
  fails(makeRepo({ ...yml('schema_version: "1.0.0"\nmanifest: 2026-q3\nscope: {modules: [src], docs_root: docs}\n'), "manifest/releases/2026-q1.json": {} }), 4, /not in manifest\/releases/);
});

test("rule 5: a domain that leans on judges fails", () => {
  const reg = (subclasses) => ({ "machinery/documentation/registry.json": { subclasses }, "machinery/documentation/detectors/naming/index.js": "", "machinery/documentation/judges/doc-auditor/v1.md": "" });
  const seven = Object.fromEntries(Array.from({ length: 7 }, (_, i) => [`n${i}`, "detector:naming"]));
  holds(makeRepo(reg({ ...seven, a: "judge:doc-auditor", b: "judge:doc-auditor", c: "judge:doc-auditor" })), 5);
  fails(makeRepo(reg({ x: "detector:naming", a: "judge:doc-auditor", b: "judge:doc-auditor" })), 5, /33%/);
  fails(makeRepo({ "machinery/documentation/judges/doc-auditor/v1.md": "" }), 5, /without registry/);
  fails(makeRepo(reg({ ...seven, y: "detector:missing" })), 5, /no detectors\/missing/);
});

test("rule 6: a finding resolved or accepted on a judge's word alone fails", () => {
  const judged = fixture("finding", "doc-0002-structural-ambiguity.json");
  const accepted = { ...judged, disposition: "accepted" };
  holds(makeRepo({ "findings/doc-0002.json": accepted }), 6);
  const alone = clone(accepted);
  delete alone.evidence.graph_evidence;
  fails(makeRepo({ "findings/doc-0002.json": alone }), 6, /judge's assertion alone/);
  const byJudge = { ...fixture("finding", "doc-0003-circular-dependency.json"), resolved_by: "judge:doc-auditor" };
  fails(makeRepo({ "findings/doc-0003.json": byJudge }), 6, /is an agent/);
});

test("rule 7: LLM-derived annotations claiming authority, or filing alone, fail", () => {
  const f = fixture("finding", "doc-0001-opaque-name.json");
  const llm = clone(f);
  llm.evidence.graph_evidence.extractor = "semantic:summariser@0.1.0";
  fails(makeRepo({ "findings/doc-0001.json": llm }), 7, /marked authoritative/);
  llm.evidence.graph_evidence.authoritative = false;
  fails(makeRepo({ "findings/doc-0001.json": llm }), 2, /cannot file a finding/);
  const bundle = fixture("context-bundle", "module.json");
  holds(makeRepo({ "conventions/documentation/worked-example/bundles/before.json": bundle }), 7);
  const lying = clone(bundle);
  lying.symbols[2].authoritative = true;
  fails(makeRepo({ "conventions/documentation/worked-example/bundles/before.json": lying }), 7, /inferred/);
});

test("rule 8: a workflow or template that merges or pushes to main fails", () => {
  holds(makeRepo({ ".github/workflows/ok.yml": "steps:\n  - run: gh pr create --base main --head standard/sync\n" }), 8);
  for (const body of ["- run: gh pr merge --squash", "- run: gh pr create --auto", "- run: git push origin HEAD:main", "automerge: true"]) {
    fails(makeRepo({ "adopters/templates/.github/workflows/doc-audit.yml": body }), 8);
  }
  fails(makeRepo({ "generator/src/apply.js": "await octokit.request('PUT /repos/o/r/pulls/1/merge')" }), 8, /merge API/);
});

test("rule 9: templates that scaffold platform-infra fail", () => {
  const doc = { "out-of-scope/platform-infra.md": "# platform-infra\n" };
  holds(makeRepo({ ...doc, "adopters/templates/.github/workflows/doc-audit.yml": "permissions:\n  contents: read\n" }), 9);
  fails(makeRepo({}), 9, /platform-infra.md is missing/);
  for (const body of ["permissions:\n  id-token: write\n", "jobs:\n  x:\n    environment: prod\n", "rulesets:\n  - main\n"]) {
    fails(makeRepo({ ...doc, "adopters/templates/.github/workflows/x.yml": body }), 9, /platform-infra/);
  }
});

test("rule 10: consumer-side artifacts hosted here fail", () => {
  holds(makeRepo({ "adopters/copier/.docs-findings/.gitkeep": "", "adopters/templates/.docs-policy.yml.tmpl": "" }), 10);
  fails(makeRepo({ "adopters/some-consumer/.docs-policy.yml": "" }), 10, /only copier\/ and templates\//);
  fails(makeRepo({ "adopters/copier/.docs-findings/doc-0001.json": "{}" }), 10, /not hosted here/);
  fails(makeRepo({ "examples/.docs-findings/doc-0001.json": "{}" }), 10, /outside adopters/);
});

test("rule 11: imports across splittable units fail", () => {
  holds(makeRepo({ "machinery/graph/graphify/index.js": "import { x } from '../queries/cycles.js';\nimport { SchemaSet } from '@devloop/contracts';\n" }), 11);
  fails(makeRepo({ "machinery/documentation/detectors/naming/index.js": "import { graphify } from '../../../graph/graphify/index.js';" }), 11, /outside machinery\/documentation/);
  fails(makeRepo({ "machinery/documentation/x.js": "const s = require('../../conventions/documentation/spec.js');" }), 11);
  fails(makeRepo({ "machinery/graph/x.js": "import s from '../../framework/src/index.js';" }), 11);
  fails(makeRepo({ "generator/src/a.js": "import t from 'machinery/graph/graphify/index.js';" }), 11, /repository path/);
  holds(makeRepo({ "conventions/documentation/worked-example/src/ledger/a.py": "from .b import c\nfrom ..ledger import d\n" }), 11);
  fails(makeRepo({ "conventions/documentation/worked-example/a.py": "from ....machinery import x\n" }), 11, /relative import/);
});

test("rule 12: a tag outside the per-domain convention fails", () => {
  holds(makeRepo(), 12, { tags: ["contracts-v0.1.0", "graph-v0.1.0", "doc-v0.2.0", "v0.1.0"] });
  for (const t of ["0.1.0", "release-1", "documentation-v0.1.0", "contracts-0.1.0", "v1"]) fails(makeRepo(), 12, /tag/, { tags: [t] });
});

test("rule 13: a judge whose tool surface goes beyond graphify + read fails", () => {
  const j = (tools) => ({ "machinery/documentation/judges/doc-auditor/v1.md": "", "machinery/documentation/judges/doc-auditor/tools.json": { tools } });
  holds(makeRepo(j(["graphify", "read"])), 13);
  fails(makeRepo(j(["graphify", "read", "bash"])), 13, /bash/);
  fails(makeRepo({ "machinery/documentation/judges/doc-auditor/v1.md": "" }), 13, /no tools.json/);
});

test("rule 14: a repository without self-check or findings/ fails", () => {
  fails(makeRepo({}), 14, /self-check.yml is missing/);
  const dog = { ".github/workflows/self-check.yml": "on: push\n", "findings/.gitkeep": "" };
  holds(makeRepo(dog), 14);
  fails(makeRepo(dog), 14, /holds no finding/, { requireOwnFinding: true });
  holds(makeRepo({ ...dog, "findings/doc-0001.json": "{}" }), 14, { requireOwnFinding: true });
});

test("this repository keeps every rule", () => {
  const results = checkRepo(REPO_ROOT);
  const broken = results.filter((r) => r.problems.length);
  assert.deepEqual(broken, []);
});

test("this repository has filed at least one real finding about itself", () => {
  assert.deepEqual(checkRepo(REPO_ROOT, { only: [14], requireOwnFinding: true })[0].problems, []);
  // Real: at least one was accepted, not only filed.
  const accepted = readdirSync(join(REPO_ROOT, "findings"))
    .filter((n) => n.endsWith(".json"))
    .map((n) => JSON.parse(readFileSync(join(REPO_ROOT, "findings", n), "utf8")))
    .filter((f) => f.disposition === "accepted");
  assert.ok(accepted.length > 0, "no finding about this repository was accepted");
});
