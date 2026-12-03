#!/usr/bin/env node
// devloop-contracts: validate documents, check schema compatibility, assert
// finding dispositions, and run the repository rule checks.
//
//   validate --kind <kind> <file|dir>...      validate JSON or YAML documents
//   check-compat <old.json> <new.json>        compare two schema files
//   check-compat --base <git-ref> [--root .]  compare the schemas with a ref
//   assert-disposition <file|dir>...          check triage of findings (rule 6)
//   check-manifest [root]                     check manifest/releases/ is consistent
//   pending-tags [root]                       print "<tag> <previous tag or -> <dir> <commit or ->" per untagged version
//   check-repo [root] [--rule N]... [--require-own-finding]
//
// Exit status: 0 when everything passes, 1 when anything fails, 2 on usage.

import { readFileSync, statSync, readdirSync } from "node:fs";
import { join, resolve } from "node:path";
import YAML from "yaml";
import { SchemaSet, KINDS } from "./validators/schemas.js";
import { checkCompat } from "./validators/compat.js";
import { checkPublished } from "./validators/published.js";
import { assertDisposition } from "./validators/disposition.js";
import { checkRepo } from "./rules/index.js";
import { checkManifest, pendingTags } from "./validators/manifest.js";

function usage(msg) {
  if (msg) console.error(msg);
  console.error("usage: devloop-contracts validate --kind <kind> <path>... | check-compat (<old> <new> | --base <ref>) | assert-disposition <path>... | check-manifest [root] | check-repo [root]");
  return 2;
}

function expand(paths) {
  const out = [];
  for (const p of paths) {
    if (statSync(p).isDirectory()) {
      for (const n of readdirSync(p).sort()) if (/\.(json|ya?ml)$/.test(n)) out.push(join(p, n));
    } else out.push(p);
  }
  return out;
}

function load(path) {
  const text = readFileSync(path, "utf8");
  return /\.ya?ml$/.test(path) ? YAML.parse(text) : JSON.parse(text);
}

function take(args, flag) {
  const i = args.indexOf(flag);
  if (i === -1) return undefined;
  const [, v] = args.splice(i, 2);
  return v;
}

export function main(argv) {
  const [cmd, ...args] = argv;
  if (cmd === "validate") {
    const kind = take(args, "--kind");
    if (!KINDS.includes(kind)) return usage(`--kind must be one of ${KINDS.join(", ")}`);
    if (!args.length) return usage("no files");
    const set = new SchemaSet();
    let bad = 0;
    for (const f of expand(args)) {
      let r;
      try {
        r = set.validate(kind, load(f));
      } catch (e) {
        r = { ok: false, errors: [e.message] };
      }
      if (r.ok) console.log(`ok   ${f}`);
      else {
        bad++;
        for (const e of r.errors) console.log(`FAIL ${f}: ${e}`);
      }
    }
    return bad ? 1 : 0;
  }
  if (cmd === "check-compat") {
    const base = take(args, "--base");
    const root = take(args, "--root") ?? ".";
    let problems;
    if (base) {
      const r = checkPublished(resolve(root), base);
      console.log(`compared ${r.compared} schema file(s) with ${base}`);
      problems = r.problems;
    } else {
      if (args.length !== 2) return usage("check-compat needs <old> <new> or --base <ref>");
      const r = checkCompat(load(args[0]), load(args[1]));
      for (const a of r.additive) console.log(`additive ${a}`);
      problems = r.breaking;
    }
    for (const p of problems) console.log(`BREAKING ${p}`);
    if (!problems.length) console.log("compatible");
    return problems.length ? 1 : 0;
  }
  if (cmd === "assert-disposition") {
    if (!args.length) return usage("no files");
    let bad = 0;
    for (const f of expand(args)) {
      const errors = assertDisposition(load(f));
      if (errors.length) {
        bad++;
        for (const e of errors) console.log(`FAIL ${f}: ${e}`);
      } else console.log(`ok   ${f}`);
    }
    return bad ? 1 : 0;
  }
  if (cmd === "check-manifest") {
    const root = resolve(args[0] ?? ".");
    const problems = checkManifest(root);
    for (const p of problems) console.log(`FAIL ${p}`);
    if (!problems.length) console.log("manifest consistent");
    return problems.length ? 1 : 0;
  }
  if (cmd === "pending-tags") {
    for (const t of pendingTags(resolve(args[0] ?? "."))) console.log(`${t.tag} ${t.previous ?? "-"} ${t.dir} ${t.sha ?? "-"}`);
    return 0;
  }
  if (cmd === "check-repo") {
    const only = [];
    let v;
    while ((v = take(args, "--rule")) !== undefined) only.push(+v);
    const requireOwnFinding = args.includes("--require-own-finding");
    const root = resolve(args.filter((a) => !a.startsWith("--"))[0] ?? ".");
    const results = checkRepo(root, { only: only.length ? only : undefined, requireOwnFinding });
    let bad = 0;
    for (const r of results) {
      const mark = r.problems.length ? "FAIL" : "ok  ";
      console.log(`${mark} rule ${String(r.id).padStart(2)}  ${r.title}`);
      for (const p of r.problems) console.log(`       ${p}`);
      if (r.problems.length) bad++;
    }
    return bad ? 1 : 0;
  }
  return usage(cmd ? `unknown command ${cmd}` : undefined);
}

if (import.meta.url === `file://${process.argv[1]}` || process.argv[1]?.endsWith("/devloop-contracts")) {
  process.exitCode = main(process.argv.slice(2));
}
