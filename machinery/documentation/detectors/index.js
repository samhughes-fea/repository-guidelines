// Run every detector over one graph and number the findings.
//
// Detectors are deterministic (rule 5): the same tree and policy give the same
// findings in the same order with the same IDs. They file findings untriaged
// (no disposition); triage is a human's or a mechanism's (rule 6).

import * as coverage from "./coverage/index.js";
import * as xref from "./xref/index.js";
import * as naming from "./naming/index.js";
import * as layout from "./layout/index.js";
import { structureOf } from "./structure.js";
import { findingFactory } from "../findings.js";
import { resolvePolicy } from "../policy.js";

export const DETECTORS = Object.freeze({ coverage, xref, naming, layout });

/**
 * @param {object} graph   from extractGraph
 * @param {object} [opts]
 * @param {object} [opts.policy]     a parsed .docs-policy.yml
 * @param {string[]} [opts.only]     detector names to run
 * @param {number} [opts.firstId=1]  the first finding number to use
 * @returns {{ findings: object[], signals: object }}
 */
export function runDetectors(graph, { policy, only, firstId = 1 } = {}) {
  const p = resolvePolicy(policy);
  const factory = findingFactory(graph, { budget: p.budget });
  const s = structureOf(graph);
  const names = only ?? Object.keys(DETECTORS);
  const findings = names.flatMap((n) => {
    const d = DETECTORS[n];
    if (!d) throw new Error(`unknown detector ${n} (known: ${Object.keys(DETECTORS).join(", ")})`);
    return d.detect(graph, p, factory, s);
  });
  findings.forEach((f, i) => {
    f.finding_id = `doc-${String(firstId + i).padStart(4, "0")}`;
  });
  return { findings, signals: { growth: naming.signals(graph) } };
}
