#!/usr/bin/env bash
set -euo pipefail
edition=$1
source_run=$2
work=$3
cd "$work/archive"
sha256sum -c SHA256SUMS
parts=("$edition"-amd64.7z.*)
tag="development-$edition-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT"
files=("${parts[@]}" SHA256SUMS VDI.sha256 "$work/evidence/desktop.png" "$work/evidence/verification.txt")
notes="$work/notes.md"
{
  printf 'Download all %s numbered 7-Zip part(s) into one directory. Extract the first part to get the installed %s disk.\n\n' "${#parts[@]}" "$edition"
  printf '[VirtualBox setup and sign-in](https://github.com/%s/blob/development/README.md)\n\n' "$GITHUB_REPOSITORY"
  cat "$work/evidence/verification.txt"
  printf '\n[Build](https://github.com/%s/actions/runs/%s) · [VirtualBox check](https://github.com/%s/actions/runs/%s)\n' "$GITHUB_REPOSITORY" "$source_run" "$GITHUB_REPOSITORY" "$GITHUB_RUN_ID"
} > "$notes"
gh release create "$tag" --draft --prerelease --target "$GITHUB_SHA" --title "$edition desktop for VirtualBox" --notes-file "$notes" "${files[@]}"
rid=$(gh release view "$tag" --json databaseId --jq .databaseId)
gh api "repos/$GITHUB_REPOSITORY/releases/$rid/assets" --paginate --jq '.[] | [.name,.size,.digest] | @tsv' | sort > "$work/remote.tsv"
for part in "${files[@]}"; do
  printf '%s\t%s\tsha256:%s\n' "$(basename "$part")" "$(stat -c %s "$part")" "$(sha256sum "$part" | cut -d' ' -f1)"
done | sort > "$work/local.tsv"
diff -u "$work/local.tsv" "$work/remote.tsv"
gh release edit "$tag" --draft=false --prerelease --latest=false
