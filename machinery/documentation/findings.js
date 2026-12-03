// Building findings (finding/v1.json) from detector results. Every finding
// carries context_acquired: the graphify call on its scope that a reviewer can
// re-run to see what the detector saw (spec §5).

import { createHash } from "node:crypto";
import { graphify } from "@devloop/graph";

export const DOMAIN = "documentation";
export const VERSION = "0.2.0";

const SEVERITY = Object.freeze({
  doc_stale: "low",
  opaque_name: "low",
  generic_bucket: "low",
  summary_unavailable: "low",
  name_content_mismatch: "medium",
  test_mirror_missing: "low",
  decorative_hierarchy: "high", // safety-critical: a lying tree yields confidently wrong findings
  boundary_leak: "medium",
  flat_namespace: "medium",
  orphan_directory: "low",
  directory_cohesion: "low",
  imbalanced_fanout: "low",
  over_partitioning: "low",
  deep_nesting: "low",
  circular_dependency: "medium",
  context_bloat: "medium",
  context_fragmentation: "medium",
});

const RESOLUTION = Object.freeze({
  doc_stale: "doc_fix",
  directory_cohesion: "design_note",
  test_mirror_missing: "test_fix",
});

const hash = (bundle) => `sha256:${createHash("sha256").update(JSON.stringify(bundle)).digest("hex")}`;

/** The scope graphify takes for a finding's module: a directory path or a module's file. */
export function scopeOf(graph, module) {
  if (graph.nodes.has(`dir:${module}`)) return module;
  const n = graph.nodes.get(module);
  if (n) return n.kind === "directory" ? n.file : n.kind === "module" ? n.file : graph.nodes.get(n.module)?.file ?? n.file;
  const byFile = [...graph.nodes.values()].find((m) => m.kind === "module" && m.file === module);
  if (byFile) return module;
  // Not a graph node (a doc file): the shallowest source directory.
  const dirs = [...graph.nodes.values()].filter((m) => m.kind === "directory" && !m.test).map((m) => m.file);
  return dirs.sort((a, b) => a.split("/").length - b.split("/").length || a.localeCompare(b))[0];
}

/**
 * A finding factory bound to one graph and budget. Bundles are built once per
 * scope and reused, so a run's cost is one graphify per scope that has findings.
 */
export function findingFactory(graph, { budget }) {
  const bundles = new Map();
  const acquire = (scope) => {
    if (!bundles.has(scope)) {
      const bundle = graphify(graph, scope, { max_tokens: budget });
      const ctx = { query: `graphify(scope=${scope}, max_tokens=${budget})`, bundle_hash: hash(bundle), tokens: bundle.budget_used };
      const self = bundle.symbols.find((s) => s.file === scope || s.id === scope);
      if (self) ctx.summary_source = self.summary_source;
      bundles.set(scope, { bundle, ctx });
    }
    return bundles.get(scope);
  };
  return {
    acquire,
    /**
     * @param {object} f
     * @param {string} f.subclass
     * @param {string} f.detector     detector directory name, e.g. naming
     * @param {string} f.module       path or symbol id
     * @param {object} f.evidence     finding evidence blocks
     * @param {string} [f.severity]
     * @param {object} [f.extra]      further finding fields, e.g. proposed_break_point
     */
    make({ subclass, detector, module, evidence, severity, extra = {} }) {
      const scope = scopeOf(graph, module);
      return {
        schema_version: "1.0.0",
        finding_id: "doc-0000", // numbered by runDetectors
        module,
        domain: DOMAIN,
        subclass,
        detected_by: `detector:${detector}@${VERSION}`,
        evidence,
        context_acquired: acquire(scope).ctx,
        proposed_resolution: RESOLUTION[subclass] ?? "code_fix",
        ...extra,
        status: "open",
        severity: severity ?? SEVERITY[subclass] ?? "low",
      };
    },
  };
}

/** graph_evidence for a deterministic query. */
export function graphEvidence(query, result, extractor = "python-deps@0.1.0") {
  return { graph_evidence: { query, result, extractor, authoritative: true } };
}
