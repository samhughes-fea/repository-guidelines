#!/usr/bin/env bash
# Re-record the bundles in this folder. Run from the repository root:
#   conventions/documentation/worked-example/bundles/record.sh
# Each fix in ../fixes/ is applied on its own to a fresh copy of the example
# (no git history, so the bundles are deterministic), and graphify is run on
# the same scopes before and after.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
example=$(dirname "$here")
graph=${GRAPH_CLI:-machinery/graph/bin/cli.js}
budget=4000

snapshot() { # <tree> <scope> <depth> <out>
  node "$graph" graphify "$1" "$2" --depth "$3" --max-tokens "$budget" > "$4"
}

fresh() {
  local d
  d=$(mktemp -d)
  cp -r "$example/src" "$example/tests" "$example/docs" "$d/"
  find "$d" -name __pycache__ -prune -exec rm -rf {} +
  echo "$d"
}

base=$(fresh)
snapshot "$base" src/ledger 2 "$here/before.src-ledger.json"
snapshot "$base" src/ledger/reconcile.py 1 "$here/before.reconcile.json"
snapshot "$base" src/ledger/export.py 1 "$here/before.export.json"

for patch in "$example"/fixes/*.patch; do
  name=$(basename "$patch" .patch)
  tree=$(fresh)
  git -C "$tree" init -q
  git -C "$tree" apply "$patch"
  rm -rf "$tree/.git"
  (cd "$tree" && python3 -m pytest -q -p no:cacheprovider -o pythonpath=src tests > /dev/null) || { echo "tests fail after $name" >&2; exit 1; }
  snapshot "$tree" src/ledger 2 "$here/after-$name.src-ledger.json"
done
echo "recorded $(ls "$here"/*.json | wc -l) bundles"
