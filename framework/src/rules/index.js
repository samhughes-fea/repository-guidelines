// The fourteen non-negotiable rules of START_HERE.md, as checks over a
// repository checkout. Each check returns a list of problems; an empty list
// means the rule holds. checkRepo runs them all.
//
// Several rules govern artifacts later phases build (machinery, adopters, the
// generator). Their checks run today and hold vacuously where the artifact does
// not exist yet; the tests prove each check fails on a violating fixture.

import { posix } from "node:path";
import { execFileSync } from "node:child_process";
import YAML from "yaml";
import { SchemaSet, DEFAULT_SCHEMAS_DIR } from "../validators/schemas.js";
import { assertDisposition } from "../validators/disposition.js";
import { checkPublished, latestContractsTag } from "../validators/published.js";
import { JUDGE_TOOLS } from "../guards/bundle-reader.js";
import { checkManifest } from "../validators/manifest.js";
import { listFiles, readText, readJson, exists, subdirs } from "./files.js";

export const DETERMINISTIC_SHARE = 0.7;
export const TAG_PATTERNS = [/^(contracts|graph|doc|generator|standard)-v\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?$/, /^v\d+\.\d+\.\d+$/];

/** Finding stores this repository keeps: its own, and each worked example's. */
export function findingStores(root) {
  const stores = ["findings"];
  for (const d of subdirs(root, "conventions")) stores.push(`conventions/${d}/worked-example/findings`);
  return stores.filter((s) => exists(root, s));
}

function findingFiles(root) {
  return findingStores(root).flatMap((s) => listFiles(root, s).filter((f) => f.endsWith(".json")));
}

function schemaSet(opts) {
  return opts.schemas ?? new SchemaSet(opts.schemasDir ?? DEFAULT_SCHEMAS_DIR);
}

// Rule 1 -----------------------------------------------------------------
function additiveOnly(root, opts) {
  const ref = opts.baseRef ?? latestContractsTag(root);
  if (!ref) return [];
  return checkPublished(root, ref).problems;
}

// Rule 2 -----------------------------------------------------------------
function schemaVersionOnFindings(root, opts) {
  const set = schemaSet(opts);
  const problems = [];
  for (const f of findingFiles(root)) {
    let doc;
    try {
      doc = readJson(root, f);
    } catch (e) {
      problems.push(`${f}: not JSON (${e.message})`);
      continue;
    }
    if (!doc || typeof doc !== "object" || !("schema_version" in doc)) {
      problems.push(`${f}: no schema_version`);
      continue;
    }
    const r = set.validate("finding", doc);
    for (const e of r.errors) problems.push(`${f}: ${e}`);
  }
  return problems;
}

// Rule 3 -----------------------------------------------------------------
const PIN = /^\^(0\.\d+(\.\d+)?|[1-9]\d*(\.\d+){0,2})$/;

export function contractsPinProblem(range) {
  if (typeof range !== "string") return "no version range";
  if (!PIN.test(range)) return `"${range}" is not a caret range on one major (use ^<major>, or ^0.<minor> before 1.0)`;
  return null;
}

function pinsContractsByMajor(root) {
  const problems = [];
  // The contracts package itself is exempt; every other package that uses it pins it.
  const manifests = listFiles(root).filter((f) => f.endsWith("package.json") && !f.startsWith("framework/"));
  for (const f of manifests) {
    const pkg = readJson(root, f);
    for (const field of ["dependencies", "devDependencies", "peerDependencies", "optionalDependencies"]) {
      const range = pkg[field]?.["@devloop/contracts"];
      if (range === undefined) continue;
      const p = contractsPinProblem(range);
      if (p) problems.push(`${f}: ${field} @devloop/contracts ${p}`);
    }
  }
  return problems;
}

// Rule 4 -----------------------------------------------------------------
export function policyFiles(root) {
  const candidates = [".docs-policy.yml", "adopters/templates/.docs-policy.yml"];
  for (const f of listFiles(root, "adopters/copier")) if (/\.docs-policy\.ya?ml$/.test(f)) candidates.push(f);
  return candidates.filter((f) => exists(root, f));
}

