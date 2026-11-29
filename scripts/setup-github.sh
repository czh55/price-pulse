#!/usr/bin/env bash
# One-time setup: create the public GitHub repo, push main, enable Pages from main:/docs.
set -euo pipefail
cd "$(dirname "$0")/.."

gh auth status >/dev/null 2>&1 || gh auth login --hostname github.com --git-protocol https --web --scopes repo,workflow
owner=$(gh api user --jq .login)
repo="$owner/price-pulse"

if ! gh repo view "$repo" >/dev/null 2>&1; then
  gh repo create "$repo" --public --description "用衣食住行的真实价格，抽样理解世界的变化" --homepage "https://$owner.github.io/price-pulse/"
fi
git remote get-url origin >/dev/null 2>&1 || git remote add origin "https://github.com/$repo.git"
gh auth setup-git
git push -u origin main

if ! gh api "repos/$repo/pages" >/dev/null 2>&1; then
  gh api -X POST "repos/$repo/pages" -f "source[branch]=main" -f "source[path]=/docs" >/dev/null
fi
echo "Repo:  https://github.com/$repo"
echo "Pages: https://$owner.github.io/price-pulse/  (first build takes ~1 minute)"
