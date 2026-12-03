// The documentation policy a run uses: the consumer's .docs-policy.yml
// (policy/v1.json) over these defaults. Only the fields the detectors and the
// judge harness read are resolved here; the schema's own defaults are the
// source of truth, and these match them.

export const DEFAULTS = Object.freeze({
  coverage: { gate: "warn", threshold: 1 },
  naming: {
    path_segments: 3,
    forbid: ["utils", "helpers", "common", "misc", "core", "base", "shared", "lib", "types"],
    allow_qualified: true,
    test_mirror: true,
  },
  layout: { depth_min: 3, depth_max: 5, fanout: { min: 3, max: 15 }, mirror_required: true },
  graph: { summary_source: { minimum: "derived", max_inferred_share: 0.1 }, depth: 1 },
  context: { budget_tokens: 8000, domain_overrides: {}, graphify_required: true },
});

// Thresholds the policy schema does not carry yet (BACKLOG): fixed here so that
// a finding's evidence states the value it was judged against.
export const FIXED = Object.freeze({
  cohesion_min: 0.2, // co-change Jaccard below which a directory's units do not belong together
  fragmentation_files: 12, // distinct files a module's bundle may need before it is fragmented
  bucket_symbols: 10, // public top-level symbols in one file before it is a bucket candidate
});

const isObject = (v) => v !== null && typeof v === "object" && !Array.isArray(v);

function merge(base, over) {
  if (!isObject(over)) return over === undefined ? base : over;
  const out = { ...base };
  for (const [k, v] of Object.entries(over)) out[k] = isObject(base?.[k]) ? merge(base[k], v) : v;
  return out;
}

/** The effective policy for a parsed .docs-policy.yml (or none). */
export function resolvePolicy(policy = {}) {
  const p = merge(DEFAULTS, policy ?? {});
  p.budget = p.context.domain_overrides?.documentation?.budget_tokens ?? p.context.budget_tokens;
  p.fixed = { ...FIXED };
  return p;
}
