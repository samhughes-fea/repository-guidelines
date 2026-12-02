import { readdirSync, statSync, existsSync, readFileSync } from "node:fs";
import { join, relative, sep } from "node:path";

const SKIP = new Set([".git", "node_modules", "__pycache__", ".pytest_cache"]);

/** Every file under dir (recursive), as paths relative to root, POSIX-style. */
export function listFiles(root, dir = ".") {
  const start = join(root, dir);
  if (!existsSync(start)) return [];
  const out = [];
  const visit = (abs) => {
    for (const name of readdirSync(abs)) {
      if (SKIP.has(name)) continue;
      const p = join(abs, name);
      if (statSync(p).isDirectory()) visit(p);
      else out.push(relative(root, p).split(sep).join("/"));
    }
  };
  if (statSync(start).isDirectory()) visit(start);
  else out.push(relative(root, start).split(sep).join("/"));
  return out.sort();
}

export function readText(root, rel) {
  return readFileSync(join(root, rel), "utf8");
}

export function readJson(root, rel) {
  return JSON.parse(readText(root, rel));
}

export function exists(root, rel) {
  return existsSync(join(root, rel));
}

/** Subdirectories of dir, by name. */
export function subdirs(root, dir) {
  const abs = join(root, dir);
  if (!existsSync(abs)) return [];
  return readdirSync(abs).filter((n) => !SKIP.has(n) && statSync(join(abs, n)).isDirectory()).sort();
}
