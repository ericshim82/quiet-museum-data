#!/bin/bash
# Puts the new index and the kept fingerprints on the release, then points manifest.json at the index. The old files are only
# moved aside once the new ones are up, so a broken upload never leaves the release without them.
set -e
up() { for t in 1 2 3; do gh release upload fp "$1" --clobber && return 0; sleep $((t * 20)); done; return 1; }
id() { gh api "repos/$GITHUB_REPOSITORY/releases/tags/fp" --jq ".assets[] | select(.name == \"$1\") | .id"; }
name() { gh api -X PATCH "repos/$GITHUB_REPOSITORY/releases/assets/$1" -f name="$2" --silent; }
up "$(ls index-*-"$N".qmfx)"
cp emb-all.npz emb-all-next.npz; up emb-all-next.npz
cur=$(id emb-all.npz); old=$(id emb-all-prev.npz); new=$(id emb-all-next.npz)
if [ -n "$cur" ]; then
  if [ -n "$old" ]; then gh release delete-asset fp emb-all-prev.npz -y; fi
  name "$cur" emb-all-prev.npz
fi
name "$new" emb-all.npz
git config user.name 'fingerprints bot'; git config user.email 'actions@users.noreply.github.com'
git add manifest.json; git commit -m "index: $N works"
for t in 1 2 3; do git pull --rebase -q && git push && break; [ $t = 3 ] && exit 1; sleep 10; done
for a in $(gh release view fp --json assets -q '.assets[].name' | grep '^index-' | sort | head -n -2); do gh release delete-asset fp "$a" -y; done
