#!/usr/bin/env bash
# Reserve a unique development tag while GitHub can still identify the checked revision.
set -euo pipefail

tag=${1:?Specify the new release tag.}
[[ ${GITHUB_REF_NAME:?} == development && $tag =~ ^development-zip-[a-z]+-[0-9]+-[0-9]+$ ]]
repo=${GITHUB_REPOSITORY:?}
sha=${GITHUB_SHA:?}
# A progress commit can advance development after this run starts. Accept only
# changes to the documentation before reserving the tag on the current head.
for attempt in 1 2 3; do
    head=$(gh api "repos/$repo/branches/development" --jq .commit.sha)
    if [[ $sha != "$head" ]]; then
        comparison=$(gh api "repos/$repo/compare/$sha...$head")
        jq -e '.status == "ahead" and (.files|length)<300 and
            (.files | all(.filename == "README.md" or .filename == "BETTER_AGENTS.md" or
                          (.filename | startswith("docs/"))))' <<< "$comparison" >/dev/null || {
            echo "Development code has changed. Start a packaging run at the current revision." >&2
            exit 1
        }
    fi
    if existing=$(gh api "repos/$repo/git/ref/tags/$tag" --jq .object.sha 2>/dev/null); then
        [[ $existing == "$head" || $existing == "$sha" ]] && exit 0
        echo "The existing tag refers to another commit." >&2
        exit 1
    fi
    if gh api -X POST "repos/$repo/git/refs" -f ref="refs/tags/$tag" -f sha="$head" >/dev/null; then
        echo "Reserved $tag at $head. Packaging source: $sha."
        exit 0
    fi
    sleep $((attempt * 2))
done
echo "GitHub could not create the release tag. The disk was not downloaded again." >&2
exit 1
