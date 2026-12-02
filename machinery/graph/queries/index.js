// Deterministic graph queries. Each takes a graph from extractGraph and returns
// plain data. None reads files or calls a model.

import { posix } from "node:path";

const DEP_TYPES = new Set(["import", "call", "reference"]);

function codeModules(graph) {
  return [...graph.nodes.values()].filter((n) => n.kind === "module" && !n.test);
}

function moduleOf(graph, id) {
  const n = graph.nodes.get(id);
  if (!n) return null;
  return n.kind === "module" ? id : n.module ?? null;
}

/** Import cycles between modules (strongly connected components larger than one). */
export function cycles(graph) {
  const mods = codeModules(graph).map((n) => n.id);
  const adj = new Map(mods.map((m) => [m, []]));
  for (const e of graph.edges) if (e.type === "import" && adj.has(e.from) && adj.has(e.to)) adj.get(e.from).push(e.to);
  // Tarjan.
  let index = 0;
  const idx = new Map();
  const low = new Map();
  const on = new Set();
  const stack = [];
  const out = [];
  const strong = (v) => {
    idx.set(v, index);
    low.set(v, index++);
    stack.push(v);
    on.add(v);
    for (const w of adj.get(v)) {
      if (!idx.has(w)) {
        strong(w);
        low.set(v, Math.min(low.get(v), low.get(w)));
      } else if (on.has(w)) low.set(v, Math.min(low.get(v), idx.get(w)));
    }
    if (low.get(v) === idx.get(v)) {
      const comp = [];
      let w;
      do {
        w = stack.pop();
        on.delete(w);
        comp.push(w);
      } while (w !== v);
      if (comp.length > 1 || adj.get(v).includes(v)) out.push(comp.sort());
    }
  };
  for (const m of mods) if (!idx.has(m)) strong(m);
  return out.sort((a, b) => a[0].localeCompare(b[0]));
}

/**
 * Orphans: code modules nothing imports (other than tests), excluding package
 * __init__ files, and directories that hold no module.
 */
export function orphans(graph) {
  const imported = new Set();
  for (const e of graph.edges) {
    if (e.type !== "import") continue;
    const from = graph.nodes.get(e.from);
    if (from && !from.test) imported.add(e.to);
  }
  const modules = codeModules(graph)
    .filter((n) => !n.package && !imported.has(n.id))
    .map((n) => n.id)
    .sort();
  const hasModule = new Set();
  for (const n of graph.nodes.values()) {
    if (n.kind !== "module") continue;
    let d = posix.dirname(n.file);
    while (d && d !== ".") {
      hasModule.add(`dir:${d}`);
      d = posix.dirname(d);
    }
  }
  const directories = [...graph.nodes.values()].filter((n) => n.kind === "directory" && !hasModule.has(n.id)).map((n) => n.id).sort();
  return { modules, directories };
}

/** Everything that depends on id, directly or not, with the shortest distance. */
export function blastRadius(graph, id) {
  const rev = new Map();
  for (const e of graph.edges) {
    if (!DEP_TYPES.has(e.type)) continue;
    if (!rev.has(e.to)) rev.set(e.to, new Set());
    rev.get(e.to).add(e.from);
  }
  // A module is reached through any of its symbols.
  const starts = [id, ...[...graph.nodes.values()].filter((n) => n.module === id).map((n) => n.id)];
  const dist = new Map();
  let frontier = starts;
  let d = 0;
  for (const s of starts) dist.set(s, 0);
  while (frontier.length) {
    d++;
    const next = [];
    for (const n of frontier) for (const m of rev.get(n) ?? []) if (!dist.has(m)) {
      dist.set(m, d);
      next.push(m);
    }
    frontier = next;
  }
  for (const s of starts) dist.delete(s);
  const affected = [...dist].map(([node, distance]) => ({ node, distance, test: !!graph.nodes.get(node)?.test })).sort((a, b) => a.distance - b.distance || a.node.localeCompare(b.node));
  return { node: id, affected, modules: [...new Set(affected.map((a) => moduleOf(graph, a.node)))].sort() };
}

/**
 * Co-change cohesion of a directory: over the commits in the graph's history,
 * the mean Jaccard similarity of the commit sets of each pair of its units
 * (direct modules and child directories). 1 means they always change
 * together; 0 that they never do. null without two units or without history.
 * Commits touching more than maxFiles files (an initial import, a bulk
 * reformat) say nothing about which files belong together and are skipped.
 */
