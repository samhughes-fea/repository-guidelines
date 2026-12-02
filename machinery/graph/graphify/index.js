// graphify(scope, depth = 1, max_tokens, include) -> context bundle
//
// The retrieval API. Given a graph and a scope (a directory, a module file or
// id, a symbol id, or a list of changed files), it returns a bundle valid
// against context-bundle/v1.json: the scope's symbols, the edges crossing its
// boundary, the tests and docs that touch it, recent changes, and its layout.
//
// Child directories are never expanded into symbols. They appear in
// layout.children; at depth >= 2 each carries an aggregated subtree summary and
// its co-change cohesion, and depth >= 3 adds the next level down. That is what
// keeps a bundle small as a tree grows.
//
// With max_tokens, graphify returns summaries: a name_only node is given by its
// name and signature alone, other nodes carry a one-line summary, inferred
// nodes are flagged and carry none. If the bundle is still over budget it sheds
// detail in a fixed order; if even the smallest bundle is over, it returns that
// with budget_used > budget_max, which callers report as context_bloat.
// Raw mode (raw: true) returns every summary and edge, unbudgeted.

import { posix } from "node:path";
import { classify } from "./summary.js";
import { cohesion as cohesionQuery } from "../queries/index.js";

export const SCHEMA_VERSION = "1.0.0";
const ALL = ["symbols", "deps", "dirs", "changes"];

/** Token estimate: about four characters of JSON per token. */
export function estimateTokens(value) {
  return Math.ceil(JSON.stringify(value).length / 4);
}

function resolveScope(graph, scope) {
  if (Array.isArray(scope)) return { kind: "change_set", files: scope, label: scope.join(",") };
  const s = scope.replace(/\/+$/, "");
  if (graph.nodes.has(`dir:${s}`)) return { kind: "directory", dir: s, label: s };
  const byFile = [...graph.nodes.values()].find((n) => n.kind === "module" && n.file === s);
  if (byFile) return { kind: "module", id: byFile.id, label: s };
  const n = graph.nodes.get(s);
  if (n?.kind === "module") return { kind: "module", id: s, label: s };
  if (n && n.kind !== "directory") return { kind: "symbol", id: s, label: s };
  throw new Error(`graphify: unknown scope ${scope}`);
}

function indexGraph(graph) {
  const children = new Map();
  const out = new Map();
  const inn = new Map();
  const push = (m, k, v) => (m.has(k) ? m.get(k).push(v) : m.set(k, [v]));
  for (const e of graph.edges) {
    if (e.type === "contains") push(children, e.from, e.to);
    else {
      push(out, e.from, e);
      push(inn, e.to, e);
    }
  }
  return { children, out, inn };
}

function descendants(idx, id) {
  const out = [];
  const stack = [...(idx.children.get(id) ?? [])];
  while (stack.length) {
    const n = stack.pop();
    out.push(n);
    stack.push(...(idx.children.get(n) ?? []));
  }
  return out;
}

/**
 * @param {object} graph   from extractGraph
 * @param {string|string[]} scope
 * @param {object} [opts]
 * @param {number} [opts.depth=1]
 * @param {number} [opts.max_tokens]
 * @param {string[]} [opts.include]  subset of symbols, deps, dirs, changes
 * @param {boolean} [opts.raw=false]
 */
