// The judge harness: runs a judge prompt against one scope with the tool
// surface its tools.json allows, and turns what it returns into findings or
// proposals that the mechanisms can check. The model is injected: anything with
// async run({ prompt, scope, bundle, budget, tools }) -> { findings?, proposals? }.
//
// What the harness enforces, so the prompt does not have to be trusted:
//   - the tool surface is exactly tools.json, built from createJudgeTools
//     (graphify + a read() that refuses files no bundle surfaced; rule 13);
//   - protocol step 1: the harness runs graphify on the scope first;
//   - protocol step 3: an over-budget bundle files context_bloat and the model
//     is never called;
//   - every finding gets context_acquired from a graphify call actually made;
//   - a judge files only the classes in its may_file list, each with at least
//     one deterministic evidence block (rule 7), and passes emit-finding's checks;
//   - name-proposer returns renames only: from is a node in a bundle, to is a
//     bare name.

import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { createJudgeTools, surfacedFiles, JUDGE_TOOLS } from "@devloop/contracts";
import { graphify, isDescriptive } from "@devloop/graph";
import { checkFinding } from "../emit.js";
import { resolvePolicy } from "../policy.js";

const HERE = dirname(fileURLToPath(import.meta.url));
export const JUDGES = Object.freeze(["doc-auditor", "name-proposer"]);

/** A judge's prompt, configuration and prompt version (e.g. doc-auditor@v1). */
export function loadJudge(name) {
  if (!JUDGES.includes(name)) throw new Error(`unknown judge ${name} (known: ${JUDGES.join(", ")})`);
  const config = JSON.parse(readFileSync(join(HERE, name, "tools.json"), "utf8"));
  for (const t of config.tools) if (!JUDGE_TOOLS.includes(t)) throw new Error(`${name}/tools.json: tool ${t} is outside ${JUDGE_TOOLS.join(" + ")}`);
  const prompt = readFileSync(join(HERE, name, config.prompt), "utf8");
  return { name, config, prompt, version: `${name}@${config.prompt.replace(/\.md$/, "")}` };
}

const DETERMINISTIC = (ev = {}) => ev.graph_evidence?.authoritative === true || !!ev.measurement || !!ev.mutation_evidence;

export class ProtocolError extends Error {}

/**
 * @param {object} a
 * @param {string} a.judge        doc-auditor | name-proposer
 * @param {object} a.graph        from extractGraph
 * @param {string} a.scope        a module file or directory in the graph
 * @param {object} a.model        { run(input) }
 * @param {object} [a.policy]     a parsed .docs-policy.yml
 * @param {string} [a.runId]
 * @param {number} [a.firstId=1]  first finding number
 * @param {(path: string) => string} [a.readFile]  defaults to reading under graph.root
 */