function pinsManifest(root, opts) {
  const set = schemaSet(opts);
  const problems = [...checkManifest(root)];
  const releases = new Set(listFiles(root, "manifest/releases").map((f) => posix.basename(f, ".json")));
  for (const f of policyFiles(root)) {
    const text = readText(root, f);
    if (text.includes("{{")) continue; // a Copier template; checked after rendering
    let doc;
    try {
      doc = YAML.parse(text);
    } catch (e) {
      problems.push(`${f}: not YAML (${e.message})`);
      continue;
    }
    const r = set.validate("policy", doc);
    for (const e of r.errors) problems.push(`${f}: ${e}`);
    if (doc?.manifest && releases.size && !releases.has(doc.manifest)) {
      problems.push(`${f}: manifest ${doc.manifest} is not in manifest/releases/`);
    }
  }
  return problems;
}

// Rule 5 -----------------------------------------------------------------
function machineryDomains(root) {
  return subdirs(root, "machinery").filter((d) => exists(root, `machinery/${d}/judges`) || exists(root, `machinery/${d}/detectors`));
}

function detectorsBeforeJudges(root) {
  const problems = [];
  for (const d of machineryDomains(root)) {
    const base = `machinery/${d}`;
    const hasJudges = subdirs(root, `${base}/judges`).length > 0;
    if (!exists(root, `${base}/registry.json`)) {
      if (hasJudges) problems.push(`${base}: judges without registry.json (subclass -> detector:* | judge:*)`);
      continue;
    }
    const reg = readJson(root, `${base}/registry.json`);
    const entries = Object.entries(reg.subclasses ?? {});
    if (!entries.length) {
      problems.push(`${base}/registry.json: no subclasses`);
      continue;
    }
    const det = entries.filter(([, by]) => typeof by === "string" && by.startsWith("detector:")).length;
    const share = det / entries.length;
    if (share < DETERMINISTIC_SHARE) {
      problems.push(`${base}: ${det} of ${entries.length} subclasses are detected deterministically (${Math.round(share * 100)}%); at least ${DETERMINISTIC_SHARE * 100}% must be`);
    }
    for (const [sub, by] of entries) {
      if (typeof by !== "string" || !/^(detector|judge):/.test(by)) problems.push(`${base}/registry.json: ${sub} -> ${JSON.stringify(by)} is neither detector:* nor judge:*`);
      if (typeof by === "string" && by.startsWith("detector:") && !exists(root, `${base}/detectors/${by.slice(9)}`)) {
        problems.push(`${base}/registry.json: ${sub} names ${by}, which has no detectors/${by.slice(9)}/`);
      }
    }
  }
  return problems;
}

// Rule 6 -----------------------------------------------------------------
function mechanismsAdjudicate(root) {
  const problems = [];
  for (const f of findingFiles(root)) {
    let doc;
    try {
      doc = readJson(root, f);
    } catch {
      continue; // rule 2 reports it
    }
    if (!doc?.disposition && doc?.status !== "resolved") continue; // untriaged is allowed in a store
    for (const e of assertDisposition(doc)) problems.push(`${f}: ${e}`);
  }
  return problems;
}

// Rule 7 -----------------------------------------------------------------
function noLlmAuthority(root, opts) {
  const set = schemaSet(opts);
  const problems = [];
  const bundles = subdirs(root, "conventions").flatMap((d) => listFiles(root, `conventions/${d}/worked-example/bundles`));
  for (const f of bundles.filter((b) => b.endsWith(".json"))) {
    const doc = readJson(root, f);
    for (const n of doc.symbols ?? []) {
      if (n.summary_source === "inferred" && n.authoritative !== false) problems.push(`${f}: ${n.id} is inferred but not marked authoritative: false`);
    }
    for (const c of doc.layout?.children ?? []) {
      if (c.summary_source === "inferred" && c.authoritative === true) problems.push(`${f}: ${c.path} is inferred but marked authoritative`);
    }
    const r = set.validate("context-bundle", doc);
    for (const e of r.errors) problems.push(`${f}: ${e}`);
  }
  for (const f of findingFiles(root)) {
    let doc;
    try {
      doc = readJson(root, f);
    } catch {
      continue;
    }
    const g = doc?.evidence?.graph_evidence;
    if (g && /^(semantic|llm):/.test(g.extractor ?? "") && g.authoritative !== false) problems.push(`${f}: LLM-derived graph_evidence marked authoritative`);
  }
  return problems;
}

