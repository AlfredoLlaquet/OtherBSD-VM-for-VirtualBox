#!/usr/bin/env bash
# This intermediate archive lasts seven days. Only collection/package.sh makes release downloads.
set -euo pipefail
work=$1
edition=$2
mkdir "$work/archive"
cd "$work"
disk="$edition-amd64.vdi"
sha256sum "$disk" > archive/VDI.sha256
7z a -bd -t7z -mx=2 -mmt=2 -v1800m "archive/$edition-amd64.7z" "$disk" >/dev/null
cd archive
7z t -bd "$edition-amd64.7z.001" >/dev/null
sha256sum "$edition"-amd64.7z.* > SHA256SUMS
