#!/bin/bash
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
#
# Maintainer only. Use a reviewed copy of this script from the Cairn
# repository root. Confirm the release checks, push targets and release
# commit's signer roster. Supply the chosen tag and full gate commit.
#
# Promises:
# - Requires an interactive terminal, a local master ref at the supplied
#   full commit, and the official Cairn push destination. Selects the push
#   objects and signer roster from the supplied commit and tag arguments.
# - Refuses malformed or placeholder tagger emails before either push.
# - Pushes only the named master commit, then creates or reuses a signed
#   annotated tag for that commit. Verifies its signature and signed name
#   before pushing only that tag object. Never forces a ref update.
# - Stops on failure. Rerunning with the same inputs can resume a partial
#   push or reuse a verified local tag.

set -euo pipefail

stop() { printf '%s\n' "$*" >&2; exit 1; }
usage() { printf '%s\n' 'Usage (from the Cairn root): bash /path/to/reviewed/push_signed_release.sh vMAJOR.MINOR.PATCH FULL_GATE_COMMIT'; }
git() { command git --no-replace-objects "$@"; }

if [[ $# == 1 && $1 == --help ]]; then
    usage
    exit 0
fi
if [[ $# != 2 ]]; then
    usage >&2
    exit 2
fi
tag=$1
commit=$2
tag_ref="refs/tags/$tag"
[[ "$tag" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || stop 'Give a release tag such as v0.11.0.'
[[ "$commit" =~ ^[0-9a-f]{40}$ ]] || stop 'Give the full lowercase commit ID from the release checks.'
[[ -t 0 ]] || stop 'Run this release command in your terminal.'

root=$(git rev-parse --show-toplevel)
[[ "$root" == "$(pwd -P)" ]] || stop 'Run from the Cairn checkout root.'
[[ "$(git rev-parse --verify 'refs/heads/master^{commit}')" == "$commit" ]] ||
    stop 'Local master differs from the verified release commit.'
roster=$(mktemp "${TMPDIR:-/tmp}/cairn-release-signers.XXXXXX")
trap 'rm -f -- "$roster"' EXIT
git cat-file blob "$commit:dev/.cairn/allowed_signers" > "$roster"
[[ -s "$roster" ]] || stop 'The release commit has no SSH verification roster.'

check_origin() {
    local url
    # Preserve the final newline so an additional empty URL is visible.
    url=$(git remote get-url --push --all origin && printf '.') ||
        stop 'Cannot read the origin push destination.'
    case "${url%$'
.'}" in
        https://github.com/MSUHydrogeology/cairn|https://github.com/MSUHydrogeology/cairn.git|\
        git@github.com:MSUHydrogeology/cairn.git|ssh://git@github.com/MSUHydrogeology/cairn.git) ;;
        *) stop 'Origin must have exactly one push URL for MSUHydrogeology/cairn on GitHub.' ;;
    esac
}

push_ref() {
    check_origin
    git -c push.followTags=false push --recurse-submodules=no origin "$1:$2"
}

verify_release_tag() {
    local header
    tag_object=$(git rev-parse --verify "$tag_ref")
    [[ "$(git cat-file -t "$tag_object")" == tag ]] || stop 'The local release tag is not annotated.'
    header=$(git cat-file tag "$tag_object" | sed -n '1,3p')
    [[ "$header" == "$(printf 'object %s\ntype commit\ntag %s' "$commit" "$tag")" ]] ||
        stop 'The local tag has a different signed name or commit.'
    git -c gpg.format=ssh -c gpg.ssh.program=ssh-keygen -c gpg.minTrustLevel=fully \
        -c gpg.ssh.allowedSignersFile="$roster" verify-tag "$tag_object^{tag}"
}

tag_object=
check_origin
if git show-ref --verify --quiet "$tag_ref"; then
    verify_release_tag
    identity=$(git cat-file tag "$tag_object^{tag}" | sed -n '4p')
    email_error='The signed tag has a placeholder email. Check the existing tag before retrying.'
else
    git config --get user.signingKey >/dev/null || stop 'Configure your Git release signing key first.'
    identity=$(git var GIT_COMMITTER_IDENT)
    email_error='Git would sign the tag with a placeholder email. Use your GitHub-verified committer email.'
fi
email_pattern='<([^<>[:space:]@]+@[[:alnum:]-]+(\.[[:alnum:]-]+)+)>[[:space:]]-?[0-9]+[[:space:]][+-][0-9]{4}$'
[[ "$identity" =~ $email_pattern ]] || stop "$email_error"
tagger_email=${BASH_REMATCH[1]}
case "$(printf '%s' "${tagger_email##*@}" | tr '[:upper:]' '[:lower:]')" in
    example.com|example.net|example.org|*.example|*.invalid|*.localhost|*.test) stop "$email_error" ;;
esac

push_ref "$commit^{commit}" refs/heads/master

if [[ -z "$tag_object" ]]; then
    if [[ -z "${SSH_ASKPASS:-}" && -x /opt/homebrew/bin/ssh-askpass ]]; then
        export SSH_ASKPASS=/opt/homebrew/bin/ssh-askpass
        export SSH_ASKPASS_REQUIRE=force
    fi
    GIT_COMMITTER_EMAIL="$tagger_email" git -c gpg.format=ssh -c gpg.ssh.program=ssh-keygen \
        tag -s "$tag" "$commit^{commit}" -m "Cairn $tag"
    verify_release_tag
fi

push_ref "$tag_object^{tag}" "$tag_ref"
printf 'Pushed master and verified signed tag %s at %s.\n' "$tag" "$commit"
