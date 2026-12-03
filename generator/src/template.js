// Rendering adopters/copier without Copier. The template keeps to what both can
// render: [[ name ]] substitution in file contents and paths, files ending in
// the templates suffix rendered, others copied as they are. Anything else in a
// template ([% blocks %], filters) is refused, so the two never disagree.

import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative, sep } from "node:path";
import { parse } from "yaml";

const VAR = /\[\[\s*([A-Za-z_][A-Za-z0-9_]*)\s*\]\]/g;
const UNSUPPORTED = /\[%|\[#|\[\[\s*[^\]\s]+\s*\|/;

/** copier.yml: settings and the questions with their defaults. */
export function loadTemplate(dir) {
  const spec = parse(readFileSync(join(dir, "copier.yml"), "utf8"));
  const questions = Object.fromEntries(Object.entries(spec).filter(([k]) => !k.startsWith("_")));
  const defaults = Object.fromEntries(Object.entries(questions).map(([k, q]) => [k, String(q?.default ?? "")]));
  return {
    dir,
    root: join(dir, spec._subdirectory ?? "."),
    suffix: spec._templates_suffix ?? ".jinja",
    questions,
    defaults,
    version: defaults.template_version,
  };
}

export function renderText(text, answers, where = "template") {
  if (UNSUPPORTED.test(text)) throw new Error(`${where}: only [[ name ]] substitution is supported`);
  return text.replace(VAR, (_, name) => {
    if (!(name in answers)) throw new Error(`${where}: no answer for ${name}`);
    return answers[name];
  });
}

function walk(dir) {
  const out = [];
  for (const name of readdirSync(dir).sort()) {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) out.push(...walk(p));
    else out.push(p);
  }
  return out;
}

/**
 * Render every template file. @returns {{path: string, content: string}[]}
 * with POSIX paths relative to the target.
 */
export function render(tpl, answers) {
  const all = { ...tpl.defaults, ...answers };
  return walk(tpl.root).map((abs) => {
    const rel = relative(tpl.root, abs).split(sep).join("/");
    const templated = rel.endsWith(tpl.suffix);
    const path = renderText(templated ? rel.slice(0, -tpl.suffix.length) : rel, all, rel);
    const raw = readFileSync(abs, "utf8");
    return { path, content: templated ? renderText(raw, all, rel) : raw };
  });
}