// Rule 8 -----------------------------------------------------------------
const AUTO_MERGE = [
  [/gh\s+pr\s+merge/, "gh pr merge"],
  [/--auto\b/, "--auto (auto-merge)"],
  [/enable[_-]?pr[_-]?auto[_-]?merge|enablePullRequestAutoMerge|automerge\s*:\s*true/i, "auto-merge"],
  [/merge_pull_request|pulls\/[^\s/]+\/merge/, "merge API call"],
  [/git\s+push\b[^\n]*\b(HEAD:)?(refs\/heads\/)?(main|master)\b/, "push to a default branch"],
];

export function autoMergeProblems(name, text) {
  return AUTO_MERGE.filter(([re]) => re.test(text)).map(([, what]) => `${name}: ${what}`);
}

function neverAutoMerge(root) {
  const files = [...listFiles(root, ".github/workflows"), ...listFiles(root, "adopters"), ...listFiles(root, "generator").filter((f) => !f.includes("/tests/"))];
  return files.flatMap((f) => autoMergeProblems(f, readText(root, f)));
}

// Rule 9 -----------------------------------------------------------------
const PLATFORM = [
  [/id-token\s*:\s*write/, "OIDC (id-token: write)"],
  [/^\s*environment\s*:/m, "deployment environment"],
  [/\brulesets?\b/i, "ruleset"],
  [/branch[_ -]protection/i, "branch protection"],
  [/\/orgs\/[^\s/]+\/(settings|members|teams|actions\/permissions)|org(anization)?[_-]settings/i, "organisation settings"],
];

export function platformProblems(name, text) {
  return PLATFORM.filter(([re]) => re.test(text)).map(([, what]) => `${name}: scaffolds ${what}, which belongs to platform-infra`);
}

function platformInfraOutOfScope(root) {
  const problems = [];
  if (!exists(root, "out-of-scope/platform-infra.md")) problems.push("out-of-scope/platform-infra.md is missing");
  const files = [...listFiles(root, "adopters"), ...listFiles(root, "generator").filter((f) => !f.includes("/tests/"))].filter((f) => !f.endsWith(".md"));
  for (const f of files) problems.push(...platformProblems(f, readText(root, f)));
  return problems;
}

