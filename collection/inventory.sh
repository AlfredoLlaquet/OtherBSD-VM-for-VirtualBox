#!/usr/bin/env bash
# Read the installed package database and native applications from a copy of the UFS partition.
set -euo pipefail

edition=${1:?Specify the edition.}
disk=$(realpath -e -- "${2:?Specify the unbooted disk.}")
evidence=$(realpath -e -- "${3:?Specify the directory containing the test results.}")
report="$evidence/PACKAGES.txt"
test -s "$report"
if grep -q '^Installed software reported by ' "$report"; then
    # The running system already supplied its package names and exact versions.
    exit 0
fi
case "$edition" in
    dragonfly) exit 0 ;; # Its HAMMER2 filesystem cannot be read with the UFS tools below.
    nextbsd|gershwin|midnightbsd|redbsd) ;;
    *) echo "Unknown edition: $edition" >&2; exit 1 ;;
esac
for tool in mmls fls icat; do
    command -v "$tool" >/dev/null
done
work=$(mktemp -d "${RUNNER_TEMP:-/tmp}/ufs-inventory.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
# The raw copy is sparse. The original VDI is never opened for writing or mounted.
qemu-img convert -f vdi -O raw -S 4096 "$disk" "$work/disk.raw"
python3 "$(dirname "$0")/../scripts/read_ufs_inventory.py" "$work/disk.raw" "$report" "$edition"
