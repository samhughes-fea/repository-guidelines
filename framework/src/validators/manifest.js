// Manifest releases (rule 4): manifest/releases/<name>.json names one tested,
// coherent set of component versions. Consumers pin a release by name; this
// module checks that every release is internally consistent:
//
// - the file name, the `release` field and the name pattern agree;
// - every component is a known one, at a semver version;
// - a released manifest names only versions whose git tag exists, and the
//   package.json at that tag carries the same version;
// - a draft manifest names versions equal to the working tree's package.json;
// - every component that depends on @devloop/contracts accepts the contracts
//   version the manifest pins (the cross-domain compatibility check);
// - releases are in order and at most one is a draft.

import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { listFiles, readJson, exists } from "../rules/files.js";

/** Component name -> where its package lives and the tag prefix it releases under. */
export const COMPONENTS = Object.freeze({
  contracts: { dir: "framework", tag: "contracts", pkg: "@devloop/contracts" },
  graph: { dir: "machinery/graph", tag: "graph", pkg: "@devloop/graph" },
  // Until machinery/documentation has a package, the doc domain is the
  // convention alone and its version is the newest heading of its CHANGELOG.
  doc: { dir: "machinery/documentation", tag: "doc", pkg: "@devloop/documentation", changelog: "conventions/documentation/CHANGELOG.md" },
});

const CHANGELOG_VERSION = /^## \[?v?(\d+\.\d+\.\d+)\]?/m;

/**
 * The version a component is at in a checkout: its package.json version, or,
 * without one, the newest "## X.Y.Z" heading of its changelog. Null if neither.
 * @returns {{version: string, dir: string} | null}
 */
export function componentVersion(root, spec) {
  if (exists(root, `${spec.dir}/package.json`)) return { version: readJson(root, `${spec.dir}/package.json`).version, dir: spec.dir };
  if (spec.changelog && exists(root, spec.changelog)) {
    const m = CHANGELOG_VERSION.exec(readFileSync(join(root, spec.changelog), "utf8"));
    if (m) return { version: m[1], dir: dirname(spec.changelog) };
  }
  return null;
}

const NAME = /^[0-9]{4}-q[1-4]$/;
const SEMVER = /^v(\d+)\.(\d+)\.(\d+)$/;
const FIELDS = new Set(["release", "status", "components", "notes"]);

function git(root, args) {
  return execFileSync("git", args, { cwd: root, encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] });
}

function tagExists(root, tag) {
  try {
    git(root, ["rev-parse", "--verify", "--quiet", `refs/tags/${tag}^{commit}`]);
    return true;
  } catch {
    return false;
  }
}

function packageAt(root, ref, dir) {
  try {
    return JSON.parse(git(root, ["show", `${ref}:${dir}/package.json`]));
  } catch {
    return null;
  }
}

/** Does a caret range (^X, ^X.Y, ^X.Y.Z, as rule 3 allows) accept version "X.Y.Z"? */
export function caretAccepts(range, version) {
  const r = /^\^(\d+)(?:\.(\d+))?(?:\.(\d+))?$/.exec(range ?? "");
  const v = /^(\d+)\.(\d+)\.(\d+)$/.exec(version ?? "");
  if (!r || !v) return false;
  const [rM, rm, rp] = [+r[1], r[2] === undefined ? null : +r[2], r[3] === undefined ? null : +r[3]];
  const [vM, vm, vp] = [+v[1], +v[2], +v[3]];
  if (vM !== rM) return false;
  if (rM > 0) {
    if (rm === null) return true;
    return vm > rm || (vm === rm && vp >= (rp ?? 0));
  }
  // ^0.Y[.Z]: locked to the minor.
  if (rm === null) return false; // ^0 floats across breaking minors; rule 3 refuses it
  return vm === rm && vp >= (rp ?? 0);
}

