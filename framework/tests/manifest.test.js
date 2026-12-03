import { test } from "node:test";
import assert from "node:assert/strict";
import { checkManifest, caretAccepts } from "../src/validators/manifest.js";
import { makeRepo, sh, writeFiles, REPO_ROOT } from "./helpers.js";

const contractsPkg = (version = "0.1.0") => ({ name: "@devloop/contracts", version });
const graphPkg = (range, version = "0.1.0") => ({ name: "@devloop/graph", version, dependencies: { "@devloop/contracts": range } });
const release = (name, components, status = "draft") => ({ release: name, status, components });

test("caret ranges accept what rule 3 means by 'pinned by major'", () => {
  const cases = [
    ["^1", "1.4.2", true],
    ["^1", "2.0.0", false],
    ["^1.2", "1.1.9", false],
    ["^1.2.3", "1.2.3", true],
    ["^0.1.0", "0.1.7", true],
    ["^0.1.0", "0.2.0", false],
    ["^0.1", "0.1.0", true],
    ["^0", "0.1.0", false],
    ["*", "0.1.0", false],
  ];
  for (const [range, v, want] of cases) assert.equal(caretAccepts(range, v), want, `${range} ${v}`);
});

test("a draft release consistent with the working tree passes", () => {
  const root = makeRepo({ "framework/package.json": contractsPkg(), "manifest/releases/2026-q1.json": release("2026-q1", { contracts: "v0.1.0" }) });
  assert.deepEqual(checkManifest(root), []);
});

test("names, fields and components must agree", () => {
  const bad = [
    [{ "manifest/releases/2026-q1.json": release("2026-q2", { contracts: "v0.1.0" }) }, /the file is 2026-q1/],
    [{ "manifest/releases/2026-Q1.json": release("2026-Q1", { contracts: "v0.1.0" }) }, /<year>-q<1-4>/],
    [{ "manifest/releases/2026-q1.json": release("2026-q1", { graph: "v0.1.0" }) }, /every release pins contracts/],
    [{ "manifest/releases/2026-q1.json": release("2026-q1", { contracts: "v0.1.0", solid: "v0.1.0" }) }, /unknown component solid/],
    [{ "manifest/releases/2026-q1.json": release("2026-q1", { contracts: "0.1.0" }) }, /not vX.Y.Z/],
    [{ "manifest/releases/2026-q1.json": { ...release("2026-q1", { contracts: "v0.1.0" }), pins: {} } }, /unknown field pins/],
    [{ "manifest/releases/2026-q1.json": release("2026-q1", { contracts: "v0.1.0" }, "beta") }, /draft or released/],
    [{ "manifest/releases/2026-q1.json": release("2026-q1", { contracts: "v0.2.0" }) }, /package.json is 0.1.0/],
  ];
  for (const [files, re] of bad) {
    const p = checkManifest(makeRepo({ "framework/package.json": contractsPkg(), ...files }));
    assert.ok(p.some((x) => re.test(x)), `${re}: ${p.join("\n")}`);
  }
});

test("cross-domain: a component that does not accept the pinned contracts fails", () => {
  const ok = makeRepo({ "framework/package.json": contractsPkg(), "machinery/graph/package.json": graphPkg("^0.1.0"), "manifest/releases/2026-q1.json": release("2026-q1", { contracts: "v0.1.0", graph: "v0.1.0" }) });
  assert.deepEqual(checkManifest(ok), []);
  const bad = makeRepo({ "framework/package.json": contractsPkg(), "machinery/graph/package.json": graphPkg("^0.2.0"), "manifest/releases/2026-q1.json": release("2026-q1", { contracts: "v0.1.0", graph: "v0.1.0" }) });
  assert.ok(checkManifest(bad).some((x) => /needs @devloop\/contracts \^0.2.0, the release pins 0.1.0/.test(x)));
});

test("a released manifest names only tagged versions, checked at the tag", () => {
  const root = makeRepo({ "framework/package.json": contractsPkg(), "manifest/releases/2026-q1.json": release("2026-q1", { contracts: "v0.1.0" }, "released") }, { git: true });
  assert.ok(checkManifest(root).some((x) => /no tag contracts-v0.1.0/.test(x)));
  sh(root, "tag", "contracts-v0.1.0");
  assert.deepEqual(checkManifest(root), []);
  // The working tree moves on; the released manifest still reads the tag.
  writeFiles(root, { "framework/package.json": contractsPkg("0.2.0") });
  assert.deepEqual(checkManifest(root), []);
});

