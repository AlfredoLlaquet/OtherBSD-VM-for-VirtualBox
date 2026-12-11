#!/usr/bin/env bash
# Package the unbooted disk. Tests run on a different copy.
set -euo pipefail

edition=${1:?Specify the edition.}
disk=$(realpath -e -- "${2:?Specify the original disk.}")
proof=$(realpath -e -- "${3:?Specify the directory containing the test results.}")
output=$(realpath -m -- "${4:?Specify an empty directory for the release.}")
root=$(cd "$(dirname "$0")/.." && pwd)
name=$(basename "$disk" .vdi)
[[ $disk == *.vdi && $name =~ ^[A-Za-z0-9._-]+$ && $name != -* ]]
mkdir -p "$output"
if [[ -n $(ls -A "$output") ]]; then
    echo "Choose an empty release directory." >&2
    exit 1
fi
work=$(mktemp -d "${RUNNER_TEMP:-/tmp}/package.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
profile=$(jq -ce --arg key "$edition" '.[$key] // empty' "$root/collection/editions.json")

bash "$root/collection/inventory.sh" "$edition" "$disk" "$proof"
for file in PACKAGES.txt verification.txt desktop.png; do
    test -s "$proof/$file"
    cp "$proof/$file" "$output/"
done
for file in before-login.png terminal.png 4096-MB.txt; do
    if [[ -s $proof/$file ]]; then cp "$proof/$file" "$output/"; fi
done
cd "$work"
python3 "$root/collection/guide.py" "$edition" "$name.vdi" > START-HERE.txt
cp "$root/LICENSE" "$root/THIRD-PARTY-NOTICES.txt" .
original=$(sha256sum "$disk" | cut -d' ' -f1)
if [[ -f $proof/disk.json ]]; then
    jq -e --arg sha "$original" --arg name "$name.vdi" --argjson settings "$profile" \
        '.sha256 == $sha and .filename == $name and .settings == $settings' "$proof/disk.json" > /dev/null
fi
# This earlier test opened Terminal after a cold start on this exact Gershwin VDI.
# Keep the separate save/resume report intact. A replacement disk cannot inherit the picture.
if [[ $edition == gershwin && ! -e $output/terminal.png &&
      $original == c9a0485b129c0d14f672050f24103cdd574cb1d32a80d8a8bf906fce6d9cad43 ]]; then
    picture="$root/docs/screenshots/gershwin-terminal.png"
    printf '%s  %s\n' 1da184d94e585dfdbdfedb81feff0524e39677046eeb4a8271d1c669e51fdb29 "$picture" | sha256sum --check
    cp "$picture" "$output/terminal.png"
    cat >> "$output/verification.txt" <<'EVIDENCE'

The separate terminal.png shows this same disk after a cold start. In that earlier
test, double-clicking Terminal in the Dock opened the shell, which printed WORKDESK.
The screenshot does not establish that the keyboard or mouse worked after a resume.
Earlier VirtualBox test: https://github.com/AlfredoLlaquet/OtherBSD-VM-for-VirtualBox/actions/runs/48845955973/job/150198403384
EVIDENCE
fi
printf '%s  %s.vdi\n' "$original" "$name" > SHA256SUMS
capacity=$(qemu-img info -f vdi --output=json "$disk" | jq -er '."virtual-size"')
{
    jq -r '.name, "VirtualBox profile: " + .os + " (64-bit)",
        "Base memory in MB: " + (.memory|tostring), "Processors: " + (.processors|tostring),
        "Firmware: " + (if .efi then "UEFI" else "BIOS" end),
        "Graphics controller: " + .graphics, "Video memory in MB: " + (.video|tostring)' <<< "$profile"
    echo "The disk uses SATA port 0. The network adapter uses NAT. Turn off 3D acceleration."
    echo "Disk filename: $name.vdi"
    echo "Size of the extracted file in bytes: $(stat -c %s "$disk")"
    echo "Virtual disk capacity in bytes: $capacity"
    echo "SHA-256 of the disk before its first start: $original"
    if [[ -n ${SOURCE_RELEASE:-} ]]; then echo "Original release: $SOURCE_RELEASE"; fi
    if [[ -n ${GITHUB_REPOSITORY:-} ]]; then
        echo "Source: https://github.com/$GITHUB_REPOSITORY/tree/$GITHUB_SHA"
        echo "Packaging run: https://github.com/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID"
    fi
    echo "Read verification.txt on the release page for the results of the desktop test."
} > IMAGE-INFO.txt
cp IMAGE-INFO.txt START-HERE.txt "$output/"
extras=(START-HERE.txt SHA256SUMS IMAGE-INFO.txt LICENSE THIRD-PARTY-NOTICES.txt)
# Keep single-file ZIPs ordinary. Only split an archive that exceeds the
# per-file size available on GitHub. Info-ZIP automatically uses ZIP64.
zip -q -5 -j complete.zip "$disk" "${extras[@]}"
if (( $(stat -c %s complete.zip) >= 2147483648 )); then
    # When a compressed entry exceeds 4 GiB, converting a complete ZIP to
    # split volumes with Info-ZIP can leave inconsistent ZIP64 headers.
    rm complete.zip
    java -cp /usr/share/java/commons-compress.jar "$root/collection/MakeSplitZip.java" \
        "$output/$name.zip" 2146435072 5 "$disk" "${extras[@]}"
else
    mv complete.zip "$output/$name.zip"
fi
archive="$output/$name.zip"
7z t -bd "$archive" | tee "$work/integrity-check.txt"
if grep -Eiq '^(warnings:|headers error|archives with warnings:)' "$work/integrity-check.txt"; then
    echo "The archive reader reported a warning. The ZIP cannot be published." >&2
    exit 1
fi
for file in "${extras[@]}"; do
    7z x -so "$archive" "$file" | cmp "$file" -
done
extracted=$(7z x -so "$archive" "$name.vdi" | sha256sum | cut -d' ' -f1)
if [[ $original != "$extracted" ]]; then
    echo "The extracted disk differs from the original." >&2
    exit 1
fi
printf 'Original SHA-256: %s\nExtracted SHA-256: %s\n' "$original" "$extracted"
{
    echo
    echo "The ZIP archive passed the integrity test. All five accompanying files matched."
    echo "SHA-256 of the original disk: $original"
    echo "SHA-256 after extraction:    $extracted"
    if [[ -n ${CHECK_RUN:-} ]]; then
        echo "VirtualBox test: https://github.com/$GITHUB_REPOSITORY/actions/runs/$CHECK_RUN"
    fi
} >> "$output/verification.txt"
cd "$output"
shopt -s nullglob
parts=("$name".z[0-9][0-9] "$name.zip")
for part in "${parts[@]}"; do
    (( $(stat -c %s "$part") < 2147483648 ))
done
sha256sum "${parts[@]}" > SHA256SUMS-downloads.txt
sha256sum -c SHA256SUMS-downloads.txt
ls -l
