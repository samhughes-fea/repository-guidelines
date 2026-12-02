import { mkdtempSync, cpSync, mkdirSync, writeFileSync, readFileSync, renameSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { execFileSync } from "node:child_process";

const HERE = dirname(fileURLToPath(import.meta.url));
// The worked example this substrate is built against. Tests read it as data;
// nothing imports from conventions/ (rule 11).
export const WORKED_EXAMPLE = join(HERE, "..", "..", "..", "conventions", "documentation", "worked-example");
export const HAVE_EXAMPLE = existsSync(join(WORKED_EXAMPLE, "src"));

export function git(root, ...args) {
  return execFileSync("git", args, { cwd: root, encoding: "utf8" });
}

/** A private git repository holding a copy of the worked example, with history. */
export function exampleRepo({ history = true } = {}) {
  const root = mkdtempSync(join(tmpdir(), "devloop-graph-"));
  for (const d of ["src", "tests", "docs"]) cpSync(join(WORKED_EXAMPLE, d), join(root, d), { recursive: true, filter: (p) => !p.includes("__pycache__") });
  if (history) {
    git(root, "init", "-q", "-b", "main");
    git(root, "config", "user.email", "test@example.invalid");
    git(root, "config", "user.name", "test");
    git(root, "add", "-A");
    git(root, "commit", "-q", "-m", "feat: the ledger");
    // Three commits that change modules together, so co-change has signal.
    touch(root, "src/ledger/accounts.py", "src/ledger/reconcile.py");
    git(root, "commit", "-qam", "fix: matching window");
    touch(root, "src/ledger/accounts.py", "src/ledger/reconcile.py", "src/ledger/export.py");
    git(root, "commit", "-qam", "feat: export totals");
    touch(root, "src/ledger/misc/fx.py");
    git(root, "commit", "-qam", "fix: euro rate");
  }
  return root;
}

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
