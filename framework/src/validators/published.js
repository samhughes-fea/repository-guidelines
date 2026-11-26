// Rule 1 against git history: a schema file that exists at a published ref
// (a contracts-v* tag) may only change additively, and may not be deleted.

import { execFileSync } from "node:child_process";
import { readFileSync, existsSync } from "node:fs";
import { join } from "node:path";
import { checkCompat } from "./compat.js";

function git(root, args) {
  return execFileSync("git", args, { cwd: root, encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] });
}

/** Latest contracts-v* tag, by version order, or null. */
export function latestContractsTag(root) {
  try {
    const tags = git(root, ["tag", "--list", "contracts-v*", "--sort=-v:refname"]).split("\n").filter(Boolean);
    return tags[0] ?? null;
  } catch {
    return null;
  }
}

/**
 * Compare every schema under <schemasPath> at <ref> with the working tree.
 * schemasPath is relative to the repository root, e.g. "framework/schemas".
 * @returns {{ref: string, problems: string[], compared: number}}
 */
export function checkPublished(root, ref, schemasPath = "framework/schemas") {
  const problems = [];
  let files;
  try {
    files = git(root, ["ls-tree", "-r", "--name-only", ref, "--", schemasPath]).split("\n").filter((f) => /\/v\d+\.json$/.test(f));
  } catch {
    return { ref, problems: [`cannot read ${schemasPath} at ${ref}`], compared: 0 };
  }
  for (const f of files) {
    const old = JSON.parse(git(root, ["show", `${ref}:${f}`]));
    const here = join(root, f);
    if (!existsSync(here)) {
      problems.push(`${f}: published at ${ref} and deleted; keep it through its deprecation window`);
      continue;
    }
    const { breaking } = checkCompat(old, JSON.parse(readFileSync(here, "utf8")));
    for (const b of breaking) problems.push(`${f}: ${b}`);
  }
  return { ref, problems, compared: files.length };
}