export function cohesion(graph, dirPath, { maxFiles = 10 } = {}) {
  const dirId = dirPath.startsWith("dir:") ? dirPath : `dir:${dirPath}`;
  const units = graph.edges
    .filter((e) => e.type === "contains" && e.from === dirId)
    .map((e) => graph.nodes.get(e.to))
    .filter((n) => n.kind === "directory" || (n.kind === "module" && !n.package));
  if (units.length < 2 || !graph.changes.length) return { scope: dirPath, cohesion: null, units: units.map((u) => u.file), pairs: [] };
  const touched = (u) => {
    const set = new Set();
    graph.changes.forEach((c, i) => {
      if (c.files.length > maxFiles) return;
      if (c.files.some((f) => (u.kind === "directory" ? f.startsWith(`${u.file}/`) : f === u.file))) set.add(i);
    });
    return set;
  };
  const sets = units.map(touched);
  const pairs = [];
  for (let i = 0; i < units.length; i++) {
    for (let j = i + 1; j < units.length; j++) {
      const a = sets[i];
      const b = sets[j];
      const union = new Set([...a, ...b]).size;
      const inter = [...a].filter((x) => b.has(x)).length;
      pairs.push({ a: units[i].file, b: units[j].file, jaccard: union ? inter / union : 0 });
    }
  }
  const mean = pairs.reduce((s, p) => s + p.jaccard, 0) / pairs.length;
  return { scope: dirPath, cohesion: Math.round(mean * 1000) / 1000, units: units.map((u) => u.file), pairs };
}

/**
 * Hierarchy conformance: for each dependency between code modules, the tree
 * distance between their directories (steps up to the common ancestor plus
 * steps down), and whether it reaches a private symbol of another module
 * (a boundary leak).
 */
export function hierarchyConformance(graph) {
  const out = [];
  const seen = new Set();
  for (const e of graph.edges) {
    if (!DEP_TYPES.has(e.type)) continue;
    const fromMod = moduleOf(graph, e.from);
    const toMod = moduleOf(graph, e.to);
    if (!fromMod || !toMod || fromMod === toMod) continue;
    const a = graph.nodes.get(fromMod);
    const b = graph.nodes.get(toMod);
    if (a.test || b.test) continue;
    const target = graph.nodes.get(e.to);
    const leak = target.kind !== "module" && !target.public;
    const key = `${fromMod}>${toMod}>${leak ? e.to : ""}`;
    if (seen.has(key)) continue;
    seen.add(key);
    const da = posix.dirname(a.file).split("/");
    const db = posix.dirname(b.file).split("/");
    let k = 0;
    while (k < da.length && k < db.length && da[k] === db[k]) k++;
    out.push({ from: fromMod, to: toMod, distance: da.length - k + (db.length - k), up: da.length - k, down: db.length - k, leak, ...(leak ? { symbol: e.to } : {}) });
  }
  return out.sort((x, y) => `${x.from}${x.to}`.localeCompare(`${y.from}${y.to}`));
}

/** Dependency edges into and out of each node (by default, each code module). */
export function fanInOut(graph, { level = "module" } = {}) {
  const fin = new Map();
  const fout = new Map();
  const seen = new Set();
  for (const e of graph.edges) {
    if (!DEP_TYPES.has(e.type)) continue;
    let from = e.from;
    let to = e.to;
    if (level === "module") {
      from = moduleOf(graph, from);
      to = moduleOf(graph, to);
      if (!from || !to || from === to) continue;
    }
    if (graph.nodes.get(from)?.test) continue;
    const key = `${from}>${to}`;
    if (seen.has(key)) continue;
    seen.add(key);
    fout.set(from, (fout.get(from) ?? 0) + 1);
    fin.set(to, (fin.get(to) ?? 0) + 1);
  }
  const ids = level === "module" ? codeModules(graph).map((n) => n.id) : [...graph.nodes.keys()].filter((id) => !graph.nodes.get(id).test);
  return Object.fromEntries(ids.sort().map((id) => [id, { fan_in: fin.get(id) ?? 0, fan_out: fout.get(id) ?? 0 }]));
}

export const fanIn = (graph, opts) => Object.fromEntries(Object.entries(fanInOut(graph, opts)).map(([k, v]) => [k, v.fan_in]));
export const fanOut = (graph, opts) => Object.fromEntries(Object.entries(fanInOut(graph, opts)).map(([k, v]) => [k, v.fan_out]));

/** Public code symbols no doc file names. */
export function unmapped(graph) {
  const named = new Set(graph.docs.flatMap((d) => d.symbols));
  return [...graph.nodes.values()]
    .filter((n) => !n.test && n.public && ["module", "class", "function", "method"].includes(n.kind))
    .filter((n) => !(n.kind === "module" && n.package))
    .filter((n) => !(n.kind === "method" && n.name.startsWith("__")))
    .filter((n) => !named.has(n.id))
    .map((n) => n.id)
    .sort();
}

export const QUERIES = Object.freeze({
  cycles,
  orphans,
  blast_radius: blastRadius,
  cohesion,
  hierarchy_conformance: hierarchyConformance,
  fan_in: fanIn,
  fan_out: fanOut,
  unmapped,
});
