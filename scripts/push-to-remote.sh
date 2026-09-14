#!/usr/bin/env bash
# One-command push to a git remote. Requires YOUR git credentials (token or SSH key).
# Usage: scripts/push-to-remote.sh git@github.com:you/your-repo.git
set -euo pipefail

REMOTE_URL="${1:-}"
if [[ -z "$REMOTE_URL" ]]; then
  echo "Usage: $0 <remote-url>"
  echo "  e.g. $0 https://github.com/you/usam.git"
  echo "  e.g. $0 git@github.com:you/usam.git"
  exit 1
fi

if git remote get-url origin >/dev/null 2>&1; then
  echo "origin already set to: $(git remote get-url origin)"
else
  git remote add origin "$REMOTE_URL"
  echo "Added origin: $REMOTE_URL"
fi

git push -u origin main
echo "Pushed 'main' to origin. CI (.github/workflows/backend-ci.yml) will run on push."
