#!/usr/bin/env bash
# Publish only the files whose names, lengths and digests were checked here.
set -euo pipefail

edition=${1:?Specify the edition.}
output=$(realpath -e -- "${2:?Specify the release directory.}")
tag=${3:?Specify a new release tag.}
root=$(cd "$(dirname "$0")/.." && pwd)
export GH_REPO=${GITHUB_REPOSITORY:?}
target=${RELEASE_TARGET:-${GITHUB_SHA:?}}
branch=${GITHUB_REF_NAME:?}
[[ $branch == development || $branch == main ]]
name=$(jq -er --arg key "$edition" '.[$key].name' "$root/collection/editions.json")
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$output"
sha256sum -c SHA256SUMS-downloads.txt
shopt -s nullglob
archives=(*.zip)
[[ ${#archives[@]} == 1 ]]
archive=${archives[0]}
parts=("${archive%.zip}".z[0-9][0-9])
files=("${parts[@]}" "$archive" SHA256SUMS-downloads.txt START-HERE.txt IMAGE-INFO.txt verification.txt PACKAGES.txt desktop.png)
for extra in before-login.png terminal.png 4096-MB.txt; do
    if [[ -s $extra ]]; then files+=("$extra"); fi
done
for file in "${files[@]}"; do
    [[ -s $file && -f $file && ! -L $file ]]
    printf '%s\t%s\tsha256:%s\n' "$file" "$(stat -c %s "$file")" "$(sha256sum "$file" | cut -d' ' -f1)"
done | LC_ALL=C sort > "$work/local.tsv"
{
    echo "## $name for VirtualBox"
    echo
    if (( ${#parts[@]} )); then
        echo 'Download these files into the same folder.'
        echo
        printf -- '- %s\n' "${parts[@]}" "$archive"
        echo
        echo "Open **$archive** with an archive manager that supports split ZIP files. Choose **Extract** once."
    else
        echo "Download **$archive** and extract its contents."
    fi
    echo
    echo 'Open **START-HERE.txt** in the extracted folder for the VirtualBox settings and sign-in instructions. The operating system is already installed on the accompanying virtual disk.'
    echo
    echo "[Read the setup guide](https://github.com/$GH_REPO/blob/$branch/README.md) · [See the packaging run](https://github.com/$GH_REPO/actions/runs/$GITHUB_RUN_ID)"
} > "$work/notes.md"
prerelease=()
if [[ $branch == development ]]; then prerelease=(--prerelease); fi
# Use a unique tag. A retry can recover a draft or confirm an identical release.
if ! gh release view "$tag" --json isDraft --jq .isDraft > "$work/draft" 2>/dev/null; then
    gh release create "$tag" --draft "${prerelease[@]}" --target "$target" --latest=false \
       --title "$name for VirtualBox" --notes-file "$work/notes.md"
    echo true > "$work/draft"
fi
if [[ $(cat "$work/draft") == true ]]; then
    gh release upload "$tag" "${files[@]}" --clobber
fi
id=$(gh release view "$tag" --json apiUrl --jq '.apiUrl | split("/") | last')
gh api --paginate "repos/$GH_REPO/releases/$id/assets" --jq '.[] | [.name,.size,.digest] | @tsv' \
   | LC_ALL=C sort > "$work/github.tsv"
diff -u "$work/local.tsv" "$work/github.tsv"
if [[ $(cat "$work/draft") == true ]]; then
    gh release edit "$tag" --draft=false "${prerelease[@]}" --latest=false --notes-file "$work/notes.md"
fi
gh release view "$tag" --json url,isDraft,isPrerelease,assets --jq '{url,isDraft,isPrerelease,files:[.assets[].name]}'

# Repackaging has a separate audit against the earlier, independently tested disk.
if [[ -z ${CHECK_RUN:-} ]]; then
    python3 "$root/collection/audit.py" "$GITHUB_REPOSITORY" "$tag" "$output/IMAGE-INFO.txt"
fi
