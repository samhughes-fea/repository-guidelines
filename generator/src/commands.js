// The generator's commands. Iteration 1 works on a local path only; GitHub API
// integration is deferred (BACKLOG.md).
//
// Every command that writes is a dry run unless apply is set. With apply, in a
// git repository, the changes are committed on a new branch for a pull request;
// the generator never commits to the branch it found checked out, and never
// pushes (rule 8).

import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { parse, stringify } from "yaml";
import { SchemaSet, checkRelease } from "@devloop/contracts";
import { loadTemplate, render } from "./template.js";
import { plan, regions } from "./regions.js";

const HERE = dirname(fileURLToPath(import.meta.url));
export const GENERATOR_VERSION = JSON.parse(readFileSync(join(HERE, "..", "package.json"), "utf8")).version;
/** This repository, where the template and the manifest releases live. */
export const DEFAULT_SOURCE = resolve(HERE, "..", "..");
export const ANSWERS = ".copier-answers.yml";
const STORE = ".docs-findings";

const read = (p) => (existsSync(p) ? readFileSync(p, "utf8") : null);

function git(dir, ...args) {
  return execFileSync("git", args, { cwd: dir, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] }).trim();
}
const isRepo = (dir) => {
  try {
    return git(dir, "rev-parse", "--is-inside-work-tree") === "true";
  } catch {
    return false;
  }
};

/** The commit a tag points at in the source repository, or null. */
export function tagCommit(source, tag) {
  try {
    return git(source, "rev-parse", "--verify", "--quiet", `refs/tags/${tag}^{commit}`) || null;
  } catch {
    return null;
  }
}

/** Answers recorded by an earlier init (Copier's answers file), if any. */
export function recordedAnswers(target) {
  const text = read(join(target, ANSWERS));
  if (!text) return {};
  const doc = parse(text) ?? {};
  return Object.fromEntries(Object.entries(doc).filter(([k]) => !k.startsWith("_")).map(([k, v]) => [k, String(v)]));
}

function answersFile(tpl, answers) {
  const body = Object.fromEntries(Object.keys(tpl.questions).filter((k) => k in answers).map((k) => [k, answers[k]]));
  return `# Written by the devloop generator; do not edit. Copier reads it too.\n${stringify({ _src_path: "adopters/copier", ...body })}`;
}

/**
 * Plan (and with apply, make) the changes that render the template into target.
 * @returns {{ changes: {path, action, reason?}[], branch: string|null, committed: boolean, answers: object }}
 */
export function generate(target, { answers = {}, apply = false, source = DEFAULT_SOURCE, branch = "devloop/init", message } = {}) {
  const tpl = loadTemplate(join(source, "adopters", "copier"));
  const all = { ...tpl.defaults, ...recordedAnswers(target), ...answers, generator_version: GENERATOR_VERSION };
  // The workflow is pinned to the commit of the doc-v* tag, because a tag can move.
  if (!("doc_sha" in answers)) {
    const sha = tagCommit(source, all.doc_ref);
    if (sha) all.doc_sha = sha;
    else if (all.doc_ref !== tpl.defaults.doc_ref || all.doc_sha !== tpl.defaults.doc_sha) {
      throw new Error(`cannot resolve ${all.doc_ref} in ${source}: fetch its tags (git fetch --tags)`);
    }
  }
  const files = [...render(tpl, all), { path: ANSWERS, content: answersFile(tpl, all) }];
  const changes = files.map((f) => {
    const existing = read(join(target, f.path));
    // The answers file is the generator's own record: always rewritten.
    const p = f.path === ANSWERS ? (existing === f.content ? { action: "unchanged" } : { action: existing === null ? "create" : "update", content: f.content }) : plan(existing, f.content);
    return { path: f.path, ...p };
  });
  const result = { changes: changes.map(({ content, ...c }) => c), branch: null, committed: false, answers: all };
  const todo = changes.filter((c) => c.action === "create" || c.action === "update");
  if (!apply || !todo.length) return result;
  const conflicts = changes.filter((c) => c.action === "conflict");
  if (conflicts.length) throw new Error(`refusing to apply: ${conflicts.map((c) => `${c.path} (${c.reason})`).join("; ")}`);

  const repo = isRepo(target);
  if (repo) {
    if (git(target, "status", "--porcelain")) throw new Error("refusing to apply: the target has uncommitted changes");
    const exists = (() => {
      try {
        git(target, "rev-parse", "--verify", "--quiet", `refs/heads/${branch}`);
        return true;
      } catch {
        return false;
      }
    })();
    if (exists) throw new Error(`refusing to apply: branch ${branch} already exists`);
    git(target, "switch", "-q", "-c", branch);
  }
  for (const c of todo) {
    mkdirSync(dirname(join(target, c.path)), { recursive: true });
    writeFileSync(join(target, c.path), c.content);
  }
  if (repo) {
    git(target, "add", "--", ...todo.map((c) => c.path));
    git(target, "commit", "-q", "-m", message ?? `chore: adopt the documentation domain (template ${tpl.version}, generator ${GENERATOR_VERSION})`);
    result.branch = branch;
    result.committed = true;
  }
  return result;
}

