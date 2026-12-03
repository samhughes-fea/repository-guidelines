// Structural facts about a graph that the naming and layout detectors share:
// source roots, module-level dependency edges, directory units. Deterministic
// and cheap; built once per run.

import { posix } from "node:path";

const DEP = new Set(["import", "call", "reference"]);

export function structureOf(graph) {
  const nodes = graph.nodes;
  const children = new Map();
  const parent = new Map();
  for (const e of graph.edges) {
    if (e.type !== "contains") continue;
    if (!children.has(e.from)) children.set(e.from, []);
    children.get(e.from).push(e.to);
    parent.set(e.to, e.from);
  }
  const moduleOf = (id) => (nodes.get(id)?.kind === "module" ? id : nodes.get(id)?.module ?? null);

  // Module -> modules it depends on, and the reverse, test modules left out.
  const out = new Map();
  const inn = new Map();
  for (const e of graph.edges) {
    if (!DEP.has(e.type)) continue;
    const a = moduleOf(e.from);
    const b = moduleOf(e.to);
    if (!a || !b || a === b || nodes.get(a).test || nodes.get(b).test) continue;
    if (!out.has(a)) out.set(a, new Set());
    if (!inn.has(b)) inn.set(b, new Set());
    out.get(a).add(b);
    inn.get(b).add(a);
  }

  const dirs = [...nodes.values()].filter((n) => n.kind === "directory" && !n.test);
  // A source root is a directory no other directory contains (src/).
  const roots = new Set(dirs.filter((d) => nodes.get(parent.get(d.id))?.kind !== "directory").map((d) => d.id));
  const rootOf = (file) => [...roots].map((r) => nodes.get(r).file).find((r) => file === r || file.startsWith(`${r}/`)) ?? null;

  const modules = [...nodes.values()].filter((n) => n.kind === "module" && !n.test);
  const isEmptyPackage = (m) => m.package && !(children.get(m.id) ?? []).length;

  /** Direct units of a directory: child directories and modules, not an empty __init__. */
  const units = (dirId) =>
    (children.get(dirId) ?? []).map((c) => nodes.get(c)).filter((n) => n && !n.test && (n.kind === "directory" || (n.kind === "module" && !isEmptyPackage(n))));

  const dirOfModule = (m) => `dir:${posix.dirname(nodes.get(m).file)}`;
  const neighbours = (m) => new Set([...(out.get(m) ?? []), ...(inn.get(m) ?? [])]);

  return { nodes, children, parent, moduleOf, out, inn, dirs, roots, rootOf, modules, units, isEmptyPackage, dirOfModule, neighbours };
}

/** Connected components of ids under an adjacency function. */
export function componentsOf(ids, adjacent) {
  const left = new Set(ids);
  const comps = [];
  while (left.size) {
    const start = left.values().next().value;
    left.delete(start);
    const comp = [start];
    const stack = [start];
    while (stack.length) {
      for (const m of adjacent(stack.pop())) if (left.has(m)) {
        left.delete(m);
        comp.push(m);
        stack.push(m);
      }
    }
    comps.push(comp.sort());
  }
  return comps;
}
