#!/bin/sh
# Build a release archive for this machine. Copyright (c) 2026 THOX.ai LLC.
#
#   tools/package.sh [OUTDIR]     default ./dist
#
# Writes emeraldstrata-VERSION-PLATFORM.tar.gz: the command, the license and
# notices it must travel with, and the user guide. BLOOD names the compiler.
set -eu
root=$(cd "$(dirname "$0")/.." && pwd)
blood=${BLOOD:-blood}
path=$(command -v "$blood") || { echo "package: '$blood' not found; see docs/QUICKSTART.md" >&2; exit 2; }
out=${1:-dist}
case "$out" in /*) ;; *) out=$PWD/$out ;; esac
case "$(uname -s)-$(uname -m)" in
  Linux-x86_64) platform=linux-x86_64 ;;
  Darwin-arm64) platform=macos-arm64 ;;
  *) echo "package: no release build for $(uname -s) $(uname -m)" >&2; exit 2 ;;
esac

# The compiler's own notices sit beside its real binary, not beside a symlink.
while [ -L "$path" ]; do
  link=$(readlink "$path")
  case "$link" in /*) path=$link ;; *) path=$(dirname "$path")/$link ;; esac
done
tool=$(cd "$(dirname "$path")" && pwd)
for f in LICENSE THIRD-PARTY-NOTICES.md UNICODE-LICENSE.txt; do
  [ -f "$tool/$f" ] || { echo "package: $tool/$f is missing; the archive must include it" >&2; exit 1; }
done

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT INT TERM
"$root/tools/gate.sh" build "$work/emeraldstrata"
version=$("$work/emeraldstrata" version | awk '{print $2}')
name=emeraldstrata-$version-$platform
mkdir -p "$out" "$work/$name/licenses/blood"
mv "$work/emeraldstrata" "$work/$name/"
cp "$root/LICENSE.md" "$root/NOTICE.md" "$root/docs/USER_GUIDE.md" "$work/$name/"
for f in LICENSE THIRD-PARTY-NOTICES.md UNICODE-LICENSE.txt; do cp "$tool/$f" "$work/$name/licenses/blood/"; done
COPYFILE_DISABLE=1 tar -C "$work" -czf "$out/$name.tar.gz" "$name"
echo "package: $out/$name.tar.gz"