test("only the newest release may be a draft, and only one", () => {
  const two = makeRepo({
    "framework/package.json": contractsPkg(),
    "manifest/releases/2026-q1.json": release("2026-q1", { contracts: "v0.1.0" }),
    "manifest/releases/2026-q2.json": release("2026-q2", { contracts: "v0.1.0" }),
  });
  const p = checkManifest(two);
  assert.ok(p.some((x) => /more than one draft/.test(x)));
  assert.ok(p.some((x) => /only the newest/.test(x)));
});

test("an empty manifest/releases/ fails; no manifest/ at all holds vacuously", () => {
  assert.ok(checkManifest(makeRepo({ "manifest/README.md": "" })).some((x) => /holds no release/.test(x)));
  assert.deepEqual(checkManifest(makeRepo({})), []);
});

test("this repository's manifest is consistent", () => {
  assert.deepEqual(checkManifest(REPO_ROOT), []);
});

test("pending-tags lists each component version that has no tag yet", async () => {
  const { pendingTags } = await import("../src/validators/manifest.js");
  const root = makeRepo({ "framework/package.json": contractsPkg("0.1.0"), "machinery/graph/package.json": graphPkg("^0.1.0") }, { git: true });
  assert.deepEqual(pendingTags(root).map((t) => [t.tag, t.previous]), [["contracts-v0.1.0", null], ["graph-v0.1.0", null]]);
  sh(root, "tag", "contracts-v0.1.0");
  assert.deepEqual(pendingTags(root).map((t) => t.tag), ["graph-v0.1.0"]);
  writeFiles(root, { "framework/package.json": contractsPkg("0.2.0") });
  assert.deepEqual(pendingTags(root).map((t) => [t.tag, t.previous]), [["contracts-v0.2.0", "contracts-v0.1.0"], ["graph-v0.1.0", null]]);
});

test("without a package, the doc domain releases from its convention CHANGELOG", async () => {
  const { pendingTags } = await import("../src/validators/manifest.js");
  const root = makeRepo({ "conventions/documentation/CHANGELOG.md": "# Changelog\n\n## 0.1.0\n\n- The convention.\n" }, { git: true });
  assert.deepEqual(pendingTags(root).map((t) => [t.tag, t.dir]), [["doc-v0.1.0", "conventions/documentation"]]);
  sh(root, "tag", "doc-v0.1.0");
  assert.deepEqual(pendingTags(root), []);
  writeFiles(root, { "machinery/documentation/package.json": JSON.stringify({ name: "@devloop/documentation", version: "0.2.0" }) });
  assert.deepEqual(pendingTags(root).map((t) => [t.tag, t.previous, t.dir]), [["doc-v0.2.0", "doc-v0.1.0", "machinery/documentation"]]);
});

test("a changelog with only an Unreleased heading gives no doc version", async () => {
  const { pendingTags } = await import("../src/validators/manifest.js");
  const root = makeRepo({ "conventions/documentation/CHANGELOG.md": "# Changelog\n\n## Unreleased\n" }, { git: true });
  assert.deepEqual(pendingTags(root), []);
});

test("the generator releases under generator-v*", async () => {
  const { pendingTags } = await import("../src/validators/manifest.js");
  const root = makeRepo({ "generator/package.json": JSON.stringify({ name: "@devloop/generator", version: "0.1.0" }) }, { git: true });
  assert.deepEqual(pendingTags(root).map((t) => [t.tag, t.dir, t.sha]), [["generator-v0.1.0", "generator", null]]);
});

test("each dated standard version is tagged on the commit that dated it", async () => {
  const { pendingTags } = await import("../src/validators/manifest.js");
  const root = makeRepo({ "CHANGELOG.md": "# Changelog\n\n## Unreleased\n\n## 0.1.0 - 2026-11-24\n\n- First.\n" }, { git: true });
  const first = sh(root, "rev-parse", "HEAD").trim();
  writeFiles(root, { "CHANGELOG.md": "# Changelog\n\n## Unreleased\n\n## 0.2.0 - 2026-12-01\n\n- Second.\n\n## 0.1.0 - 2026-11-24\n\n- First.\n" });
  sh(root, "commit", "-qam", "chore(release): prepare 0.2.0");
  const second = sh(root, "rev-parse", "HEAD").trim();
  writeFiles(root, { "CHANGELOG.md": "# Changelog\n\n## Unreleased\n\n- Later.\n\n## 0.2.0 - 2026-12-01\n\n- Second.\n\n## 0.1.0 - 2026-11-24\n\n- First.\n" });
  sh(root, "commit", "-qam", "docs: later");
  assert.deepEqual(pendingTags(root).map((t) => [t.tag, t.previous, t.sha]), [
    ["standard-v0.1.0", null, first],
    ["standard-v0.2.0", "standard-v0.1.0", second],
  ]);
  sh(root, "tag", "standard-v0.1.0", first);
  assert.deepEqual(pendingTags(root).map((t) => t.tag), ["standard-v0.2.0"]);
});