/** Check one parsed release document. @returns string[] problems */
export function checkRelease(root, name, doc) {
  const p = [];
  const at = `manifest/releases/${name}.json`;
  if (!doc || typeof doc !== "object" || Array.isArray(doc)) return [`${at}: not an object`];
  for (const k of Object.keys(doc)) if (!FIELDS.has(k)) p.push(`${at}: unknown field ${k}`);
  if (!NAME.test(name)) p.push(`${at}: the name must be <year>-q<1-4>`);
  if (doc.release !== name) p.push(`${at}: release is ${JSON.stringify(doc.release)}, the file is ${name}`);
  if (!["draft", "released"].includes(doc.status)) p.push(`${at}: status must be draft or released`);
  const comps = doc.components;
  if (!comps || typeof comps !== "object" || !Object.keys(comps).length) {
    p.push(`${at}: components must name at least one component`);
    return p;
  }
  if (!("contracts" in comps)) p.push(`${at}: every release pins contracts`);

  const versions = {};
  for (const [c, version] of Object.entries(comps)) {
    const spec = COMPONENTS[c];
    if (!spec) {
      p.push(`${at}: unknown component ${c} (known: ${Object.keys(COMPONENTS).join(", ")})`);
      continue;
    }
    const m = SEMVER.exec(version ?? "");
    if (!m) {
      p.push(`${at}: ${c} ${JSON.stringify(version)} is not vX.Y.Z`);
      continue;
    }
    const bare = version.slice(1);
    const tag = `${spec.tag}-${version}`;
    let pkg;
    if (doc.status === "released") {
      if (!tagExists(root, tag)) {
        p.push(`${at}: ${c} ${version} has no tag ${tag}; a released manifest names only tagged versions`);
        continue;
      }
      pkg = packageAt(root, tag, spec.dir);
      if (!pkg) p.push(`${at}: ${tag} has no ${spec.dir}/package.json`);
    } else {
      pkg = exists(root, `${spec.dir}/package.json`) ? readJson(root, `${spec.dir}/package.json`) : null;
      if (!pkg) p.push(`${at}: ${c} has no ${spec.dir}/package.json yet`);
    }
    if (pkg && pkg.version !== bare) p.push(`${at}: ${c} pins ${version}, but ${spec.dir}/package.json is ${pkg.version}`);
    if (pkg && pkg.name !== spec.pkg) p.push(`${at}: ${spec.dir}/package.json is ${pkg.name}, expected ${spec.pkg}`);
    versions[c] = { bare, pkg };
  }

  // Cross-domain compatibility: each component accepts the pinned contracts.
  const contracts = versions.contracts?.bare;
  for (const [c, { pkg }] of Object.entries(versions)) {
    if (c === "contracts" || !pkg || !contracts) continue;
    const range = pkg.dependencies?.["@devloop/contracts"] ?? pkg.peerDependencies?.["@devloop/contracts"];
    if (range === undefined) p.push(`${at}: ${c} does not depend on @devloop/contracts`);
    else if (!caretAccepts(range, contracts)) p.push(`${at}: ${c} needs @devloop/contracts ${range}, the release pins ${contracts}`);
  }
  return p;
}

/** Check every release in a checkout. @returns string[] problems */
export function checkManifest(root) {
  const files = listFiles(root, "manifest/releases").filter((f) => f.endsWith(".json"));
  const p = [];
  if (!files.length) return exists(root, "manifest") ? ["manifest/releases/ holds no release"] : [];
  const names = [];
  for (const f of files) {
    const name = f.slice("manifest/releases/".length, -".json".length);
    let doc;
    try {
      doc = readJson(root, f);
    } catch (e) {
      p.push(`${f}: not JSON (${e.message})`);
      continue;
    }
    names.push([name, doc?.status]);
    p.push(...checkRelease(root, name, doc));
  }
  const drafts = names.filter(([, s]) => s === "draft").map(([n]) => n);
  if (drafts.length > 1) p.push(`manifest/releases/: more than one draft (${drafts.join(", ")})`);
  const sorted = names.map(([n]) => n).sort();
  for (const d of drafts) if (d !== sorted[sorted.length - 1]) p.push(`manifest/releases/${d}.json: only the newest release may be a draft`);
  return p;
}

/**
 * Tags a release should create: for each component with a version (see
 * componentVersion), <tag prefix>-v<version>, when that tag does not exist yet.
 * @returns {{component: string, tag: string, dir: string, previous: string|null}[]}
 */
export function pendingTags(root) {
  const out = [];
  for (const [component, spec] of Object.entries(COMPONENTS)) {
    const at = componentVersion(root, spec);
    if (!at) continue;
    const { version, dir } = at;
    const tag = `${spec.tag}-v${version}`;
    if (tagExists(root, tag)) continue;
    let previous = null;
    try {
      previous = git(root, ["tag", "--list", `${spec.tag}-v*`, "--sort=-v:refname"]).split("\n").filter(Boolean)[0] ?? null;
    } catch {
      previous = null;
    }
    out.push({ component, tag, dir, previous });
  }
  return out;
}
