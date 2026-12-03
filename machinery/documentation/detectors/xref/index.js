// Cross-references: every symbol a doc names must exist. A backticked name
// that looks like a code reference and resolves to nothing is a doc_stale
// finding on the doc file.
//
// "Looks like a code reference": a call form (`name()`), or a dotted name whose
// first part is a known package, module or class. Other backticked text
// (`True`, a shell command, a file name) is left alone, so prose is not
// mistaken for references.

import { readFileSync } from "node:fs";
import { join } from "node:path";
import { graphEvidence } from "../../findings.js";

export const NAME = "xref";

const TICKED = /`([A-Za-z_][\w.]*)(\(\))?`/g;

function names(graph) {
  const known = new Set();
  const heads = new Set();
  for (const n of graph.nodes.values()) {
    if (n.kind === "directory") continue;
    known.add(n.id);
    known.add(n.name);
    if (n.kind === "method") known.add(n.id.slice(n.module.length + 1));
    if (n.kind === "module" || n.kind === "class") {
      heads.add(n.name);
      heads.add(n.id.split(".")[0]);
    }
  }
  return { known, heads };
}

/** Broken references in one doc's text, with line numbers. */
export function brokenRefs(text, { known, heads }) {
  const out = [];
  text.split("\n").forEach((line, i) => {
    for (const m of line.matchAll(TICKED)) {
      const [, ref, call] = m;
      const dotted = ref.includes(".");
      if (!call && !(dotted && heads.has(ref.split(".")[0]))) continue;
      if (dotted && /\.(py|md|js|json|ya?ml|toml|txt)$/.test(ref)) continue; // a file name
      if (!known.has(ref)) out.push({ ref: call ? `${ref}()` : ref, line: i + 1 });
    }
  });
  return out;
}

export function detect(graph, policy, factory) {
  if (!graph.root) return [];
  const idx = names(graph);
  const out = [];
  for (const d of [...graph.docs].sort((a, b) => a.file.localeCompare(b.file))) {
    const broken = brokenRefs(readFileSync(join(graph.root, d.file), "utf8"), idx);
    if (!broken.length) continue;
    // A doc has no graph node of its own; its findings are scoped to the
    // modules it does name, or the source tree when it names none.
    const scopeModule = d.symbols.map((s) => graph.nodes.get(s)).find(Boolean);
    const scope = scopeModule ? (scopeModule.kind === "module" ? scopeModule.file : graph.nodes.get(scopeModule.module).file) : null;
    const f = factory.make({
      subclass: "doc_stale",
      detector: NAME,
      module: scope ?? d.file,
      evidence: { ...graphEvidence(`xref(${d.file})`, { doc: d.file, broken }, "python-symbols@0.1.0"), artifact_ref: `${d.file}#L${broken[0].line}` },
    });
    out.push(f);
  }
  return out;
}
