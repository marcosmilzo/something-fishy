#!/bin/bash
# Question: can an e-mail address and a file be taken out of the whole history without changing anything else?
#
#   bash scripts/analysis/history_rewrite.sh DOMAIN FILE      # addresses at DOMAIN become "git config user.email"; FILE disappears from every version
#
# Works in a separate copy of what is on GitHub (data/backup/rewrite.git); this project and GitHub are not touched.
# Then compares old and new, commit by commit: the same number of commits, each with the same other files, dates, names and message.
set -e
cd "$(dirname "$0")/../.."
TOP=$PWD; NEW=$(git config user.email); W=$TOP/data/backup/rewrite.git; export DOMAIN=$1 FILE=$2 NEW FILTER_BRANCH_SQUELCH_WARNING=1
[ -n "$FILE" ] || { echo "DOMAIN and FILE are needed"; exit 1; }
case "$NEW" in *@users.noreply.github.com) ;; *) echo "user.email is not a GitHub noreply address, nothing done"; exit 1;; esac
rm -rf "$W"; git clone -q --bare --single-branch --branch main "$(git remote get-url origin)" "$W"; cd "$W"
list() { git rev-list --topo-order --reverse main | while read -r c; do
  echo "$(git show -s --format='%an|%ad|%cn|%cd|%B' "$c" | shasum | cut -c1-40) $(git ls-tree -r "$c" | grep -vF "	$FILE" | shasum | cut -c1-40)"; done; }
git rev-list --topo-order --reverse main > old_numbers; list > before
git filter-branch --index-filter 'git rm -q --cached --ignore-unmatch -- "$FILE"' --env-filter '
case "$GIT_AUTHOR_EMAIL" in *@"$DOMAIN") export GIT_AUTHOR_EMAIL="$NEW";; esac
case "$GIT_COMMITTER_EMAIL" in *@"$DOMAIN") export GIT_COMMITTER_EMAIL="$NEW";; esac' -- main > log 2>&1 || { tail -5 log; exit 1; }
git rev-list --topo-order --reverse main > new_numbers; list > after
cmp before after && echo "same: $(wc -l < after | tr -d ' ') commits, each with the same other files, dates, names and message"
echo "commits with an address at the domain: $(git log main --format='%ae%n%ce' | grep -c "@$DOMAIN" || true); versions with the file: $(git log main --format=%h -- "$FILE" | wc -l | tr -d ' ')"
echo "main $(tail -1 old_numbers | cut -c1-7) -> $(tail -1 new_numbers | cut -c1-7)"