/** Load manifest/releases/<name>.json from the source. */
export function loadRelease(source, name) {
  const p = join(source, "manifest", "releases", `${name}.json`);
  if (!existsSync(p)) throw new Error(`no manifest release ${name} (${p})`);
  return JSON.parse(readFileSync(p, "utf8"));
}

/** Pin a manifest release: the policy's manifest and the workflow's doc-v* tag follow it. */
export function syncManifest(target, release, { apply = false, source = DEFAULT_SOURCE, allowDraft = false } = {}) {
  const doc = loadRelease(source, release);
  if (doc.status !== "released" && !allowDraft) throw new Error(`manifest release ${release} is ${doc.status}; pin a released one`);
  const docVersion = doc.components?.doc;
  if (!docVersion) throw new Error(`manifest release ${release} has no doc component`);
  return generate(target, {
    apply,
    source,
    answers: { manifest_release: release, doc_ref: `doc-${docVersion}` },
    branch: `devloop/sync-${release}`,
    message: `chore: pin manifest release ${release} (doc-${docVersion})`,
  });
}

/** Problems with a consumer's generated files and findings. */
export function validate(target, { source = DEFAULT_SOURCE } = {}) {
  const p = [];
  const set = new SchemaSet();
  const policyText = read(join(target, ".docs-policy.yml"));
  let policy = null;
  if (!policyText) p.push(".docs-policy.yml is missing");
  else {
    try {
      policy = parse(policyText);
      for (const e of set.validate("policy", policy).errors) p.push(`.docs-policy.yml: ${e}`);
    } catch (e) {
      p.push(`.docs-policy.yml: ${e.message}`);
    }
  }
  if (policy?.manifest && !existsSync(join(source, "manifest", "releases", `${policy.manifest}.json`))) p.push(`.docs-policy.yml: manifest ${policy.manifest} is not a release`);
  if (!existsSync(join(target, "GENERATED.md"))) p.push("GENERATED.md is missing");
  if (!existsSync(join(target, ANSWERS))) p.push(`${ANSWERS} is missing`);
  for (const f of [".docs-policy.yml", ".github/workflows/doc-audit.yml", ".github/agents/doc-auditor.md", "GENERATED.md"]) {
    const text = read(join(target, f));
    if (text === null) continue;
    try {
      if (!regions(text).length) p.push(`${f}: its generated region was removed`);
    } catch (e) {
      p.push(`${f}: ${e.message}`);
    }
  }
  const store = join(target, STORE);
  if (existsSync(store)) {
    for (const name of readdirSync(store).filter((n) => n.endsWith(".json")).sort()) {
      try {
        const f = JSON.parse(readFileSync(join(store, name), "utf8"));
        for (const e of set.validate("finding", f).errors) p.push(`${STORE}/${name}: ${e}`);
        if (!f.context_acquired) p.push(`${STORE}/${name}: context_acquired is missing`);
      } catch (e) {
        p.push(`${STORE}/${name}: ${e.message}`);
      }
    }
  }
  return p;
}

/** Problems with the consumer's pins: release, tags, workflow ref, policy schema. */
export function checkCompat(target, { source = DEFAULT_SOURCE, allowDraft = false } = {}) {
  const p = [];
  const policyText = read(join(target, ".docs-policy.yml"));
  if (!policyText) return [".docs-policy.yml is missing"];
  const policy = parse(policyText) ?? {};
  const set = new SchemaSet();
  const major = Number(String(policy.schema_version ?? "").split(".")[0]);
  if (!set.accepted("policy").includes(major)) p.push(`.docs-policy.yml: policy schema ${policy.schema_version} is not accepted (accepted majors: ${set.accepted("policy").join(", ")})`);
  let release;
  try {
    release = loadRelease(source, policy.manifest);
  } catch (e) {
    return [...p, e.message];
  }
  if (release.status !== "released" && !allowDraft) p.push(`manifest ${policy.manifest} is ${release.status}; a consumer pins a released one`);
  p.push(...checkRelease(source, policy.manifest, release));
  const want = release.components?.doc ? `doc-${release.components.doc}` : null;
  if (!want) p.push(`manifest ${policy.manifest} has no doc component`);
  const wf = read(join(target, ".github/workflows/doc-audit.yml"));
  if (!wf) p.push(".github/workflows/doc-audit.yml is missing");
  else if (want) {
    // Each is the tag's commit with the tag in a comment, or (before generator
    // 0.1.3) the tag itself.
    const sha = tagCommit(source, want);
    const pinned = (m) => (m ? { at: m[1], tag: m[2] ?? m[1] } : null);
    const uses = pinned(/uses:\s*\S+\/\.github\/workflows\/doc-audit\.yml@(\S+)(?:[ \t]+#[ \t]*(\S+))?/.exec(wf));
    const ref = pinned(/^\s*ref:\s*(\S+)(?:[ \t]+#[ \t]*(\S+))?/m.exec(wf));
    for (const [what, pin] of [["calls doc-audit at", uses], ["passes ref", ref]]) {
      if (!pin || pin.tag !== want) p.push(`doc-audit.yml ${what} ${pin?.tag ?? "(none)"}; manifest ${policy.manifest} pins ${want}`);
      else if (pin.at !== want && pin.at !== sha) p.push(`doc-audit.yml ${what} ${pin.at}, which is not the commit of ${want}${sha ? ` (${sha})` : ""}`);
    }
  }
  return p;
}
