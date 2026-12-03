import { mkdtempSync, cpSync, mkdirSync, writeFileSync, readFileSync, renameSync, existsSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { execFileSync } from "node:child_process";
import { extractGraph } from "@devloop/graph";

const HERE = dirname(fileURLToPath(import.meta.url));
// Read as data only; nothing imports from conventions/ (rule 11).
export const WORKED_EXAMPLE = join(HERE, "..", "..", "..", "conventions", "documentation", "worked-example");
export const HAVE_EXAMPLE = existsSync(join(WORKED_EXAMPLE, "src"));
export const REPO_ROOT = join(HERE, "..", "..", "..");

/** A private copy of the worked example (src, tests, docs), optionally with history. */
export function exampleTree({ history = false } = {}) {
  const root = mkdtempSync(join(tmpdir(), "devloop-doc-"));
  for (const d of ["src", "tests", "docs"]) cpSync(join(WORKED_EXAMPLE, d), join(root, d), { recursive: true, filter: (p) => !p.includes("__pycache__") });
  if (history) {
    const git = (...a) => execFileSync("git", a, { cwd: root, encoding: "utf8" });
    git("init", "-q", "-b", "main");
    git("config", "user.email", "test@example.invalid");
    git("config", "user.name", "test");
    git("add", "-A");
    git("commit", "-q", "-m", "feat: the ledger");
    for (let i = 0; i < 3; i++) {
      touch(root, "src/ledger/misc/fx.py");
      git("commit", "-qam", `fix: rate ${i}`);
      touch(root, "src/ledger/misc/audit.py");
      git("commit", "-qam", `fix: audit ${i}`);
    }
  }
  return root;
}

export const graphOf = (root, opts = {}) => extractGraph(root, { history: false, ...opts });

export function touch(root, ...files) {
  for (const f of files) writeFileSync(join(root, f), readFileSync(join(root, f), "utf8") + "\n");
}
export function write(root, files) {
  for (const [rel, text] of Object.entries(files)) {
    mkdirSync(dirname(join(root, rel)), { recursive: true });
    writeFileSync(join(root, rel), text);
  }
}
export function move(root, from, to) {
  mkdirSync(dirname(join(root, to)), { recursive: true });
  renameSync(join(root, from), join(root, to));
}
export function edit(root, rel, pairs) {
  let text = readFileSync(join(root, rel), "utf8");
  for (const [a, b] of pairs) text = text.split(a).join(b);
  writeFileSync(join(root, rel), text);
}
export const remove = (root, rel) => rmSync(join(root, rel), { recursive: true, force: true });
export const tmp = () => mkdtempSync(join(tmpdir(), "devloop-doc-store-"));
