// Build the code graph of a Python source tree.
//
// Four extractors, joined into one graph:
//   symbols      modules, classes, functions, methods; stable ids
//                (<dotted module>.<qualname>); public or private; signatures
//   dependencies typed edges: import (module -> module), call and reference
//                (symbol -> symbol), resolved through each module's imports
//   directories  first-class nodes, with contains edges parent -> child
//   changes      git log joined onto files
// Docs (Markdown) are indexed too: which symbols each doc file names.

import { execFileSync } from "node:child_process";
import { readFileSync, readdirSync, statSync, existsSync } from "node:fs";
import { join, dirname, relative, sep, posix } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
export const EXTRACTOR_VERSION = "0.1.0";
export const EXTRACTORS = Object.freeze({
  symbols: `python-symbols@${EXTRACTOR_VERSION}`,
  dependencies: `python-deps@${EXTRACTOR_VERSION}`,
  directories: `directories@${EXTRACTOR_VERSION}`,
  changes: `git-cochange@${EXTRACTOR_VERSION}`,
});

function runPython(root, dirs) {
  const out = execFileSync("python3", ["-I", join(HERE, "python_ast.py"), root, ...dirs], {
    encoding: "utf8",
    maxBuffer: 64 * 1024 * 1024,
  });
  return JSON.parse(out).modules;
}

function walk(root, dir, pred) {
  const abs = join(root, dir);
  if (!existsSync(abs)) return [];
  const out = [];
  const visit = (p) => {
    for (const n of readdirSync(p).sort()) {
      if (n.startsWith(".") || n === "node_modules" || n === "__pycache__") continue;
      const q = join(p, n);
      if (statSync(q).isDirectory()) visit(q);
      else if (pred(n)) out.push(relative(root, q).split(sep).join("/"));
    }
  };
  visit(abs);
  return out;
}

/** Recent changes: commits that touched files under root, newest first. */
export function extractChanges(root, { limit = 200 } = {}) {
  let top;
  try {
    top = execFileSync("git", ["rev-parse", "--show-toplevel"], { cwd: root, encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] }).trim();
  } catch {
    return [];
  }
  const prefix = relative(top, root).split(sep).join("/");
  const raw = execFileSync("git", ["log", `-n${limit}`, "--no-renames", "--format=%x1e%H%x1f%cI%x1f%s", "--name-only", "--", "."], {
    cwd: root,
    encoding: "utf8",
    maxBuffer: 64 * 1024 * 1024,
  });
  const changes = [];
  for (const block of raw.split("\x1e").slice(1)) {
    const [head, ...rest] = block.split("\n");
    const [sha, date, subject] = head.split("\x1f");
    const files = rest
      .map((f) => f.trim())
      .filter(Boolean)
      .map((f) => (prefix ? posix.relative(prefix, f) : f))
      .filter((f) => !f.startsWith(".."));
    changes.push({ sha, date, subject, files });
  }
  return changes;
}

/**
 * @param {string} root  the tree to read
 * @param {object} opts
 * @param {string[]} [opts.sources]  package roots, relative to root
 * @param {string[]} [opts.tests]    test roots
 * @param {string[]} [opts.docs]     documentation roots
 * @param {boolean}  [opts.history]  join git history (default true)
 */
