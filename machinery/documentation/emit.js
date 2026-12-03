// emit-finding: the only way a finding enters a findings store. It validates
// against finding/v1.json (N and N-1) and refuses, writing nothing, if any
// finding in the batch fails. On top of the schema it refuses:
//
//   - a finding without context_acquired (every finding must say how its
//     context was acquired, so a reviewer can rebuild the bundle);
//   - structural_ambiguity without attempted_explanation and why_it_failed;
//   - circular_dependency without proposed_break_point;
//   - a finding ID already in the store with different content.

import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { SchemaSet } from "@devloop/contracts";

let shared;
const schemas = () => (shared ??= new SchemaSet());

/** Problems with one finding; empty when it may be emitted. */
export function checkFinding(finding, set = schemas()) {
  const p = [];
  if (finding === null || typeof finding !== "object" || Array.isArray(finding)) return ["not a JSON object"];
  const r = set.validate("finding", finding);
  for (const e of r.errors) p.push(e);
  if (!finding.context_acquired) p.push("context_acquired is missing: run graphify on the scope and record {query, bundle_hash, tokens}");
  if (finding.subclass === "structural_ambiguity") {
    for (const k of ["attempted_explanation", "why_it_failed"]) if (!finding.evidence?.[k]) p.push(`structural_ambiguity needs evidence.${k}`);
  }
  if (finding.subclass === "circular_dependency" && !finding.proposed_break_point) p.push("circular_dependency needs proposed_break_point {from, to}");
  return [...new Set(p)];
}

/**
 * Validate a batch and write it to a store, all or nothing.
 * @param {object[]} findings
 * @param {string} store  directory; created if missing
 * @returns {{ written: string[], refused: {finding_id: string, problems: string[]}[] }}
 */
export function emitFindings(findings, store, { dryRun = false } = {}) {
  const refused = [];
  const ids = new Set();
  for (const f of findings) {
    const problems = checkFinding(f);
    const id = f?.finding_id ?? "(no finding_id)";
    if (ids.has(id)) problems.push(`finding_id ${id} appears twice in the batch`);
    ids.add(id);
    const path = join(store, `${id}.json`);
    if (!problems.length && existsSync(path) && readFileSync(path, "utf8") !== serialise(f)) problems.push(`${path} exists with different content; findings are not overwritten`);
    if (problems.length) refused.push({ finding_id: id, problems });
  }
  if (refused.length || dryRun) return { written: [], refused };
  mkdirSync(store, { recursive: true });
  const written = findings.map((f) => {
    const path = join(store, `${f.finding_id}.json`);
    writeFileSync(path, serialise(f));
    return path;
  });
  return { written, refused };
}

export const serialise = (f) => `${JSON.stringify(f, null, 2)}\n`;