export async function runJudge({ judge, graph, scope, model, policy, runId = "local", firstId = 1, readFile }) {
  const j = loadJudge(judge);
  const p = resolvePolicy(policy);
  const budget = p.budget;
  const read = readFile ?? ((path) => readFileSync(join(graph.root, path), "utf8"));
  const guard = createJudgeTools({ graphify: (s, o) => graphify(graph, s, o), readFile: read });
  // Every bundle acquired, with what it surfaced, for context_acquired.
  const acquired = [];
  const surface = {
    graphify(s, o) {
      const b = guard.tools.graphify(s, o);
      const rec = guard.log.graphify[guard.log.graphify.length - 1];
      acquired.push({ ...rec, files: surfacedFiles(b), ids: new Set(b.symbols.map((x) => x.id)) });
      return b;
    },
    read: guard.tools.read,
  };
  // Expose only what tools.json lists: configuration, not prompt text.
  const tools = Object.fromEntries(j.config.tools.map((t) => [t, surface[t]]));
  const agent = { role: j.config.role, prompt_version: j.version, run_id: runId };
  const detectedBy = `judge:${j.version.replace("@v", "@")}.0.0`;

  const bundle = tools.graphify(scope, { max_tokens: budget });
  const first = acquired[0];
  const context = (rec) => ({ query: rec.query, bundle_hash: rec.bundle_hash, tokens: rec.tokens });
  const base = (n) => ({ schema_version: "1.0.0", finding_id: `doc-${String(firstId + n).padStart(4, "0")}`, domain: "documentation", detected_by: detectedBy, agent, status: "open" });

  if (bundle.budget_used > budget) {
    if (!j.config.may_file.includes("context_bloat")) return { findings: [], proposals: [], refused: [], log: guard.log, stopped: "over_budget" };
    const f = {
      ...base(0),
      module: scope,
      subclass: "context_bloat",
      evidence: { measurement: { metric: "budget_used", value: bundle.budget_used, unit: "tokens", threshold: budget } },
      context_acquired: context(first),
      proposed_resolution: "code_fix",
      severity: "medium",
    };
    const problems = checkFinding(f);
    if (problems.length) throw new ProtocolError(`context_bloat finding invalid: ${problems.join("; ")}`);
    return { findings: [f], proposals: [], refused: [], log: guard.log, stopped: "over_budget" };
  }

  const output = (await model.run({ prompt: j.prompt, scope, bundle, budget, tools })) ?? {};
  const refused = [];

  // Findings.
  const findings = [];
  for (const raw of output.findings ?? []) {
    const why = [];
    if (!j.config.may_file.includes(raw.subclass)) why.push(`${judge} may not file ${raw.subclass} (may_file: ${j.config.may_file.join(", ") || "none"})`);
    if (!DETERMINISTIC(raw.evidence)) why.push("no deterministic evidence: graph_evidence (authoritative), measurement or mutation_evidence is required (rule 7)");
    // context_acquired: the latest graphify whose bundle covers the finding's module.
    // context_acquired: the scope's own bundle when it covers the module, else
    // the latest narrower bundle that does.
    const covers = (g) => g.files.has(raw.module) || g === first && raw.module === scope;
    const rec = covers(first) ? first : [...acquired].reverse().find(covers) ?? null;
    if (!rec) why.push(`${raw.module} is in no bundle this run acquired; graphify it first`);
    const f = {
      ...base(findings.length),
      module: raw.module,
      subclass: raw.subclass,
      evidence: raw.evidence,
      ...(rec ? { context_acquired: context(rec) } : {}),
      proposed_resolution: raw.proposed_resolution,
      ...(raw.cross_refs ? { cross_refs: raw.cross_refs } : {}),
      ...(raw.proposed_break_point ? { proposed_break_point: raw.proposed_break_point } : {}),
      severity: raw.severity ?? "medium",
    };
    if (!f.proposed_resolution) delete f.proposed_resolution;
    if (!why.length) why.push(...checkFinding(f));
    if (why.length) refused.push({ kind: "finding", item: raw, problems: why });
    else findings.push(f);
  }

  // Proposals (renames only).
  const proposals = [];
  const seen = new Set(acquired.flatMap((g) => [...g.ids]));
  for (const raw of output.proposals ?? []) {
    const why = [];
    if (judge !== "name-proposer") why.push(`${judge} does not propose renames`);
    if (!seen.has(raw.from)) why.push(`${raw.from} is in no bundle this run acquired`);
    if (typeof raw.to !== "string" || !/^[A-Za-z_][A-Za-z0-9_]*$/.test(raw.to)) why.push(`${JSON.stringify(raw.to)} is not a bare name: a rename keeps the node where it is`);
    else if (!isDescriptive(raw.to)) why.push(`${raw.to} is not descriptive by naming.md`);
    const extra = Object.keys(raw).filter((k) => !["from", "to", "reason"].includes(k));
    if (extra.length) why.push(`not a rename: unexpected ${extra.join(", ")}`);
    if (why.length) refused.push({ kind: "proposal", item: raw, problems: why });
    else proposals.push({ from: raw.from, to: raw.to, reason: raw.reason ?? "" });
  }
  return { findings, proposals, refused, log: guard.log };
}
