#!/usr/bin/env node
// devloop-doc: the documentation domain's machinery.
//
//   detect <root> [--policy .docs-policy.yml] [--only coverage,xref,naming,layout]
//          (sources and docs default to the policy's scope.modules and docs_root)
//          [--first-id N] [--store dir] [--no-history]
//          [--src dir]... [--tests dir]... [--docs dir]...
//       Run the detectors. Prints {findings, signals} as JSON. With --store,
//       only findings the store does not hold yet (same class, module and
//       detector) are kept, numbered after the store's highest ID, and emitted
//       there through emit-finding (all or nothing).
//   emit-finding <file.json>... --store <dir> [--dry-run]
//       Validate findings and write them to a store; refuses the whole batch,
//       writing nothing and exiting 1, if any finding fails.
//
// The judges run through judges/harness.js with a model adapter; they have no
// command here until a consumer workflow supplies one (Phase 6).

import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { parse } from "yaml";
import { extractGraph } from "@devloop/graph";
import { runDetectors } from "../detectors/index.js";
import { emitFindings, newFindings } from "../emit.js";

function takeAll(args, flag) {
  const out = [];
  let i;
  while ((i = args.indexOf(flag)) !== -1) out.push(...args.splice(i, 2).slice(1));
  return out;
}
const take = (args, flag) => takeAll(args, flag).pop();

/** Source and doc roots from a policy's scope: "src/**" -> "src". */
export function scopeRoots(policy) {
  const root = (g) => g.replace(/\/\*\*.*$/, "").replace(/\/+$/, "");
  const sources = [...new Set((policy?.scope?.modules ?? []).map(root).filter((r) => r && !/[*?[]/.test(r)))];
  const docs = policy?.scope?.docs_root ? [root(policy.scope.docs_root)] : [];
  return { sources, docs };
}

function report({ written, refused }) {
  for (const r of refused) for (const p of r.problems) console.error(`refused ${r.finding_id}: ${p}`);
  for (const w of written) console.error(`wrote ${w}`);
  return refused.length ? 1 : 0;
}

export function main(argv) {
  const args = [...argv];
  const cmd = args.shift();
  const usage = () => {
    console.error("usage: devloop-doc detect <root> [--policy f] [--only a,b] [--store dir] | emit-finding <file>... --store <dir> [--dry-run]");
    return 2;
  };
  if (cmd === "detect") {
    const sources = takeAll(args, "--src");
    const tests = takeAll(args, "--tests");
    const docs = takeAll(args, "--docs");
    const policyFile = take(args, "--policy");
    const only = take(args, "--only");
    const firstId = Number(take(args, "--first-id") ?? 1);
    const store = take(args, "--store");
    const history = !args.includes("--no-history");
    const [root] = args.filter((a) => !a.startsWith("--"));
    if (!root) return usage();
    const policy = policyFile ? parse(readFileSync(policyFile, "utf8")) : undefined;
    // Without --src or --docs, the policy's scope says what to read.
    const scope = scopeRoots(policy);
    if (!sources.length) sources.push(...scope.sources);
    if (!docs.length) docs.push(...scope.docs);
    const graph = extractGraph(resolve(root), { ...(sources.length && { sources }), ...(tests.length && { tests }), ...(docs.length && { docs }), history });
    const result = runDetectors(graph, { policy, ...(only && { only: only.split(",") }), firstId });
    if (store) result.findings = newFindings(result.findings, store);
    console.log(JSON.stringify(result, null, 2));
    return store ? report(emitFindings(result.findings, store)) : 0;
  }
  if (cmd === "emit-finding") {
    const store = take(args, "--store");
    const dryRun = args.includes("--dry-run");
    const files = args.filter((a) => !a.startsWith("--"));
    if (!store || !files.length) return usage();
    const findings = [];
    for (const f of files) {
      try {
        findings.push(JSON.parse(readFileSync(f, "utf8")));
      } catch (e) {
        console.error(`refused ${f}: ${e.message}`);
        return 1;
      }
    }
    return report(emitFindings(findings, store, { dryRun }));
  }
  return usage();
}

process.exitCode = main(process.argv.slice(2));
