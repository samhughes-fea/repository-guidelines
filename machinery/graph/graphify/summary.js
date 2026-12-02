// summary_source classification: how much of a node's meaning its name and
// signature carry. Strongest first:
//
//   name_only  the name (and, for functions, a fully annotated signature) says
//              what it is; nothing else is needed in the bundle
//   docstring  the name does not, but a docstring does
//   derived    neither does, but the node's neighbourhood does: a module's
//              members, a function's callees, a directory's connected children
//   inferred   nothing deterministic explains it; only a guess could. Marked
//              authoritative: false, and never given a summary by graphify
//
// Every rule here is deterministic: the same tree gives the same classes.

export const BANNED_BUCKETS = Object.freeze(["utils", "helpers", "common", "misc", "core", "base", "shared", "lib", "types"]);

// Words that name an activity or a container without saying which.
export const VAGUE = Object.freeze(
  new Set([
    "do", "run", "proc", "process", "handle", "handler", "data", "info", "item", "items", "obj", "object",
    "thing", "things", "stuff", "tmp", "temp", "val", "value", "manager", "util", "helper", "func", "fn",
    "main", "impl", "src", "x", "y", "f", "g", "foo", "bar", "new", "old", "my", "get", "set",
  ]),
);

export const ORDER = ["name_only", "docstring", "derived", "inferred"];

export function tokens(name) {
  return name
    .replace(/^_+|_+$/g, "")
    .replace(/([a-z0-9])([A-Z])/g, "$1_$2")
    .toLowerCase()
    .split(/[_\-.\s]+/)
    .filter(Boolean);
}

/** True when the name alone says what the thing is. */
export function isDescriptive(name, { buckets = BANNED_BUCKETS } = {}) {
  const t = tokens(name);
  if (!t.length) return false;
  const meaningful = t.filter((w) => !VAGUE.has(w) && !buckets.includes(w));
  if (!meaningful.length) return false;
  // A single word must be long enough to be a word, not an abbreviation.
  if (t.length === 1) return t[0].length >= 4;
  return meaningful.some((w) => w.length >= 3);
}

export function isBucket(name, { buckets = BANNED_BUCKETS } = {}) {
  const t = tokens(name);
  return t.length > 0 && t.every((w) => buckets.includes(w) || VAGUE.has(w));
}

/** Connected components of a set of ids under the given undirected adjacency. */
function components(ids, adjacent) {
  const left = new Set(ids);
  let count = 0;
  while (left.size) {
    count++;
    const stack = [left.values().next().value];
    left.delete(stack[0]);
    while (stack.length) {
      const n = stack.pop();
      for (const m of adjacent(n)) if (left.has(m)) {
        left.delete(m);
        stack.push(m);
      }
    }
  }
  return count;
}

/**
 * Classify every node of a graph. Returns Map id -> { source, summary }.
 * summary is set for docstring and derived only.
 */
