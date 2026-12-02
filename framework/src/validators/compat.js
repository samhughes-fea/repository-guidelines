// Additive-only enforcement (rule 1). Compares a published schema with its
// proposed replacement at the same path and lists every change that could make
// a document valid under the old schema invalid under the new one, plus new
// fields that break the "optional with a default" rule.
//
// The comparison is structural and conservative: a change it cannot prove safe
// (a changed pattern, a new conditional) counts as breaking. Breaking changes
// belong in a new major file, v<N+1>.json, never in place.

const BOUNDS_UP = ["minimum", "exclusiveMinimum", "minLength", "minItems", "minProperties"];
const BOUNDS_DOWN = ["maximum", "exclusiveMaximum", "maxLength", "maxItems", "maxProperties"];

function types(s) {
  if (s.type === undefined) return null;
  return new Set(Array.isArray(s.type) ? s.type : [s.type]);
}

function same(a, b) {
  return JSON.stringify(a) === JSON.stringify(b);
}

/**
 * @returns {{breaking: string[], additive: string[]}}
 */
export function checkCompat(oldSchema, newSchema) {
  const breaking = [];
  const additive = [];
  walk(oldSchema, newSchema, "", breaking, additive);

  const ov = oldSchema?.["x-schema-version"];
  const nv = newSchema?.["x-schema-version"];
  const om = ov?.split(".")[0];
  const nm = nv?.split(".")[0];
  if (om !== nm) breaking.push(`x-schema-version major changed in place (${ov} -> ${nv}): add v${nm}.json instead`);
  if (additive.length && ov === nv) {
    breaking.push(`additive changes without a version bump: raise x-schema-version's minor (${ov})`);
  }
  if (!same(oldSchema?.$id, newSchema?.$id)) breaking.push(`$id changed (${oldSchema?.$id} -> ${newSchema?.$id})`);
  return { breaking, additive };
}

function walk(o, n, path, breaking, additive) {
  if (o === undefined) return;
  if (n === undefined) {
    breaking.push(`${path || "/"} removed`);
    return;
  }
  if (typeof o !== "object" || o === null || typeof n !== "object" || n === null) {
    if (!same(o, n)) breaking.push(`${path || "/"} changed`);
    return;
  }

  const ot = types(o);
  const nt = types(n);
  if (ot && !nt) {
    // Dropping a type constraint widens; fine.
  } else if (!ot && nt) {
    breaking.push(`${path || "/"} type constrained to ${[...nt].join("|")}`);
  } else if (ot && nt) {
    for (const t of ot) {
      if (!nt.has(t) && !(t === "integer" && nt.has("number"))) breaking.push(`${path || "/"} type ${t} removed`);
    }
  }

  if (o.enum || n.enum) {
    if (!n.enum) {
      // Dropping enum widens.
    } else if (!o.enum) {
      breaking.push(`${path || "/"} enum added`);
    } else {
      for (const v of o.enum) if (!n.enum.some((x) => same(x, v))) breaking.push(`${path || "/"} enum value ${JSON.stringify(v)} removed`);
      for (const v of n.enum) if (!o.enum.some((x) => same(x, v))) additive.push(`${path || "/"} enum value ${JSON.stringify(v)} added`);
    }
  }
  if ("const" in n && !same(o.const, n.const)) breaking.push(`${path || "/"} const changed`);
  if ("pattern" in n && o.pattern !== n.pattern) breaking.push(`${path || "/"} pattern changed`);
  if ("format" in n && o.format !== n.format) breaking.push(`${path || "/"} format changed`);
  for (const k of BOUNDS_UP) if (k in n && !(k in o && o[k] >= n[k])) breaking.push(`${path || "/"} ${k} tightened`);
  for (const k of BOUNDS_DOWN) if (k in n && !(k in o && o[k] <= n[k])) breaking.push(`${path || "/"} ${k} tightened`);
  if (n.uniqueItems === true && o.uniqueItems !== true) breaking.push(`${path || "/"} uniqueItems added`);

  // Required: a newly required field breaks every document without it.
  const oreq = new Set(o.required ?? []);
  for (const r of n.required ?? []) if (!oreq.has(r)) breaking.push(`${path}/${r} became required`);

  // Properties.
  const op = o.properties ?? {};
  const np = n.properties ?? {};
  for (const k of Object.keys(op)) {
    if (!(k in np)) breaking.push(`${path}/${k} removed`);
    else walk(op[k], np[k], `${path}/${k}`, breaking, additive);
  }
  for (const k of Object.keys(np)) {
    if (k in op) continue;
    additive.push(`${path}/${k} added`);
    if (!("default" in np[k]) && !np[k].$ref) breaking.push(`${path}/${k} added without a default (new fields are optional with defaults)`);
  }

  // Closing an open object breaks documents that used the opening.
  const oap = o.additionalProperties;
  const nap = n.additionalProperties;
  if (oap !== false && nap === false) {
    breaking.push(`${path || "/"} additionalProperties closed`);
  } else if (typeof oap === "object" && typeof nap === "object") {
    walk(oap, nap, `${path}/*`, breaking, additive);
  }
  if (o.propertyNames || n.propertyNames) walk(o.propertyNames ?? {}, n.propertyNames ?? {}, `${path}/<name>`, breaking, additive);

  if (o.items || n.items) {
    if (!o.items) breaking.push(`${path || "/"} items constrained`);
    else walk(o.items, n.items ?? {}, `${path}[]`, breaking, additive);
  }

  // Shared definitions.
  const od = o.$defs ?? {};
  const nd = n.$defs ?? {};
  for (const k of Object.keys(od)) {
    if (!(k in nd)) breaking.push(`${path}/$defs/${k} removed`);
    else walk(od[k], nd[k], `${path}/$defs/${k}`, breaking, additive);
  }
  if (!same(o.$ref, n.$ref) && ("$ref" in o || "$ref" in n)) breaking.push(`${path || "/"} $ref changed`);

  // Conditionals and combinators: any change is treated as breaking, since
  // proving a new branch only widens is out of reach for a structural check.
  for (const k of ["allOf", "anyOf", "oneOf", "not", "if", "then", "else"]) {
    if (!same(o[k], n[k])) breaking.push(`${path || "/"} ${k} changed`);
  }
}
