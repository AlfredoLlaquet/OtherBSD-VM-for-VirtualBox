#!/usr/bin/env bash
# Start an independent copy twice. The original disk will go into the release.
set -euo pipefail

edition=${1:?Specify the edition.}
disk=$(realpath -e -- "${2:?Specify the extracted VDI.}")
evidence=$(realpath -m -- "${3:?Specify a directory for the test results.}")
test -s "$disk"
case "$edition" in
  midnightbsd|nextbsd|gershwin|dragonfly|redbsd) ;;
  *) echo "Unknown edition: $edition" >&2; exit 1 ;;
esac
if [[ ${COLLECTION_HOST_READY:-0} != 1 ]]; then
  bash scripts/host.sh
fi
if ! VBoxManage --version 2>/dev/null | grep -q '^7\.2\.22r' || [[ ! -w /dev/vboxdrv ]]; then
  bash scripts/vbox-host.sh
fi

work=$(mktemp -d "${RUNNER_TEMP:-/tmp}/otherbsd.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
mkdir -p "$evidence"
ln -s -- "$evidence" "$work/evidence"
cp --reflink=auto --sparse=always -- "$disk" "$work/$edition-amd64.vdi"
chmod u+w "$work/$edition-amd64.vdi"
if ! /usr/bin/python3 -u scripts/verify.py "$edition" "$work" "$disk"; then
  if [[ $edition == dragonfly ]]; then
    /usr/bin/python3 -u scripts/dragonfly-diagnostics.py "$work"
  fi
  exit 1
fi

for name in desktop.png verification.txt PACKAGES.txt; do
  test -s "$evidence/$name"
done
case "$edition" in
  midnightbsd|dragonfly|redbsd) test -s "$evidence/terminal.png" ;;
esac
# Match the digest of the test copy before first boot to the untouched master.
grep -Fx "Original VDI SHA-256: $(sha256sum "$disk" | cut -d' ' -f1)" "$evidence/verification.txt"
