#!/usr/bin/env bash
# Install the SDD++ agent loop's GitHub files into .github/.
# They are kept here because they could not be written into .github/ directly.
# Existing files that differ are left alone and reported, never overwritten.
set -euo pipefail
root="$(git rev-parse --show-toplevel)"
src="$root/scripts/agent_loop/github"
cd "$src"
find . -type f | sort | while read -r f; do
  rel="${f#./}"
  dest="$root/.github/$rel"
  if [ -e "$dest" ] && ! cmp -s "$f" "$dest"; then
    echo "skipped  .github/$rel (exists and differs)"
    continue
  fi
  mkdir -p "$(dirname "$dest")"
  cp "$f" "$dest"
  echo "installed .github/$rel"
done
echo
echo "Next: read docs/self-healing-agent-loop.md, section 'Turn it on'."
