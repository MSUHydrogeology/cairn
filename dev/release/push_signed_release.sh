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
# - With --sign-only, creates or verifies a local signed tag and reports
#   its object ID without pushing. Uses the worktree's RELEASE_EMAIL
#   setting, or prompts for this signing if the setting is absent.
# - Before either push, requires an existing signed annotated tag with
#   the requested name and commit. Rejects malformed or placeholder emails.
#   Pushes only that master commit and verified tag object, without force.
# - Stops on failure. Rerunning with the same inputs can resume a partial
#   push or reuse a verified local tag.

set -euo pipefail

stop() { printf '%s\n' "$*" >&2; exit 1; }
usage() {
    printf '%s\n' 'Run from the Cairn root.' \
        'Step 7 (local only)  bash dev/release/push_signed_release.sh --sign-only vMAJOR.MINOR.PATCH FULL_GATE_COMMIT' \
        'Step 9 (after ZIP)   bash dev/release/push_signed_release.sh vMAJOR.MINOR.PATCH FULL_GATE_COMMIT'
}
git() { command git --no-replace-objects "$@"; }

if [[ $# == 1 && $1 == --help ]]; then
    usage
    exit 0
fi
sign_only=false
if [[ ${1:-} == --sign-only ]]; then
    sign_only=true
    shift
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

valid_email() {
    local pattern='^[^<>[:space:]@]+@[[:alnum:]-]+(\.[[:alnum:]-]+)+$'
    [[ $1 =~ $pattern ]] || return 1
    case "$(printf '%s' "${1##*@}" | tr '[:upper:]' '[:lower:]')" in
        example.com|example.net|example.org|*.example|*.invalid|*.localhost|*.test) return 1 ;;
    esac
}

sign_release_tag() {
    local email
    git config --get user.signingKey >/dev/null || stop 'Configure your Git release signing key first.'
    email=$(python -IB -c '
import sys
from pathlib import Path
sys.path.insert(0, "dev/tools")
import session
try:
    print(session.project_setting_variables(Path.cwd()).get("CAIRN_SETTING_RELEASE_EMAIL", ""))
except session.LifecycleError as error:
    sys.exit(str(error))
') || stop 'Cannot read RELEASE_EMAIL. Check the Cairn environment before signing.'
    if [[ -z "$email" ]]; then
        IFS= read -r -p 'RELEASE_EMAIL is unset. GitHub-verified email for this tag: ' email ||
            stop 'No email supplied. Signing cancelled.'
    fi
    valid_email "$email" || stop 'Use a valid GitHub-verified email. Check RELEASE_EMAIL in the worktree setup.'
    if [[ -z "${SSH_ASKPASS:-}" && -x /opt/homebrew/bin/ssh-askpass ]]; then
        export SSH_ASKPASS=/opt/homebrew/bin/ssh-askpass
        export SSH_ASKPASS_REQUIRE=force
    fi
    GIT_COMMITTER_EMAIL="$email" git -c gpg.format=ssh -c gpg.ssh.program=ssh-keygen \
        tag -s "$tag" "$commit^{commit}" -m "Cairn $tag"
}

check_origin
if ! git show-ref --verify --quiet "$tag_ref"; then
    [[ "$sign_only" == true ]] || stop 'The signed tag is missing. Stop and check the Step 8 ZIP record before pushing.'
    sign_release_tag
fi
verify_release_tag
identity=$(git cat-file tag "$tag_object" | sed -n '4p')
tagger_pattern='<([^<>]+)>[[:space:]]-?[0-9]+[[:space:]][+-][0-9]{4}$'
[[ "$identity" =~ $tagger_pattern ]] && valid_email "${BASH_REMATCH[1]}" ||
    stop 'The signed tag has an invalid or placeholder email. Check the existing tag before retrying.'

if [[ "$sign_only" == true ]]; then
    printf 'Verified local %s (tag object %s) at %s. Nothing pushed.\n' "$tag" "$tag_object" "$commit"
    exit 0
fi
push_ref "$commit^{commit}" refs/heads/master
push_ref "$tag_object^{tag}" "$tag_ref"
printf 'Pushed master and verified signed tag %s at %s.\n' "$tag" "$commit"
