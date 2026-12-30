#!/bin/sh
# Check, test and build the Emerald tree. Copyright (c) 2026 THOX.ai LLC.
#
#   tools/gate.sh                 blood check + every test
#   tools/gate.sh build [OUT]     check, then build the command (default ./emeraldstrata)
#
# The compiler reads .blood files, so this works on a copy of emerald/ with the
# files renamed; their contents are not changed. BLOOD names the compiler.
set -eu
root=$(cd "$(dirname "$0")/.." && pwd)
blood=${BLOOD:-blood}
command -v "$blood" >/dev/null 2>&1 || { echo "gate: '$blood' not found; see docs/QUICKSTART.md" >&2; exit 2; }
case "${1:-test}" in test|build) ;; *) echo "usage: tools/gate.sh [test | build [OUT]]" >&2; exit 2 ;; esac
out=${2:-emeraldstrata}
case "$out" in /*) ;; *) out=$PWD/$out ;; esac

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT INT TERM
cp -R "$root/emerald/." "$work/"
find "$work" -name '*.emerald' | while IFS= read -r f; do mv "$f" "${f%.emerald}.blood"; done
cd "$work"
"$blood" pkg fetch
"$blood" check
if [ "${1:-test}" = build ]; then
  "$blood" build emeraldstrata.main -o "$out"
else
  BLOOD_NO_VERDICT_CACHE=1 "$blood" test
fi
