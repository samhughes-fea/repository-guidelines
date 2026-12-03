#!/usr/bin/env node
// devloop-generator: adopt and keep up to date the documentation domain in a
// consumer repository at a local path.
//
//   init <target> [--set key=value]... [--apply]
//   sync-manifest <target> <release> [--allow-draft] [--apply]
//   validate <target>
//   check-compat <target> [--allow-draft]
//
// All take [--source <this repository>]. init and sync-manifest are dry runs
// unless --apply; with --apply in a git repository they commit on a new branch
// (devloop/init, devloop/sync-<release>) for a pull request, and never push.

import { resolve } from "node:path";
import { generate, syncManifest, validate, checkCompat, DEFAULT_SOURCE } from "./commands.js";

function takeAll(args, flag) {
  const out = [];
  let i;
  while ((i = args.indexOf(flag)) !== -1) out.push(...args.splice(i, 2).slice(1));
  return out;
}

function show(result, apply) {
  for (const c of result.changes) console.log(`${c.action.padEnd(9)} ${c.path}${c.reason ? `  (${c.reason})` : ""}`);
  const todo = result.changes.filter((c) => c.action === "create" || c.action === "update").length;
  if (!apply) console.log(todo ? `dry run: ${todo} file(s) would change; re-run with --apply` : "nothing to change");
  else if (result.committed) console.log(`committed on ${result.branch}; open a pull request from it (the generator does not push)`);
  else console.log(todo ? "written (not a git repository: nothing committed)" : "nothing to change");
  return result.changes.some((c) => c.action === "conflict") ? 1 : 0;
}

export function main(argv) {
  const args = [...argv];
  const cmd = args.shift();
  const source = resolve(takeAll(args, "--source").pop() ?? DEFAULT_SOURCE);
  const sets = takeAll(args, "--set");
  const apply = args.includes("--apply");
  const allowDraft = args.includes("--allow-draft");
  const [target, arg] = args.filter((a) => !a.startsWith("--"));
  const usage = () => {
    console.error("usage: devloop-generator init|sync-manifest|validate|check-compat <target> [...] (see the header of src/cli.js)");
    return 2;
  };
  if (!target) return usage();
  const dir = resolve(target);
  try {
    if (cmd === "init") {
      const answers = Object.fromEntries(sets.map((s) => [s.slice(0, s.indexOf("=")), s.slice(s.indexOf("=") + 1)]));
      return show(generate(dir, { answers, apply, source }), apply);
    }
    if (cmd === "sync-manifest") {
      if (!arg) return usage();
      return show(syncManifest(dir, arg, { apply, source, allowDraft }), apply);
    }
    if (cmd === "validate" || cmd === "check-compat") {
      const problems = cmd === "validate" ? validate(dir, { source }) : checkCompat(dir, { source, allowDraft });
      for (const p of problems) console.error(p);
      if (!problems.length) console.log(`${cmd}: ok`);
      return problems.length ? 1 : 0;
    }
  } catch (e) {
    console.error(e.message);
    return 1;
  }
  return usage();
}

process.exitCode = main(process.argv.slice(2));