export function classify(graph, opts = {}) {
  const { nodes, edges } = graph;
  const out = new Map();
  const children = new Map();
  const deps = new Map(); // undirected dependency adjacency between nodes
  const calls = new Map();
  const callers = new Map();
  const push = (m, k, v) => (m.has(k) ? m.get(k).push(v) : m.set(k, [v]));
  for (const e of edges) {
    if (e.type === "contains") push(children, e.from, e.to);
    else {
      push(deps, e.from, e.to);
      push(deps, e.to, e.from);
      if (e.type === "call") {
        push(calls, e.from, e.to);
        push(callers, e.to, e.from);
      }
    }
  }
  const moduleOf = (id) => (nodes.get(id)?.kind === "module" ? id : nodes.get(id)?.module);

  const fn = (n) => {
    if (isDescriptive(n.name, opts) && n.annotated) return { source: "name_only" };
    if (n.docstring) return { source: "docstring", summary: n.docstring };
    const near = [...(calls.get(n.id) ?? []), ...(callers.get(n.id) ?? [])].map((id) => nodes.get(id)).filter((m) => m && isDescriptive(m.name, opts));
    if (near.length) {
      const c = (calls.get(n.id) ?? []).map((id) => nodes.get(id)?.name).filter(Boolean);
      const by = (callers.get(n.id) ?? []).map((id) => nodes.get(id)?.name).filter(Boolean);
      const parts = [];
      if (c.length) parts.push(`calls ${[...new Set(c)].join(", ")}`);
      if (by.length) parts.push(`called by ${[...new Set(by)].join(", ")}`);
      return { source: "derived", summary: parts.join("; ") };
    }
    return { source: "inferred" };
  };

  const cls = (n) => {
    if (isDescriptive(n.name, opts)) return { source: "name_only" };
    if (n.docstring) return { source: "docstring", summary: n.docstring };
    const members = (children.get(n.id) ?? []).map((id) => nodes.get(id).name);
    if (members.length) return { source: "derived", summary: `methods ${members.join(", ")}` };
    return { source: "inferred" };
  };

  const mod = (n) => {
    if (isDescriptive(n.name, opts) && !isBucket(n.name, opts)) return { source: "name_only" };
    if (n.docstring) return { source: "docstring", summary: n.docstring };
    const members = (children.get(n.id) ?? []).map((id) => nodes.get(id)).filter((m) => m.public);
    if (members.length && members.every((m) => isDescriptive(m.name, opts))) {
      return { source: "derived", summary: `members ${members.map((m) => m.name).join(", ")}` };
    }
    return { source: "inferred" };
  };

  // Directories: a descriptive name is trusted only when the directory's
  // modules hang together (one connected component of dependencies), so a
  // tidy-looking tree over unrelated files is not taken at its word.
  const subtreeModules = (dirId) => {
    const out = [];
    const visit = (id) => {
      for (const c of children.get(id) ?? []) {
        const k = nodes.get(c).kind;
        if (k === "module") out.push(c);
        else if (k === "directory") visit(c);
      }
    };
    visit(dirId);
    return out;
  };
  const dir = (n) => {
    const units = (children.get(n.id) ?? []).filter((c) => {
      const m = nodes.get(c);
      return m.kind === "directory" || (m.kind === "module" && !(m.package && !(children.get(c) ?? []).length));
    });
    const unitOf = new Map();
    for (const u of units) {
      if (nodes.get(u).kind === "module") unitOf.set(u, u);
      else for (const m of subtreeModules(u)) unitOf.set(m, u);
    }
    const adjacentUnits = (u) => {
      const mods = nodes.get(u).kind === "module" ? [u] : subtreeModules(u);
      const out = new Set();
      for (const m of mods) {
        for (const id of [m, ...(children.get(m) ?? []), ...(children.get(m) ?? []).flatMap((c) => children.get(c) ?? [])]) {
          for (const other of deps.get(id) ?? []) {
            const um = unitOf.get(moduleOf(other));
            if (um && um !== u) out.add(um);
          }
        }
      }
      return out;
    };
    const connected = units.length <= 1 || components(units, adjacentUnits) === 1;
    const init = nodes.get([...(children.get(n.id) ?? [])].find((c) => nodes.get(c).package) ?? "");
    const names = units.map((u) => nodes.get(u).name);
    if (isDescriptive(n.name, opts) && !isBucket(n.name, opts) && connected) return { source: "name_only" };
    if (init?.docstring) return { source: "docstring", summary: init.docstring };
    // A descriptive name over unrelated children, or a bucket over related
    // ones: the contents explain it, the name alone does not.
    const descriptive = isDescriptive(n.name, opts) && !isBucket(n.name, opts);
    if ((connected || descriptive) && names.length) return { source: "derived", summary: `contains ${names.join(", ")}` };
    return { source: "inferred" };
  };

  for (const n of nodes.values()) {
    let r;
    if (n.kind === "function" || n.kind === "method") r = fn(n);
    else if (n.kind === "class") r = cls(n);
    else if (n.kind === "module") r = mod(n);
    else r = dir(n);
    out.set(n.id, r);
  }
  return out;
}
