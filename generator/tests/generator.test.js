import { test } from "node:test";
import assert from "node:assert/strict";
import { cpSync, existsSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { parse } from "yaml";
import { generate, syncManifest, validate, checkCompat, DEFAULT_SOURCE, GENERATOR_VERSION } from "../src/commands.js";
import { loadTemplate, render, renderText } from "../src/template.js";
import { plan } from "../src/regions.js";

const CLI = fileURLToPath(new URL("../src/cli.js", import.meta.url));
const EXAMPLE = join(DEFAULT_SOURCE, "conventions", "documentation", "worked-example");
const git = (dir, ...a) => execFileSync("git", a, { cwd: dir, encoding: "utf8" }).trim();

/** A consumer repository: the worked example, committed on main. */
function consumer() {
  const dir = mkdtempSync(join(tmpdir(), "devloop-consumer-"));
  for (const d of ["src", "tests", "docs"]) cpSync(join(EXAMPLE, d), join(dir, d), { recursive: true, filter: (p) => !p.includes("__pycache__") });
  git(dir, "init", "-q", "-b", "main");
  git(dir, "config", "user.email", "test@example.invalid");
  git(dir, "config", "user.name", "test");
  git(dir, "add", "-A");
  git(dir, "commit", "-q", "-m", "feat: the ledger");
  return dir;
}

/**
 * A source repository as it will be once doc-v0.3.0 is tagged: this repository's
 * template, manifest and package versions, committed and tagged, with 2027-q1
 * released.
 */
function sourceWithRelease() {
  const src = mkdtempSync(join(tmpdir(), "devloop-source-"));
  cpSync(join(DEFAULT_SOURCE, "adopters"), join(src, "adopters"), { recursive: true });
  cpSync(join(DEFAULT_SOURCE, "manifest"), join(src, "manifest"), { recursive: true });
  for (const d of ["framework", "machinery/graph", "machinery/documentation"]) cpSync(join(DEFAULT_SOURCE, d, "package.json"), join(src, d, "package.json"));
  // The tags hold each package at the version 2027-q1 pins, whatever main has moved on to.
  for (const [d, version] of [["framework", "0.1.0"], ["machinery/graph", "0.1.0"], ["machinery/documentation", "0.3.0"]]) {
    const pkg = join(src, d, "package.json");
    const doc = { ...JSON.parse(readFileSync(pkg, "utf8")), version };
    if (doc.dependencies?.["@devloop/contracts"]) doc.dependencies["@devloop/contracts"] = "^0.1.0";
    writeFileSync(pkg, JSON.stringify(doc));
  }
  // Releases after 2027-q1 did not exist at that tag.
  for (const f of readdirSync(join(src, "manifest", "releases"))) if (f > "2027-q1.json") rmSync(join(src, "manifest", "releases", f));
  const p = join(src, "manifest", "releases", "2027-q1.json");
  writeFileSync(p, JSON.stringify({ ...JSON.parse(readFileSync(p, "utf8")), status: "released" }));
  git(src, "init", "-q", "-b", "main");
  git(src, "config", "user.email", "test@example.invalid");
  git(src, "config", "user.name", "test");
  git(src, "add", "-A");
  git(src, "commit", "-q", "-m", "release");
  for (const t of ["contracts-v0.1.0", "graph-v0.1.0", "doc-v0.2.0", "doc-v0.3.0"]) git(src, "tag", t);
  return src;
}

const actions = (r) => Object.fromEntries(r.changes.map((c) => [c.path, c.action]));

test("adopters/templates is the Copier template rendered with its defaults", () => {
  const tpl = loadTemplate(join(DEFAULT_SOURCE, "adopters", "copier"));
  const files = Object.fromEntries(render(tpl, {}).map((f) => [f.path, f.content]));
  for (const f of [".docs-policy.yml", ".github/agents/doc-auditor.md", ".github/workflows/doc-audit.yml"]) {
    assert.equal(readFileSync(join(DEFAULT_SOURCE, "adopters", "templates", f), "utf8"), files[f], f);
  }
});

test("the template keeps to [[ name ]] so Copier and the generator agree", () => {
  assert.equal(renderText("a [[ x ]] b ${{ github.token }}", { x: "1" }), "a 1 b ${{ github.token }}");
  assert.throws(() => renderText("[% if x %]", { x: "1" }), /only \[\[ name \]\]/);
  assert.throws(() => renderText("[[ missing ]]", {}), /no answer for missing/);
});

test("init is a dry run by default and writes nothing", () => {
  const dir = consumer();
  const r = generate(dir, { answers: { project_name: "ledger" } });
  assert.equal(actions(r)[".docs-policy.yml"], "create");
  assert.equal(existsSync(join(dir, ".docs-policy.yml")), false);
  assert.equal(git(dir, "status", "--porcelain"), "");
});

test("init --apply commits on a new branch, never on the default branch", () => {
  const dir = consumer();
  const main = git(dir, "rev-parse", "main");
  const r = generate(dir, { answers: { project_name: "ledger" }, apply: true });
  assert.equal(r.branch, "devloop/init");
  assert.equal(git(dir, "rev-parse", "main"), main);
  assert.equal(git(dir, "branch", "--show-current"), "devloop/init");
  assert.deepEqual(validate(dir), []);
  const generated = readFileSync(join(dir, "GENERATED.md"), "utf8");
  assert.match(generated, /`adopters\/copier` 0\.1\.0/);
  assert.match(generated, new RegExp(`Generator \\| ${GENERATOR_VERSION.replace(/\./g, "\\.")}`));
  assert.ok(existsSync(join(dir, ".docs-findings", ".gitkeep")));
});

test("init is idempotent: a second run changes nothing", () => {
  const dir = consumer();
  generate(dir, { answers: { project_name: "ledger" }, apply: true });
  const again = generate(dir, { apply: true });
  assert.ok(again.changes.every((c) => c.action === "unchanged"), JSON.stringify(again.changes));
  assert.equal(again.committed, false);
});

test("consumer edits outside generated regions survive; a file with no region is not overwritten", () => {
  const dir = consumer();
  const src = sourceWithRelease();
  generate(dir, { answers: { project_name: "ledger", manifest_release: "2026-q4", doc_ref: "doc-v0.2.0" }, apply: true, source: src });
  git(dir, "switch", "-q", "main");
  git(dir, "merge", "-q", "devloop/init");
  const policy = join(dir, ".docs-policy.yml");
  writeFileSync(policy, readFileSync(policy, "utf8").replace("budget_tokens: 8000", "budget_tokens: 12000"));
  const agent = join(dir, ".github/agents/doc-auditor.md");
  writeFileSync(agent, readFileSync(agent, "utf8") + "\nOur docs live in docs/reference.\n");
  git(dir, "commit", "-qam", "chore: our own settings");
  const r = syncManifest(dir, "2027-q1", { apply: true, source: src });
  assert.equal(r.branch, "devloop/sync-2027-q1");
  const after = readFileSync(policy, "utf8");
  assert.match(after, /budget_tokens: 12000/);
  assert.match(readFileSync(agent, "utf8"), /Our docs live in docs\/reference\./);
  // A file that lost its markers is a conflict, never overwritten.
  assert.equal(plan("my own workflow\n", "# >>> devloop:generated\nx\n# <<< devloop:generated\n").action, "conflict");
});

test("sync-manifest pins a released release and the workflow follows its doc tag", () => {
  const dir = consumer();
  const src = sourceWithRelease();
  generate(dir, { answers: { project_name: "ledger", manifest_release: "2026-q4", doc_ref: "doc-v0.2.0" }, apply: true, source: src });
  assert.ok(checkCompat(dir, { source: src }).some((p) => /no doc component/.test(p)));
  git(dir, "switch", "-q", "main");
  git(dir, "merge", "-q", "devloop/init");
  const r = syncManifest(dir, "2027-q1", { apply: true, source: src });
  assert.equal(actions(r)[".docs-policy.yml"], "update");
  assert.equal(actions(r)[".github/workflows/doc-audit.yml"], "update");
  const policy = parse(readFileSync(join(dir, ".docs-policy.yml"), "utf8"));
  assert.equal(policy.manifest, "2027-q1");
  const wf = readFileSync(join(dir, ".github/workflows/doc-audit.yml"), "utf8");
  // Pinned to the tag's commit, with the tag beside it.
  const sha = git(src, "rev-parse", "doc-v0.3.0^{commit}");
  assert.match(wf, new RegExp(`doc-audit\\.yml@${sha} # doc-v0\\.3\\.0`));
  assert.match(wf, new RegExp(`ref: ${sha} # doc-v0\\.3\\.0`));
  assert.deepEqual(checkCompat(dir, { source: src }), []);
  // The token that opens the findings pull request is passed through untouched.
  assert.match(wf, /\n    secrets:\n      token: \$\{\{ secrets\.DOC_AUDIT_TOKEN \}\}/);
  const draft = join(src, "manifest", "releases", "2099-q1.json");
  writeFileSync(draft, JSON.stringify({ ...JSON.parse(readFileSync(join(src, "manifest", "releases", "2027-q1.json"), "utf8")), name: "2099-q1", status: "draft" }));
  assert.throws(() => syncManifest(dir, "2099-q1", { source: src }), /draft; pin a released one/);
});

test("check-compat flags a workflow pinned off the manifest", () => {
  const dir = consumer();
  const src = sourceWithRelease();
  generate(dir, { answers: { project_name: "ledger" }, apply: true, source: src });
  const wf = join(dir, ".github/workflows/doc-audit.yml");
  const text = readFileSync(wf, "utf8");
  writeFileSync(wf, text.replace(/doc-audit\.yml@\S+ # doc-v0\.3\.0/, "doc-audit.yml@main"));
  let p = checkCompat(dir, { source: src });
  assert.ok(p.some((x) => /calls doc-audit at main; manifest 2027-q1 pins doc-v0\.3\.0/.test(x)), p.join("\n"));
  // A commit that is not the tag's, even with the right tag beside it.
  writeFileSync(wf, text.replace(/doc-audit\.yml@\S+ #/, `doc-audit.yml@${"0".repeat(40)} #`));
  p = checkCompat(dir, { source: src });
  assert.ok(p.some((x) => /calls doc-audit at 0{40}, which is not the commit of doc-v0\.3\.0/.test(x)), p.join("\n"));
  // The tag itself, as generator 0.1.2 and earlier wrote it, still passes.
  writeFileSync(wf, text.replace(/@\S+ # doc-v0\.3\.0/, "@doc-v0.3.0").replace(/ref: \S+ # doc-v0\.3\.0/, "ref: doc-v0.3.0"));
  assert.deepEqual(checkCompat(dir, { source: src }), []);
});

test("success test: adopt by tag, run the doc audit on the worked example, open a PR with a schema-valid finding", () => {
  // 1. Generate the consumer and merge the generated pull request.
  const dir = consumer();
  const src = sourceWithRelease();
  const init = generate(dir, { answers: { project_name: "ledger" }, apply: true, source: src });
  git(dir, "switch", "-q", "main");
  git(dir, "merge", "-q", init.branch);
  // 2. It adopts doc-v0.3.0 by tag through a released manifest.
  assert.deepEqual(checkCompat(dir, { source: src }), []);
  const wf = readFileSync(join(dir, ".github/workflows/doc-audit.yml"), "utf8");
  assert.match(wf, /uses: samhughes-fea\/repository-guidelines\/\.github\/workflows\/doc-audit\.yml@[0-9a-f]{40} # doc-v0\.3\.0/);
  // 3. Run what the reusable doc-audit workflow runs: detect into the store.
  const doc = join(DEFAULT_SOURCE, "machinery", "documentation", "bin", "cli.js");
  const out = JSON.parse(execFileSync("node", [doc, "detect", dir, "--policy", join(dir, ".docs-policy.yml"), "--store", join(dir, ".docs-findings")], { encoding: "utf8" }));
  assert.ok(out.findings.some((f) => f.subclass === "boundary_leak" && f.module === "src/ledger/export.py"));
  // 4. The pull request: the findings on their own branch, main untouched.
  const before = git(dir, "rev-parse", "main");
  git(dir, "switch", "-q", "-c", "devloop/doc-audit-1");
  git(dir, "add", ".docs-findings");
  git(dir, "commit", "-q", "-m", "docs: file documentation findings from doc-audit");
  assert.equal(git(dir, "rev-parse", "main"), before);
  assert.deepEqual(validate(dir, { source: src }), []);
  // 5. A second audit files nothing new.
  const again = JSON.parse(execFileSync("node", [doc, "detect", dir, "--policy", join(dir, ".docs-policy.yml"), "--store", join(dir, ".docs-findings")], { encoding: "utf8" }));
  assert.deepEqual(again.findings, []);
});

test("the CLI: dry run by default, exit 2 on bad usage, 1 on problems", () => {
  const dir = consumer();
  const out = execFileSync("node", [CLI, "init", dir], { encoding: "utf8" });
  assert.match(out, /dry run: 6 file\(s\) would change/);
  const status = (args) => {
    try {
      execFileSync("node", [CLI, ...args], { stdio: "pipe" });
      return 0;
    } catch (e) {
      return e.status;
    }
  };
  assert.equal(status(["init"]), 2);
  assert.equal(status(["validate", dir]), 1);
});