export function graphify(graph, scope, { depth = 1, max_tokens: maxTokens, include = ALL, raw = false, classes } = {}) {
  if (!Number.isInteger(depth) || depth < 1) throw new Error("graphify: depth must be a positive integer");
  const inc = new Set(include);
  const cls = classes ?? classify(graph);
  const idx = indexGraph(graph);
  const sc = resolveScope(graph, scope);
  const node = (id) => graph.nodes.get(id);

  // Members (listed as symbols) and the subtree (inside the boundary).
  let members = [];
  let subtree = new Set();
  let dirPath;
  if (sc.kind === "directory") {
    dirPath = sc.dir;
    const direct = (idx.children.get(`dir:${sc.dir}`) ?? []).filter((c) => node(c).kind === "module");
    members = direct.flatMap((m) => [m, ...descendants(idx, m)]);
    subtree = new Set(descendants(idx, `dir:${sc.dir}`).filter((id) => node(id).kind !== "directory"));
  } else if (sc.kind === "module") {
    dirPath = posix.dirname(node(sc.id).file);
    members = [sc.id, ...descendants(idx, sc.id)];
    subtree = new Set(members);
  } else if (sc.kind === "symbol") {
    dirPath = posix.dirname(node(sc.id).file);
    members = [sc.id, ...descendants(idx, sc.id)];
    subtree = new Set(members);
  } else {
    const files = new Set(sc.files);
    members = [...graph.nodes.values()].filter((n) => n.kind !== "directory" && files.has(n.file)).map((n) => n.id);
    subtree = new Set(members);
    dirPath = null;
  }
  members = members.filter((id) => !node(id).test);

  const render = (id, { withSummary }) => {
    const n = node(id);
    const c = cls.get(id);
    const out = { id, name: n.name, kind: n.kind, file: n.file };
    if (!n.public) out.public = false;
    if (n.signature) out.signature = n.signature;
    const summary = withSummary ? c.summary ?? n.docstring : c.summary;
    if (summary) out.summary = summary;
    out.summary_source = c.source;
    if (c.source === "inferred") out.authoritative = false;
    return out;
  };

  const crossing = (dir) => {
    const list = [];
    const seen = new Set();
    for (const id of subtree) {
      for (const e of (dir === "out" ? idx.out : idx.inn).get(id) ?? []) {
        const other = dir === "out" ? e.to : e.from;
        if (subtree.has(other) || node(other).test) continue;
        const key = `${e.from}>${e.to}>${e.type}`;
        if (seen.has(key)) continue;
        seen.add(key);
        list.push({ from: e.from, to: e.to, type: e.type, file: node(other).file });
      }
    }
    return list.sort((a, b) => `${a.type}${a.from}${a.to}`.localeCompare(`${b.type}${b.from}${b.to}`));
  };

  const tests = () => {
    const by = new Map();
    for (const id of subtree) {
      for (const e of idx.inn.get(id) ?? []) {
        const from = node(e.from);
        if (!from.test) continue;
        if (!by.has(from.file)) by.set(from.file, new Set());
        if (node(id).kind !== "module") by.get(from.file).add(id);
      }
    }
    return [...by].map(([file, covers]) => ({ file, covers: [...covers].sort() })).sort((a, b) => a.file.localeCompare(b.file));
  };

  const docs = () =>
    graph.docs
      .map((d) => ({ file: d.file, symbols: d.symbols.filter((s) => subtree.has(s)) }))
      .filter((d) => d.symbols.length)
      .sort((a, b) => a.file.localeCompare(b.file));

  const files = new Set([...subtree].map((id) => node(id).file));
  const recent = (limit) =>
    graph.changes
      .filter((c) => c.files.some((f) => files.has(f)))
      .slice(0, limit)
      .map((c) => ({ sha: c.sha, date: c.date, subject: c.subject, files: c.files.filter((f) => files.has(f)) }));

  const hotPath = () => {
    const count = new Map();
    for (const id of members) for (const e of idx.inn.get(id) ?? []) if (e.type === "call" && !node(e.from).test) count.set(id, (count.get(id) ?? 0) + 1);
    return [...count].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, 3).map(([id]) => id);
  };

  const layout = () => {
    if (dirPath === null) return undefined;
    const base = sc.kind === "directory" ? `dir:${sc.dir}` : `dir:${dirPath}`;
    const children = [];
    const add = (dirId, level) => {
      for (const c of idx.children.get(dirId) ?? []) {
        const n = node(c);
        if (n.kind !== "directory" || n.test) continue;
        const k = cls.get(c);
        const entry = { path: n.file, summary_source: k.source };
        if (depth >= 2) {
          const mods = descendants(idx, c).filter((d) => node(d).kind === "module" && !(node(d).package && !(idx.children.get(d) ?? []).length));
          entry.files = mods.length;
          if (k.source === "docstring" || k.source === "derived") entry.summary = k.summary;
          entry.cohesion = cohesionQuery(graph, n.file).cohesion;
        }
        children.push(entry);
        if (level < depth - 1) add(c, level + 1);
      }
    };
    if (sc.kind === "directory") add(base, 1);
    const fanIn = new Set(crossing("in").map((e) => node(e.from).module ?? e.from));
    const fanOut = new Set(crossing("out").map((e) => node(e.to).module ?? e.to));
    return {
      depth: dirPath.split("/").length,
      children,
      cohesion: sc.kind === "directory" ? cohesionQuery(graph, dirPath).cohesion : null,
      external_fan_in: fanIn.size,
      external_fan_out: fanOut.size,
    };
  };

  // Assemble at a given level of detail; higher levels shed more.
  const build = (level) => {
    const withSummary = raw;
    let ids = members;
    if (level >= 2) ids = ids.filter((id) => node(id).public);
    if (level >= 5) ids = ids.filter((id) => node(id).kind !== "method");
    if (level >= 6) ids = ids.filter((id) => node(id).kind === "module");
    const dropEdge = (e) => (level >= 3 && e.type === "reference") || (level >= 4 && e.type === "call");
    const bundle = {
      schema_version: SCHEMA_VERSION,
      scope: sc.label,
      kind: sc.kind,
      depth,
      symbols: inc.has("symbols") ? ids.map((id) => render(id, { withSummary })) : [],
      inbound: inc.has("deps") ? crossing("in").filter((e) => !dropEdge(e)) : [],
      outbound: inc.has("deps") ? crossing("out").filter((e) => !dropEdge(e)) : [],
      tests: tests(),
      docs: docs(),
      recent: inc.has("changes") ? recent(raw ? 20 : level >= 1 ? 3 : 5) : [],
      hot_path: hotPath(),
    };
    if (inc.has("dirs")) {
      const l = layout();
      if (l) bundle.layout = l;
    }
    if (level >= 7) {
      bundle.recent = [];
      bundle.tests = bundle.tests.map((t) => ({ file: t.file }));
    }
    bundle.budget_used = 0;
    bundle.budget_max = raw || maxTokens === undefined ? null : maxTokens;
    if (raw) bundle.raw = true;
    bundle.budget_used = estimateTokens(bundle);
    bundle.budget_used = estimateTokens(bundle);
    return bundle;
  };

  if (raw || maxTokens === undefined) return build(0);
  let bundle;
  for (let level = 0; level <= 7; level++) {
    bundle = build(level);
    if (bundle.budget_used <= maxTokens) return bundle;
  }
  return bundle; // over budget even at its smallest: the caller files context_bloat
}
