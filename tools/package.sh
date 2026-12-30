#!/bin/sh
# Build a release archive for this machine. Copyright (c) 2026 THOX.ai LLC.
#
#   tools/package.sh [OUTDIR]     default ./dist
#
# Writes emeraldstrata-VERSION-PLATFORM.tar.gz: the command, the license and
# notices it must travel with, and the user guide. BLOOD names the compiler.
#
# On a Mac, a public release is signed and notarized. Name the certificate and
# the notarytool keychain profile; without them the build is for this Mac only:
#   SIGN_ID="Developer ID Application: ..." NOTARY_PROFILE=name tools/package.sh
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
if [ "$platform" = macos-arm64 ] && [ -n "${SIGN_ID:-}" ]; then
  codesign --force --options runtime --timestamp --identifier ai.thox.emeraldstrata --sign "$SIGN_ID" "$work/emeraldstrata"
  codesign --verify --strict "$work/emeraldstrata"
  if [ -n "${NOTARY_PROFILE:-}" ]; then
    # Apple keeps the ticket for a bare command online; it cannot be stapled.
    ditto -c -k "$work/emeraldstrata" "$work/notary.zip"
    xcrun notarytool submit "$work/notary.zip" --keychain-profile "$NOTARY_PROFILE" --wait | tee "$work/notary.txt"
    grep -q 'status: Accepted' "$work/notary.txt" || { echo "package: Apple did not accept the build" >&2; exit 1; }
  fi
fi
version=$("$work/emeraldstrata" version | awk '{print $2}')
name=emeraldstrata-$version-$platform
mkdir -p "$out" "$work/$name/licenses/blood"
mv "$work/emeraldstrata" "$work/$name/"
cp "$root/LICENSE.md" "$root/NOTICE.md" "$root/docs/USER_GUIDE.md" "$work/$name/"
for f in LICENSE THIRD-PARTY-NOTICES.md UNICODE-LICENSE.txt; do cp "$tool/$f" "$work/$name/licenses/blood/"; done
COPYFILE_DISABLE=1 tar -C "$work" -czf "$out/$name.tar.gz" "$name"
echo "package: $out/$name.tar.gz"