export function extractGraph(root, { sources = ["src"], tests = ["tests"], docs = ["docs"], history = true } = {}) {
  const nodes = new Map();
  const edges = [];
  const addEdge = (from, to, type, extra = {}) => edges.push({ from, to, type, ...extra });

  const modules = runPython(root, [...sources, ...tests].filter((d) => existsSync(join(root, d))));
  const isTest = (file) => tests.some((t) => file === t || file.startsWith(`${t}/`));

  // Directories (first-class) and their parent -> child edges.
  const dirOf = (file) => posix.dirname(file);
  const ensureDir = (path) => {
    const id = `dir:${path}`;
    if (nodes.has(id)) return id;
    const parent = posix.dirname(path);
    nodes.set(id, { id, kind: "directory", name: posix.basename(path), file: path, public: !posix.basename(path).startsWith("_"), test: isTest(path) });
    if (parent !== "." && parent !== path) addEdge(ensureDir(parent), id, "contains");
    return id;
  };

  // Symbols.
  const byModule = new Map();
  for (const m of modules) {
    byModule.set(m.id, m);
    const dirId = ensureDir(dirOf(m.file));
    const name = m.package ? m.id.split(".").pop() : posix.basename(m.file, ".py");
    nodes.set(m.id, {
      id: m.id,
      kind: "module",
      name,
      file: m.file,
      public: !name.startsWith("_"),
      package: m.package,
      docstring: m.docstring,
      lines: m.lines,
      exports: m.all,
      test: isTest(m.file),
    });
    addEdge(dirId, m.id, "contains");
    for (const s of m.symbols) {
      const id = `${m.id}.${s.qualname}`;
      const parentId = s.kind === "method" ? `${m.id}.${s.qualname.split(".")[0]}` : m.id;
      nodes.set(id, {
        id,
        kind: s.kind,
        name: s.name,
        file: m.file,
        module: m.id,
        public: s.public && (s.kind !== "method" || nodes.get(parentId)?.public !== false),
        signature: s.signature,
        annotated: s.annotated,
        docstring: s.docstring,
        line: s.line,
        end_line: s.end_line,
        test: isTest(m.file),
      });
      addEdge(parentId, id, "contains");
    }
  }

  // Dependencies: imports, then calls and references resolved through them.
  const internal = (id) => nodes.has(id);
  for (const m of modules) {
    const aliases = new Map(); // local name -> node id
    for (const s of m.symbols) if (s.kind !== "method") aliases.set(s.name, `${m.id}.${s.name}`);
    const imported = new Set();
    for (const imp of m.imports) {
      if (!imp.module) continue;
      let target = null;
      if (imp.name && internal(`${imp.module}.${imp.name}`)) target = `${imp.module}.${imp.name}`;
      else if (imp.name && byModule.has(`${imp.module}.${imp.name}`)) target = `${imp.module}.${imp.name}`;
      else if (internal(imp.module)) target = imp.module;
      if (!target) continue;
      aliases.set(imp.alias, target);
      const targetModule = byModule.has(target) ? target : nodes.get(target).module;
      if (targetModule !== m.id && !imported.has(targetModule)) {
        imported.add(targetModule);
        addEdge(m.id, targetModule, "import", { line: imp.line, name: imp.name });
      }
      if (target !== targetModule) addEdge(m.id, target, "reference", { line: imp.line, via: "import" });
    }
    const resolve = (name, owner) => {
      const parts = name.split(".");
      if (parts[0] === "self" && owner) {
        const cand = `${owner}.${parts[1]}`;
        return internal(cand) ? cand : null;
      }
      let base = aliases.get(parts[0]);
      if (!base) return null;
      for (const p of parts.slice(1)) {
        if (internal(`${base}.${p}`)) base = `${base}.${p}`;
        else break;
      }
      return base;
    };
    for (const s of m.symbols) {
      const from = `${m.id}.${s.qualname}`;
      const owner = s.kind === "method" ? `${m.id}.${s.qualname.split(".")[0]}` : null;
      const seen = new Set();
      for (const c of s.calls) {
        const to = resolve(c, owner);
        if (to && to !== from && !seen.has(`call:${to}`)) {
          seen.add(`call:${to}`);
          addEdge(from, to, "call");
        }
      }
      for (const r of s.refs) {
        const to = resolve(r, owner);
        if (to && to !== from && !seen.has(`call:${to}`) && !seen.has(`ref:${to}`) && !(owner && to === owner)) {
          seen.add(`ref:${to}`);
          addEdge(from, to, "reference");
        }
      }
    }
  }

  // Docs: which symbols each Markdown file names in backticks.
  const docIndex = [];
  const byName = new Map();
  for (const n of nodes.values()) {
    if (n.kind === "directory" || n.test) continue;
    const short = n.kind === "method" ? n.id.slice(n.module.length + 1) : n.name;
    for (const key of new Set([short, n.id])) {
      if (!byName.has(key)) byName.set(key, []);
      byName.get(key).push(n.id);
    }
  }
  for (const f of docs.flatMap((d) => walk(root, d, (n) => n.endsWith(".md")))) {
    const text = readFileSync(join(root, f), "utf8");
    const symbols = new Set();
    for (const m of text.matchAll(/`([A-Za-z_][\w.]*)(?:\(\))?`/g)) for (const id of byName.get(m[1]) ?? []) symbols.add(id);
    docIndex.push({ file: f, symbols: [...symbols].sort() });
  }

  const changes = history ? extractChanges(root) : [];
  return { root, nodes, edges, docs: docIndex, changes, extractors: EXTRACTORS };
}

/** A plain-object view, for snapshots and tests. */
export function graphToJSON(graph) {
  return {
    nodes: [...graph.nodes.values()].sort((a, b) => a.id.localeCompare(b.id)),
    edges: [...graph.edges].sort((a, b) => `${a.type}${a.from}${a.to}`.localeCompare(`${b.type}${b.from}${b.to}`)),
    docs: graph.docs,
    changes: graph.changes,
  };
}
