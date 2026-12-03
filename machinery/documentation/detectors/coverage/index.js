// Coverage: every public symbol has a doc entry (spec §2). One doc_stale
// finding per module whose public symbols no doc names in backticks.
//
// The policy's coverage.gate decides whether anything is reported (off) and
// coverage.threshold the share of public symbols that must be documented; below
// it, each module with gaps is reported. At or above it, nothing is.

import { unmapped } from "@devloop/graph";
import { graphEvidence } from "../../findings.js";

export const NAME = "coverage";

/** Public symbols the coverage rule counts (as the graph's unmapped query does). */
function counted(graph) {
  return [...graph.nodes.values()]
    .filter((n) => !n.test && n.public && ["module", "class", "function", "method"].includes(n.kind))
    .filter((n) => !(n.kind === "module" && n.package))
    .filter((n) => !(n.kind === "method" && n.name.startsWith("__")));
}

export function detect(graph, policy, factory) {
  if (policy.coverage.gate === "off") return [];
  const all = counted(graph);
  const missing = unmapped(graph);
  const share = all.length ? 1 - missing.length / all.length : 1;
  if (share >= policy.coverage.threshold) return [];
  const byModule = new Map();
  for (const id of missing) {
    const n = graph.nodes.get(id);
    const mod = n.kind === "module" ? id : n.module;
    if (!byModule.has(mod)) byModule.set(mod, []);
    byModule.get(mod).push(id);
  }
  return [...byModule]
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([mod, ids]) =>
      factory.make({
        subclass: "doc_stale",
        detector: NAME,
        module: graph.nodes.get(mod).file,
        evidence: graphEvidence("unmapped()", { undocumented: ids, coverage: Math.round(share * 1000) / 1000, threshold: policy.coverage.threshold }, "python-symbols@0.1.0"),
      }),
    );
}
