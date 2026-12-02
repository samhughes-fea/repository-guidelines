#!/usr/bin/env node
// devloop-graph: build the graph of a Python tree and query it.
//
//   graphify <root> <scope> [--depth N] [--max-tokens N] [--raw] [--include a,b]
//            [--src dir]... [--tests dir]... [--docs dir]...
//   query <name> <root> [arg] [--src dir]...    cycles | orphans | blast_radius <id> |
//                                               cohesion <dir> | hierarchy_conformance |
//                                               fan_in | fan_out | unmapped
//   extract <root> [--src dir]...               the whole graph as JSON
//
// Output is JSON on stdout. graphify validates its bundle against
// context-bundle/v1.json and exits 1 if it is invalid.

import { SchemaSet } from "@devloop/contracts";
import { extractGraph, graphToJSON } from "../extractors/index.js";
import { graphify } from "../graphify/index.js";
import { QUERIES } from "../queries/index.js";

function takeAll(args, flag) {
  const out = [];
  let i;
  while ((i = args.indexOf(flag)) !== -1) out.push(...args.splice(i, 2).slice(1));
  return out;
}
function take(args, flag) {
  const v = takeAll(args, flag);
  return v.length ? v[v.length - 1] : undefined;
}

export function main(argv) {
  const args = [...argv];
  const cmd = args.shift();
  const sources = takeAll(args, "--src");
  const tests = takeAll(args, "--tests");
  const docs = takeAll(args, "--docs");
  const opts = { ...(sources.length && { sources }), ...(tests.length && { tests }), ...(docs.length && { docs }) };
  const usage = () => {
    console.error("usage: devloop-graph graphify <root> <scope> [--depth N] [--max-tokens N] [--raw] | query <name> <root> [arg] | extract <root>");
    return 2;
  };
  if (cmd === "graphify") {
    const depth = Number(take(args, "--depth") ?? 1);
    const max = take(args, "--max-tokens");
    const include = take(args, "--include");
    const raw = args.includes("--raw");
    const [root, scope] = args.filter((a) => !a.startsWith("--"));
    if (!root || !scope) return usage();
    const bundle = graphify(extractGraph(root, opts), scope, {
      depth,
      ...(max !== undefined && { max_tokens: Number(max) }),
      ...(include && { include: include.split(",") }),
      raw,
    });
    const r = new SchemaSet().validate("context-bundle", bundle);
    console.log(JSON.stringify(bundle, null, 2));
    if (!r.ok) {
      for (const e of r.errors) console.error(`invalid bundle: ${e}`);
      return 1;
    }
    return 0;
  }
  if (cmd === "query") {
    const [name, root, arg] = args;
    const q = QUERIES[name];
    if (!q || !root) return usage();
    console.log(JSON.stringify(q(extractGraph(root, opts), arg), null, 2));
    return 0;
  }
  if (cmd === "extract") {
    if (!args[0]) return usage();
    console.log(JSON.stringify(graphToJSON(extractGraph(args[0], opts)), null, 2));
    return 0;
  }
  return usage();
}

process.exitCode = main(process.argv.slice(2));
