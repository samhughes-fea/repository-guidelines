// Loads the versioned schemas and validates documents against them.
//
// Layout: <schemasDir>/<kind>/v<major>.json. A document names its version in
// `schema_version` ("<major>.<minor>.<patch>"). A validator accepts the latest
// major present (N) and the one before it (N-1); anything else is rejected as
// unknown. Within a major, a minor newer than the schema file's own
// `x-schema-version` is rejected too: this validator cannot know its fields.

import { readFileSync, readdirSync, existsSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import Ajv2020 from "ajv/dist/2020.js";
import addFormats from "ajv-formats";

export const KINDS = ["finding", "policy", "provenance", "scorecard", "context-bundle"];

export const DEFAULT_SCHEMAS_DIR = join(dirname(fileURLToPath(import.meta.url)), "..", "..", "schemas");

const VERSION = /^(\d+)\.(\d+)\.(\d+)$/;

export function parseVersion(text) {
  const m = typeof text === "string" ? VERSION.exec(text) : null;
  return m ? { major: +m[1], minor: +m[2], patch: +m[3] } : null;
}

/** The schema files of one kind, keyed by major. */
export function loadKind(schemasDir, kind) {
  const dir = join(schemasDir, kind);
  const out = new Map();
  if (!existsSync(dir)) return out;
  for (const name of readdirSync(dir)) {
    const m = /^v(\d+)\.json$/.exec(name);
    if (m) out.set(+m[1], JSON.parse(readFileSync(join(dir, name), "utf8")));
  }
  return out;
}

export class SchemaSet {
  constructor(schemasDir = DEFAULT_SCHEMAS_DIR) {
    this.schemasDir = schemasDir;
    this.kinds = new Map();
    this.compiled = new Map();
    this.ajv = new Ajv2020({ allErrors: true, strict: true, strictRequired: false, strictTypes: false });
    addFormats(this.ajv);
    this.ajv.addKeyword("x-schema-version");
    for (const kind of KINDS) {
      const byMajor = loadKind(schemasDir, kind);
      if (byMajor.size) this.kinds.set(kind, byMajor);
    }
  }

  /** Latest major (N) for a kind. */
  latest(kind) {
    const majors = [...(this.kinds.get(kind)?.keys() ?? [])];
    return majors.length ? Math.max(...majors) : null;
  }

  /** The majors a validator accepts for a kind: N and N-1, where present. */
  accepted(kind) {
    const n = this.latest(kind);
    if (n === null) return [];
    return [n, n - 1].filter((m) => this.kinds.get(kind).has(m));
  }

  schema(kind, major) {
    return this.kinds.get(kind)?.get(major) ?? null;
  }

  compile(kind, major) {
    const key = `${kind}@${major}`;
    if (!this.compiled.has(key)) {
      const schema = this.schema(kind, major);
      this.compiled.set(key, this.ajv.compile(schema));
    }
    return this.compiled.get(key);
  }

  /**
   * Validate one document. Returns { ok, errors, major }.
   * errors are strings: "<path> <message>".
   */
  validate(kind, doc) {
    if (!this.kinds.has(kind)) return fail(`unknown kind "${kind}"`);
    if (doc === null || typeof doc !== "object" || Array.isArray(doc)) return fail("document must be an object");
    if (!("schema_version" in doc)) return fail("/schema_version is required");
    const v = parseVersion(doc.schema_version);
    if (!v) return fail(`/schema_version "${doc.schema_version}" is not <major>.<minor>.<patch>`);
    const accepted = this.accepted(kind);
    if (!accepted.includes(v.major)) {
      return fail(`/schema_version ${doc.schema_version} is unknown: ${kind} accepts major ${accepted.join(" or ")}`);
    }
    const schema = this.schema(kind, v.major);
    const own = parseVersion(schema["x-schema-version"]);
    if (own && v.minor > own.minor) {
      return fail(`/schema_version ${doc.schema_version} is newer than this validator's ${kind} v${v.major} (${schema["x-schema-version"]})`);
    }
    const check = this.compile(kind, v.major);
    const ok = check(doc);
    const errors = ok ? [] : check.errors.map((e) => `${e.instancePath || "/"} ${e.message}${detail(e)}`);
    errors.push(...semanticErrors(kind, doc));
    return { ok: errors.length === 0, errors, major: v.major };
  }
}

function detail(e) {
  if (e.keyword === "additionalProperties") return `: ${e.params.additionalProperty}`;
  if (e.keyword === "enum") return `: ${e.params.allowedValues.join(", ")}`;
  if (e.keyword === "const") return `: ${JSON.stringify(e.params.allowedValue)}`;
  return "";
}

function fail(message) {
  return { ok: false, errors: [message], major: null };
}

// Rules JSON Schema cannot express cleanly. Each is a contract, not a style.
function semanticErrors(kind, doc) {
  const errors = [];
  if (kind === "finding" && doc.evidence && typeof doc.evidence === "object") {
    // Rule 7: non-authoritative (LLM-derived) evidence cannot file a finding on
    // its own. Something deterministic, or the judge's own failed explanation
    // (structural_ambiguity), must stand beside it.
    const ev = doc.evidence;
    const blocks = Object.keys(ev);
    const onlyGraph = blocks.length === 1 && blocks[0] === "graph_evidence";
    if (onlyGraph && ev.graph_evidence?.authoritative === false) {
      errors.push("/evidence only non-authoritative graph_evidence: LLM-derived annotations cannot file a finding");
    }
    if (doc.cross_refs?.includes(doc.finding_id)) {
      errors.push("/cross_refs a finding cannot refer to itself");
    }
  }
  if (kind === "scorecard" && doc.domains && typeof doc.domains === "object") {
    for (const [name, d] of Object.entries(doc.domains)) {
      const b = d?.disposition_breakdown;
      if (b && Number.isInteger(d.findings_total)) {
        const sum = (b.accepted ?? 0) + (b.rejected_as_noise ?? 0) + (b.deferred ?? 0) + (b.untriaged ?? 0);
        if (sum !== d.findings_total) {
          errors.push(`/domains/${name}/disposition_breakdown sums to ${sum}, findings_total is ${d.findings_total}`);
        }
      }
    }
  }
  if (kind === "context-bundle" && Array.isArray(doc.symbols)) {
    const ids = new Set();
    for (const n of doc.symbols) {
      if (n && ids.has(n.id)) errors.push(`/symbols duplicate id ${n.id}`);
      if (n) ids.add(n.id);
    }
  }
  return errors;
}
