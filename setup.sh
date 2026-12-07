#!/usr/bin/env bash
# Unpack the starter projects (pantry, arcade, ledger) from their git bundles into projects/<name>/.
# Each bundle holds the projects' history up to the task sets' tags (set-<SET>), nothing later.
set -euo pipefail
cd "$(dirname "$0")"
for b in projects/*.bundle; do
  p="projects/$(basename "$b" .bundle)"
  if [ -d "$p/.git" ]; then echo "$p: exists, fetching tags"; git -C "$p" fetch -q "../$(basename "$b")" 'refs/tags/*:refs/tags/*'; continue; fi
  git init -q "$p"
  git -C "$p" fetch -q "../$(basename "$b")" 'refs/tags/*:refs/tags/*'
  latest=$(git -C "$p" tag -l 'set-*' --sort=-creatordate | head -1)
  git -C "$p" checkout -q "$latest"
  echo "$p: $(git -C "$p" tag -l 'set-*' | tr '\n' ' ')(checked out $latest)"
done
