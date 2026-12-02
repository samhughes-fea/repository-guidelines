import { mkdtempSync, mkdirSync, writeFileSync, readFileSync, readdirSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { execFileSync } from "node:child_process";

export const HERE = dirname(fileURLToPath(import.meta.url));
export const FIXTURES = join(HERE, "fixtures");
export const REPO_ROOT = join(HERE, "..", "..");

/** A temporary directory holding the given files ({path: string | object}). */
export function makeRepo(files = {}, { git = false } = {}) {
  const root = mkdtempSync(join(tmpdir(), "devloop-"));
  writeFiles(root, files);
  if (git) {
    sh(root, "init", "-q", "-b", "main");
    sh(root, "config", "user.email", "test@example.invalid");
    sh(root, "config", "user.name", "test");
    sh(root, "add", "-A");
    sh(root, "commit", "-q", "--allow-empty", "-m", "chore: fixture");
  }
  return root;
}

export function writeFiles(root, files) {
  for (const [rel, body] of Object.entries(files)) {
    const p = join(root, rel);
    mkdirSync(dirname(p), { recursive: true });
    writeFileSync(p, typeof body === "string" ? body : JSON.stringify(body, null, 2));
  }
}

export function sh(root, ...args) {
  return execFileSync("git", args, { cwd: root, encoding: "utf8" });
}

export function fixture(kind, name) {
  return JSON.parse(readFileSync(join(FIXTURES, "valid", kind, name), "utf8"));
}

export function fixtures(kind) {
  const dir = join(FIXTURES, "valid", kind);
  return readdirSync(dir).map((n) => [n, JSON.parse(readFileSync(join(dir, n), "utf8"))]);
}

export function clone(x) {
  return structuredClone(x);
}

/** The real v1 schema of a kind. */
export function realSchema(kind) {
  return JSON.parse(readFileSync(join(HERE, "..", "schemas", kind, "v1.json"), "utf8"));
}
