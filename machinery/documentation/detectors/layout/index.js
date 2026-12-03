// Layout (layout.md): the tree is a claim, checked with graph queries only.
//
//   boundary_leak          hierarchy_conformance() edges with leak: true
//   circular_dependency    cycles(), with a proposed edge to cut
//   flat_namespace         a directory of 3+ units that share no dependency
//   decorative_hierarchy   a descriptively named directory whose units fall into
//                          more than one dependency component
//   orphan_directory       orphans().directories, or a directory of modules nothing imports
//   directory_cohesion     co-change cohesion below the threshold
//   imbalanced_fanout      a directory with too few or too many children
//   over_partitioning      a directory holding a single module
//   deep_nesting           a module deeper than layout.depth_max
//   context_bloat          a scope over budget even at its smallest bundle
//   context_fragmentation  a module whose bundle spans more files than the limit
//
// The test mirror is checked once, by the naming detector.

import { posix } from "node:path";
import { cycles, cohesion, fanInOut, hierarchyConformance, isBucket, isDescriptive, orphans } from "@devloop/graph";
import { graphEvidence } from "../../findings.js";
import { structureOf, componentsOf } from "../structure.js";

export const NAME = "layout";

export function detect(graph, policy, factory, s = structureOf(graph)) {
  const opts = { buckets: policy.naming.forbid };
  const out = [];
  const make = (subclass, module, query, result, extra, more = {}) => out.push(factory.make({ subclass, detector: NAME, module, evidence: { ...graphEvidence(query, result), ...more }, extra }));
  const tokens = (value) => ({ measurement: { metric: "budget_used", value, unit: "tokens", threshold: policy.budget } });
  const fan = fanInOut(graph);

  // Boundary leaks, one finding per leaking module.
  const leaks = new Map();
  for (const e of hierarchyConformance(graph)) if (e.leak) {
    if (!leaks.has(e.from)) leaks.set(e.from, []);
    leaks.get(e.from).push(e);
  }
  for (const [from, list] of [...leaks].sort(([a], [b]) => a.localeCompare(b))) make("boundary_leak", s.nodes.get(from).file, "hierarchy_conformance() where leak", list);

  // Cycles: cut the edge into the cycle member the rest of the cycle depends on least.
  for (const comp of cycles(graph)) {
    const inCycle = new Set(comp);
    const edges = [];
    for (const a of comp) for (const b of s.out.get(a) ?? []) if (inCycle.has(b)) edges.push([a, b]);
    const fanInWithin = (m) => [...(s.inn.get(m) ?? [])].filter((x) => inCycle.has(x)).length;
    edges.sort(([a1, b1], [a2, b2]) => fanInWithin(b1) - fanInWithin(b2) || `${a1}>${b1}`.localeCompare(`${a2}>${b2}`));
    const [from, to] = edges[0];
    make("circular_dependency", s.nodes.get(comp[0]).file, "cycles()", { cycle: comp }, {
      proposed_break_point: { from, to, reason: `${to} has the fewest dependants inside the cycle` },
    });
  }

  const flagged = new Set();
  const orphanMods = new Set(orphans(graph).modules);
  for (const d of s.dirs) {
    if (s.roots.has(d.id)) continue;
    const units = s.units(d.id);
    const ids = units.map((u) => u.id);
    const unitOf = new Map();
    for (const u of units) {
      if (u.kind === "module") unitOf.set(u.id, u.id);
      else for (const m of s.modules) if (m.file.startsWith(`${u.file}/`)) unitOf.set(m.id, u.id);
    }
    const adjacent = (u) => {
      const res = new Set();
      for (const [m, owner] of unitOf) if (owner === u) for (const x of s.neighbours(m)) {
        const o = unitOf.get(x);
        if (o && o !== u) res.add(o);
      }
      return res;
    };
    const comps = componentsOf(ids, adjacent);

    if (units.length >= 3 && comps.length === units.length) {
      flagged.add(d.id);
      make("flat_namespace", d.file, "units and dependency components of the directory", { files: units.length, dependency_components: comps.length, units: units.map((u) => u.file) });
    } else if (units.length >= 2 && comps.length > 1 && isDescriptive(d.name, opts) && !isBucket(d.name, opts)) {
      make("decorative_hierarchy", d.file, "dependency components of a descriptively named directory", {
        name: d.name,
        dependency_components: comps.map((c) => c.map((id) => s.nodes.get(id).file)),
        cohesion: cohesion(graph, d.file).cohesion,
      });
    }

    const mods = [...unitOf.keys()];
    if (!units.length) make("orphan_directory", d.file, "orphans().directories", { modules: 0 });
    else if (mods.length && mods.every((m) => orphanMods.has(m))) make("orphan_directory", d.file, "orphans().modules covering the directory", { modules: mods.sort() });

    const c = cohesion(graph, d.file);
    if (c.cohesion !== null && c.cohesion < policy.fixed.cohesion_min) make("directory_cohesion", d.file, `cohesion(${d.file})`, { cohesion: c.cohesion, threshold: policy.fixed.cohesion_min, pairs: c.pairs });

    const { min, max } = policy.layout.fanout;
    if (units.length === 1 && units[0].kind === "module") make("over_partitioning", d.file, "contains(directory)", { children: 1, module: units[0].file });
    else if (units.length && (units.length < min || units.length > max)) make("imbalanced_fanout", d.file, "contains(directory)", { children: units.length, min, max });
  }

  for (const m of s.modules) {
    const depth = posix.dirname(m.file).split("/").length;
    if (depth > policy.layout.depth_max) make("deep_nesting", m.file, "path depth", { depth, max: policy.layout.depth_max });
  }

  // Retrieval: bundles over budget, and modules spread over too many files.
  for (const d of s.dirs) {
    if (s.roots.has(d.id)) continue;
    const { bundle } = factory.acquire(d.file);
    if (bundle.budget_used > policy.budget) make("context_bloat", d.file, `graphify(scope=${d.file}, max_tokens=${policy.budget})`, { budget_used: bundle.budget_used, budget_max: policy.budget }, undefined, tokens(bundle.budget_used));
  }
  for (const m of s.modules) {
    if (s.isEmptyPackage(m)) continue;
    const { bundle } = factory.acquire(m.file);
    if (bundle.budget_used > policy.budget) {
      make("context_bloat", m.file, `graphify(scope=${m.file}, max_tokens=${policy.budget})`, { budget_used: bundle.budget_used, budget_max: policy.budget }, undefined, tokens(bundle.budget_used));
      continue;
    }
    const files = new Set([...bundle.symbols.map((x) => x.file), ...bundle.inbound.map((e) => e.file), ...bundle.outbound.map((e) => e.file)]);
    if (files.size > policy.fixed.fragmentation_files) {
      make("context_fragmentation", m.file, `graphify(scope=${m.file}) files`, { files: [...files].sort(), limit: policy.fixed.fragmentation_files, ...(fan[m.id] ?? {}) }, undefined, {
        measurement: { metric: "files", value: files.size, unit: "files", threshold: policy.fixed.fragmentation_files },
      });
    }
  }
  return out;
}
