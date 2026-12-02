#!/usr/bin/env node
// The iteration 1 go/no-go (success criteria 5 and 6), checked against the
// recorded bundles in this folder, plus the link from each finding to the
// bundle it was filed from. Run from anywhere:
//   node conventions/documentation/worked-example/bundles/go-no-go.mjs
// Exits 1 with one line per failure.
import { createHash } from "node:crypto";
import { readFileSync, readdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const load = (name) => JSON.parse(readFileSync(join(here, name), "utf8"));
const hash = (bundle) => `sha256:${createHash("sha256").update(JSON.stringify(bundle)).digest("hex")}`;
const fail = [];

const before = load("before.src-ledger.json");
const renamed = load("after-01-rename-utils-to-money.src-ledger.json");
const split = load("after-02-split-misc.src-ledger.json");

// Criterion 5: renaming the opaque file shrinks the bundle.
if (!(renamed.budget_used < before.budget_used)) {
  fail.push(`criterion 5: the rename did not shrink budget_used (${before.budget_used} -> ${renamed.budget_used})`);
}
const source = (b, id) => b.symbols.find((s) => s.id === id)?.summary_source;
if (source(before, "ledger.utils") === "name_only") fail.push("criterion 5: ledger.utils was already name_only before the rename");
if (source(renamed, "ledger.money") !== "name_only") fail.push(`criterion 5: ledger.money is ${source(renamed, "ledger.money")}, not name_only`);

// Criterion 6: moving the flat bucket's modules upgrades inferred to name_only.
const child = (b, path) => b.layout?.children.find((c) => c.path === path)?.summary_source;
if (child(before, "src/ledger/misc") !== "inferred") fail.push(`criterion 6: src/ledger/misc was ${child(before, "src/ledger/misc")} before the move, not inferred`);
for (const path of ["src/ledger/rates", "src/ledger/statements"]) {
  if (child(split, path) !== "name_only") fail.push(`criterion 6: ${path} is ${child(split, path)} after the move, not name_only`);
}

// Every finding's context_acquired names a recorded bundle by its hash.
const hashes = new Map(readdirSync(here).filter((f) => f.endsWith(".json")).map((f) => [hash(load(f)), f]));
const findings = join(here, "..", "findings");
for (const f of readdirSync(findings).filter((x) => x.endsWith(".json")).sort()) {
  const finding = JSON.parse(readFileSync(join(findings, f), "utf8"));
  const h = finding.context_acquired?.bundle_hash;
  const bundle = hashes.get(h);
  if (!bundle) fail.push(`${f}: context_acquired.bundle_hash ${h} matches no recorded bundle`);
  else if (load(bundle).budget_used !== finding.context_acquired.tokens) fail.push(`${f}: tokens ${finding.context_acquired.tokens}, but ${bundle} used ${load(bundle).budget_used}`);
}

if (fail.length) {
  for (const line of fail) console.error(line);
  process.exit(1);
}
console.log(`go: rename ${before.budget_used} -> ${renamed.budget_used} tokens; misc inferred -> rates, statements name_only; findings match their bundles`);
