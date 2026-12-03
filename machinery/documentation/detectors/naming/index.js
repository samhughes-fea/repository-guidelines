// Naming (naming.md): path lint and the name_only contract. All deterministic.
//
//   generic_bucket         a module or directory named only with banned or vague
//                          words; or a file holding many unrelated public symbols
//   opaque_name            a name that fails the rules and is not name_only; or a
//                          module path with too few segments
//   summary_unavailable    nodes weaker than the policy's summary_source minimum
//   name_content_mismatch  a module in a descriptively named directory that
//                          shares no dependency with its siblings and all of its
//                          dependencies with one other directory (import-vs-path)
//   test_mirror_missing    a module with public code and no tests/<path>/test_<name>.py
//
// signals() adds the growth signal: how often each module changed in history.

import { existsSync } from "node:fs";
import { join, posix } from "node:path";
import { classify, isBucket, isDescriptive, tokens } from "@devloop/graph";

const ORDER = ["name_only", "docstring", "derived", "inferred"];
import { graphEvidence } from "../../findings.js";
import { structureOf, componentsOf } from "../structure.js";

export const NAME = "naming";

export function detect(graph, policy, factory, s = structureOf(graph)) {
  const buckets = policy.naming.forbid;
  const opts = { buckets };
  const cls = classify(graph, opts);
  const bucketName = (name) => (policy.naming.allow_qualified ? isBucket(name, opts) : tokens(name).some((w) => buckets.includes(w)));
  const out = [];
  const make = (subclass, module, query, result) => out.push(factory.make({ subclass, detector: NAME, module, evidence: graphEvidence(query, result, "python-symbols@0.1.0") }));

  // Buckets: directories (not source roots) and modules (not package inits).
  const bucketed = new Set();
  for (const d of s.dirs) {
    if (s.roots.has(d.id) || !bucketName(d.name)) continue;
    bucketed.add(d.id);
    make("generic_bucket", d.file, "path_lint(banned names)", { name: d.name, banned: tokens(d.name), summary_source: cls.get(d.id).source });
  }
  for (const m of s.modules) {
    if (m.package || !bucketName(m.name)) continue;
    bucketed.add(m.id);
    make("generic_bucket", m.file, "path_lint(banned names)", { name: m.name, banned: tokens(m.name), summary_source: cls.get(m.id).source });
  }
  // A file of many unrelated public symbols is a bucket whatever its name.
  for (const m of s.modules) {
    if (bucketed.has(m.id)) continue;
    const top = (s.children.get(m.id) ?? []).map((c) => s.nodes.get(c)).filter((n) => n.public && (n.kind === "function" || n.kind === "class"));
    if (top.length <= policy.fixed.bucket_symbols) continue;
    const ids = top.map((n) => n.id);
    const calls = new Map(ids.map((id) => [id, new Set()]));
    for (const e of graph.edges) if (e.type === "call" && calls.has(e.from) && calls.has(e.to)) {
      calls.get(e.from).add(e.to);
      calls.get(e.to).add(e.from);
    }
    const comps = componentsOf(ids, (id) => calls.get(id));
    if (comps.length >= 3) make("generic_bucket", m.file, "symbol_count(public top-level symbols, call components)", { symbols: top.length, limit: policy.fixed.bucket_symbols, components: comps.length });
  }

  // The name_only contract, per module: inferred nodes, then opaque names.
  const minimum = ORDER.indexOf(policy.graph.summary_source.minimum);
  const perModule = new Map();
  const note = (mod, key, id) => {
    if (!perModule.has(mod)) perModule.set(mod, { unavailable: [], opaque: [] });
    perModule.get(mod)[key].push(id);
  };
  for (const n of s.nodes.values()) {
    if (n.test || !n.public || n.kind === "directory" || bucketed.has(n.id) || (n.kind === "module" && n.package)) continue;
    if (n.kind === "method" && n.name.startsWith("__")) continue;
    const source = cls.get(n.id).source;
    const mod = n.kind === "module" ? n.id : n.module;
    if (ORDER.indexOf(source) > minimum) note(mod, "unavailable", n.id);
    else if (source !== "name_only" && !isDescriptive(n.name, opts)) note(mod, "opaque", n.id);
  }
  for (const d of s.dirs) {
    if (s.roots.has(d.id) || bucketed.has(d.id)) continue;
    if (cls.get(d.id).source !== "name_only" && !isDescriptive(d.name, opts)) make("opaque_name", d.file, "summary_source(directory)", { name: d.name, summary_source: cls.get(d.id).source });
  }
  for (const [mod, { unavailable, opaque }] of [...perModule].sort(([a], [b]) => a.localeCompare(b))) {
    const file = s.nodes.get(mod).file;
    if (unavailable.length) make("summary_unavailable", file, "summary_source(nodes)", { nodes: unavailable.sort(), summary_source: "inferred", minimum: policy.graph.summary_source.minimum });
    if (opaque.length) make("opaque_name", file, "summary_source(nodes)", { nodes: opaque.sort().map((id) => ({ id, summary_source: cls.get(id).source })) });
  }

  // Path segments: a module path shorter than the policy's minimum.
  for (const m of s.modules) {
    if (m.package) continue;
    const segments = m.file.replace(/\.py$/, "").split("/");
    if (segments.length < policy.naming.path_segments) make("opaque_name", m.file, "path_lint(segment count)", { segments, minimum: policy.naming.path_segments });
  }

  // Import-vs-path: a module whose dependencies all point at one other directory.
  for (const d of s.dirs) {
    if (s.roots.has(d.id) || bucketed.has(d.id) || !isDescriptive(d.name, opts)) continue;
    const mods = s.units(d.id).filter((u) => u.kind === "module").map((u) => u.id);
    if (mods.length < 2) continue;
    for (const m of mods) {
      const nb = [...s.neighbours(m)];
      if (!nb.length || nb.some((x) => s.dirOfModule(x) === d.id)) continue;
      const elsewhere = [...new Set(nb.map((x) => s.dirOfModule(x)))];
      if (elsewhere.length !== 1) continue;
      make("name_content_mismatch", s.nodes.get(m).file, "import_vs_path(module)", {
        directory: d.file,
        siblings_shared: 0,
        depends_with: elsewhere[0].slice(4),
        modules: nb.sort(),
      });
    }
  }

  // Test mirror.
  if (policy.naming.test_mirror && policy.layout.mirror_required !== false && graph.root) {
    const testRoot = [...s.nodes.values()].find((n) => n.test)?.file.split("/")[0] ?? "tests";
    for (const m of s.modules) {
      if (m.package) continue;
      const hasCode = (s.children.get(m.id) ?? []).some((c) => s.nodes.get(c).public);
      if (!hasCode) continue;
      const root = s.rootOf(m.file);
      if (!root) continue;
      const rel = posix.relative(root, m.file);
      const expected = posix.join(testRoot, posix.dirname(rel), `test_${posix.basename(rel)}`);
      if (!existsSync(join(graph.root, expected))) make("test_mirror_missing", m.file, "test_mirror(module)", { expected });
    }
  }
  return out;
}

/** Growth signal: commits touching each module, most first. Not a finding. */
export function signals(graph) {
  const count = new Map();
  for (const c of graph.changes ?? []) for (const f of c.files) count.set(f, (count.get(f) ?? 0) + 1);
  const modules = [...graph.nodes.values()].filter((n) => n.kind === "module" && !n.test);
  return modules
    .map((m) => ({ module: m.file, commits: count.get(m.file) ?? 0 }))
    .filter((x) => x.commits)
    .sort((a, b) => b.commits - a.commits || a.module.localeCompare(b.module));
}