// Rule 10 ----------------------------------------------------------------
function consumerArtifactsGenerated(root) {
  const problems = [];
  for (const name of subdirs(root, "adopters")) {
    if (!["copier", "templates"].includes(name)) problems.push(`adopters/${name}/: adopters ships only copier/ and templates/`);
  }
  for (const f of listFiles(root, "adopters")) {
    if (/(^|\/)\.docs-findings\/(?!\.gitkeep$)/.test(f)) problems.push(`${f}: a consumer's findings are not hosted here`);
  }
  // A consumer's own files outside adopters/: a stray .docs-findings store.
  for (const f of listFiles(root)) {
    if (f.startsWith("adopters/")) continue;
    if (/(^|\/)\.docs-findings\//.test(f)) problems.push(`${f}: consumer-side findings store outside adopters/`);
  }
  return problems;
}

// Rule 11 ----------------------------------------------------------------
/** The splittable unit a path belongs to, e.g. machinery/graph or framework. */
export function unitOf(path) {
  const [top, second] = path.split("/");
  if (["machinery", "conventions"].includes(top)) return second && path.split("/").length > 2 ? `${top}/${second}` : top;
  return top;
}

// Statement-level imports only: a line that starts with import/export ... from,
// a bare import "x", or a const/let/var binding of require("x") or import("x").
const JS_IMPORT = /^\s*(?:(?:import|export)\s[^'"]*?from\s*|import\s*|(?:const|let|var)\s+[^=]+=\s*(?:await\s+)?(?:require|import)\s*\(\s*)['"]([^'"]+)['"]/gm;
const PY_IMPORT = /^\s*from\s+(\.+)([\w.]*)\s+import\b/gm;

export function importProblems(file, text) {
  const problems = [];
  const unit = unitOf(file);
  const dir = posix.dirname(file);
  if (/\.(m?js|cjs|ts|mts)$/.test(file)) {
    for (const m of text.matchAll(JS_IMPORT)) {
      const spec = m[1];
      if (!spec.startsWith(".")) {
        if (/^(machinery|conventions|framework|generator|adopters|manifest)\//.test(spec)) problems.push(`${file}: imports ${spec} by repository path`);
        continue;
      }
      const target = posix.normalize(posix.join(dir, spec));
      if (target.startsWith("..") || unitOf(target) !== unit) problems.push(`${file}: imports ${spec}, outside ${unit}/ (use the package name)`);
    }
  }
  if (file.endsWith(".py")) {
    for (const m of text.matchAll(PY_IMPORT)) {
      const up = m[1].length - 1;
      const parts = dir.split("/");
      const base = parts.slice(0, Math.max(0, parts.length - up)).join("/");
      const target = posix.join(base, ...(m[2] ? m[2].split(".") : []));
      if (up >= parts.length || unitOf(target) !== unit) problems.push(`${file}: relative import ${m[1]}${m[2]} leaves ${unit}/`);
    }
  }
  return problems;
}

const UNITS = ["framework", "machinery", "conventions", "generator", "adopters", "manifest", "examples"];

function subtreeSplittable(root) {
  const files = UNITS.flatMap((u) => listFiles(root, u)).filter((f) => !f.includes("/tests/fixtures/"));
  return files.filter((f) => /\.(m?js|cjs|ts|mts|py)$/.test(f)).flatMap((f) => importProblems(f, readText(root, f)));
}

// Rule 12 ----------------------------------------------------------------
export function tagProblem(tag) {
  return TAG_PATTERNS.some((re) => re.test(tag)) ? null : `tag ${tag} is not <component>-vX.Y.Z (contracts, graph, doc, generator, standard) or the iteration tag vX.Y.Z`;
}

function perDomainTags(root, opts) {
  let tags = opts.tags;
  if (!tags) {
    try {
      tags = execFileSync("git", ["tag", "--list"], { cwd: root, encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] }).split("\n").filter(Boolean);
    } catch {
      tags = [];
    }
  }
  return tags.map(tagProblem).filter(Boolean);
}

// Rule 13 ----------------------------------------------------------------
function judgesReadOnlyBundles(root) {
  const problems = [];
  for (const d of subdirs(root, "machinery")) {
    for (const j of subdirs(root, `machinery/${d}/judges`)) {
      const f = `machinery/${d}/judges/${j}/tools.json`;
      if (!exists(root, f)) {
        problems.push(`machinery/${d}/judges/${j}: no tools.json; the tool surface must be configured, not described`);
        continue;
      }
      const tools = readJson(root, f).tools;
      if (!Array.isArray(tools)) problems.push(`${f}: tools must be an array`);
      else for (const t of tools) if (!JUDGE_TOOLS.includes(t)) problems.push(`${f}: tool ${t} is outside graphify + read(file_in_bundle)`);
    }
  }
  return problems;
}

// Rule 14 ----------------------------------------------------------------
function dogfood(root, opts) {
  const problems = [];
  if (!exists(root, ".github/workflows/self-check.yml")) problems.push(".github/workflows/self-check.yml is missing");
  if (!exists(root, "findings")) problems.push("findings/ is missing");
  if (opts.requireOwnFinding && !listFiles(root, "findings").some((f) => f.endsWith(".json"))) {
    problems.push("findings/ holds no finding: a dogfooded framework that finds nothing about itself is decoration");
  }
  return problems;
}

export const RULES = [
  { id: 1, title: "Additive-only schema changes", check: additiveOnly },
  { id: 2, title: "Every finding carries schema_version", check: schemaVersionOnFindings },
  { id: 3, title: "Machinery pins contracts by major", check: pinsContractsByMajor },
  { id: 4, title: "Consumers pin a manifest version", check: pinsManifest },
  { id: 5, title: "Detectors before judges", check: detectorsBeforeJudges },
  { id: 6, title: "Agents propose; mechanisms adjudicate", check: mechanismsAdjudicate },
  { id: 7, title: "No LLM-derived authority", check: noLlmAuthority },
  { id: 8, title: "Never auto-merge", check: neverAutoMerge },
  { id: 9, title: "platform-infra is out of scope", check: platformInfraOutOfScope },
  { id: 10, title: "Consumer-side artifacts are generated, not hosted", check: consumerArtifactsGenerated },
  { id: 11, title: "Every top-level directory is subtree-splittable", check: subtreeSplittable },
  { id: 12, title: "Per-domain git tags", check: perDomainTags },
  { id: 13, title: "Agents read only bundle-surfaced files", check: judgesReadOnlyBundles },
  { id: 14, title: "Dogfood from the first commit", check: dogfood },
];

/** Run every rule. @returns {{id, title, problems: string[]}[]} */
export function checkRepo(root, opts = {}) {
  const only = opts.only ? new Set(opts.only) : null;
  return RULES.filter((r) => !only || only.has(r.id)).map((r) => ({ id: r.id, title: r.title, problems: r.check(root, opts) }));
}
