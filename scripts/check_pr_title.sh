#!/usr/bin/env bash
# PR title gate: "<type>(AIMTTS-123): summary" or "<type>: summary [skip-jira]".
set -euo pipefail

title="${PR_TITLE:-${1:-}}"

if [[ -z "$title" ]]; then
  echo "ERROR: PR title is empty." >&2
  exit 1
fi

if [[ "$title" == *"[skip-jira]"* ]]; then
  echo "SKIP: [skip-jira] present in title."
  exit 0
fi

if [[ ! "$title" =~ ^(feat|fix|refactor|docs|chore|test|perf|build|ci)(\(.+\))?:\ .+ ]]; then
  echo "ERROR: PR title must start with <type>: or <type>(scope):" >&2
  echo "  allowed types: feat|fix|refactor|docs|chore|test|perf|build|ci" >&2
  echo "  got: $title" >&2
  exit 1
fi

if [[ ! "$title" =~ AIMTTS-[0-9]+ ]]; then
  echo "ERROR: PR title must contain a Jira key, e.g. AIMTTS-123." >&2
  echo "  use [skip-jira] only for chores that have no Jira ticket." >&2
  exit 1
fi

echo "OK: $title"
