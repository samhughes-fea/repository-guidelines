// Rule 13: a judge reads only files its bundle surfaced.
//
// createJudgeTools builds the judge's entire tool surface: graphify and a
// read() that refuses any path the latest bundle did not list in `outbound`
// or `docs` (or the scope's own symbols' files). It is enforced here, in the
// tool configuration, not by asking the model nicely.

import { createHash } from "node:crypto";
import { posix } from "node:path";

export const JUDGE_TOOLS = Object.freeze(["graphify", "read"]);

export class SpeculativeReadError extends Error {
  constructor(path) {
    super(`read refused: ${path} is not in the bundle; call graphify with a narrower scope`);
    this.name = "SpeculativeReadError";
    this.path = path;
  }
}

/** Files a judge may read from one bundle. */
export function surfacedFiles(bundle) {
  const files = new Set();
  for (const e of bundle.outbound ?? []) files.add(posix.normalize(e.file));
  for (const d of bundle.docs ?? []) files.add(posix.normalize(d.file));
  for (const s of bundle.symbols ?? []) files.add(posix.normalize(s.file));
  return files;
}

export function bundleHash(bundle) {
  return "sha256:" + createHash("sha256").update(JSON.stringify(bundle)).digest("hex");
}

/**
 * @param {object} deps
 * @param {(scope: string, opts: object) => object} deps.graphify
 * @param {(path: string) => string} deps.readFile
 */
export function createJudgeTools({ graphify, readFile }) {
  const allowed = new Set();
  const log = { graphify: [], reads: [], refused: [] };
  return {
    log,
    tools: {
      graphify(scope, opts = {}) {
        const bundle = graphify(scope, opts);
        for (const f of surfacedFiles(bundle)) allowed.add(f);
        const record = { query: `graphify(${JSON.stringify({ scope, ...opts })})`, bundle_hash: bundleHash(bundle), tokens: bundle.budget_used };
        log.graphify.push(record);
        return bundle;
      },
      read(path) {
        const p = posix.normalize(path);
        if (!allowed.has(p)) {
          log.refused.push(p);
          throw new SpeculativeReadError(p);
        }
        log.reads.push(p);
        return readFile(p);
      },
    },
  };
}
