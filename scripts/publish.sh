#!/usr/bin/env bash
set -euo pipefail
edition=$1
source_run=$2
work=$3
export GH_REPO="$GITHUB_REPOSITORY"
cd "$work/archive"
sha256sum -c SHA256SUMS
parts=("$edition"-amd64.7z.*)
tag="development-$edition-$source_run"
case "$edition" in
    midnightbsd) title="MidnightBSD with Xfce" ;;
    nextbsd) title="NextBSD Desktop" ;;
    gershwin) title="NextBSD with Gershwin" ;;
    dragonfly) title="DragonFly BSD with Xfce" ;;
    redbsd) title="RedBSD desktop edition" ;;
esac
files=("${parts[@]}" SHA256SUMS VDI.sha256 "$work/evidence/desktop.png" "$work/evidence/verification.txt")
notes="$work/notes.md"
{
  printf 'Download all %s numbered 7-Zip part(s) into one directory. Extract the first part to get the installed %s disk.\n\n' "${#parts[@]}" "$edition"
  printf '[VirtualBox setup and sign-in](https://github.com/%s/blob/development/README.md)\n\n' "$GITHUB_REPOSITORY"
  cat "$work/evidence/verification.txt"
  printf '\n[Build](https://github.com/%s/actions/runs/%s) · [VirtualBox check](https://github.com/%s/actions/runs/%s)\n' "$GITHUB_REPOSITORY" "$source_run" "$GITHUB_REPOSITORY" "${EVIDENCE:-$GITHUB_RUN_ID}"
} > "$notes"
draft=$(gh release view "$tag" --json isDraft --jq .isDraft 2>/dev/null || true)
if [[ -z $draft ]]; then
  source_commit=$(gh api "repos/$GITHUB_REPOSITORY/actions/runs/$source_run" --jq .head_sha)
  gh release create "$tag" --draft --prerelease --target "$source_commit" --title "$title for VirtualBox" --notes-file "$notes"
fi
if [[ $draft != false ]]; then
  gh release upload "$tag" "${files[@]}" --clobber
fi
rid=$(gh release view "$tag" --json databaseId --jq .databaseId)
gh api "repos/$GITHUB_REPOSITORY/releases/$rid/assets" --paginate --jq '.[] | [.name,.size,.digest] | @tsv' | sort > "$work/remote.tsv"
if [[ $draft == false ]]; then
  files=("${parts[@]}" SHA256SUMS VDI.sha256)
fi
for part in "${files[@]}"; do
  printf '%s\t%s\tsha256:%s\n' "$(basename "$part")" "$(stat -c %s "$part")" "$(sha256sum "$part" | cut -d' ' -f1)"
done | sort > "$work/local.tsv"
if [[ $draft == false ]]; then
  comm -23 "$work/local.tsv" "$work/remote.tsv" > "$work/unmatched.tsv"
  test ! -s "$work/unmatched.tsv"
else
  diff -u "$work/local.tsv" "$work/remote.tsv"
  gh release edit "$tag" --draft=false --prerelease --latest=false --notes-file "$notes"
fi
