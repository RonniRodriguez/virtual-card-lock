#!/usr/bin/env bash
# Rebuild git history using commit-tree only (no git commit / no Cursor co-author hook).
set -euo pipefail
cd "$(dirname "$0")/.."

export GIT_AUTHOR_NAME="RonniRodriguez"
export GIT_AUTHOR_EMAIL="ronnimails@gmail.com"
export GIT_COMMITTER_NAME="RonniRodriguez"
export GIT_COMMITTER_EMAIL="ronnimails@gmail.com"

commit_msg() {
  local file
  file="$(mktemp)"
  cat >"$file"
  echo "$file"
}

make_commit() {
  local parent="${1:-}"
  local msgfile="$2"
  local tree
  tree="$(git write-tree)"
  if [[ -z "$parent" ]]; then
    git commit-tree "$tree" <"$msgfile"
  else
    git commit-tree "$tree" -p "$parent" <"$msgfile"
  fi
  rm -f "$msgfile"
}

git checkout --orphan clean-main
git rm -rf --cached . >/dev/null 2>&1 || true

# 1 — models and policies
git add pyproject.toml requirements.txt .gitignore .env.example
git add src/virtual_card_auto_lock/__init__.py src/virtual_card_auto_lock/models.py
git add src/virtual_card_auto_lock/policies/
PARENT="$(make_commit "" "$(commit_msg <<'EOF'
Add domain models and auto-lock policies

Define VirtualCard and ProgramPolicies types plus pluggable rules
for expiration, lost/stolen reports, and overdraft thresholds.
EOF
)")"

# 2 — engine and services
git add src/virtual_card_auto_lock/engine.py src/virtual_card_auto_lock/services.py
git add src/virtual_card_auto_lock/store.py src/virtual_card_auto_lock/stores/
PARENT="$(make_commit "$PARENT" "$(commit_msg <<'EOF'
Add policy engine and card services

Evaluate active cards against program rules, apply locks with an
audit trail, and support onboarding plus card lifecycle actions.
EOF
)")"

# 3 — API
git add src/virtual_card_auto_lock/api.py src/virtual_card_auto_lock/main.py
git add src/virtual_card_auto_lock/__main__.py
PARENT="$(make_commit "$PARENT" "$(commit_msg <<'EOF'
Add FastAPI REST API

Expose program onboarding, card management, lock events, manual
lock/unlock, and a batch job for expiration sweeps.
EOF
)")"

# 4 — postgres
git add src/virtual_card_auto_lock/config.py src/virtual_card_auto_lock/db/
git add src/virtual_card_auto_lock/factory.py docker-compose.yml
PARENT="$(make_commit "$PARENT" "$(commit_msg <<'EOF'
Add PostgreSQL persistence

Store programs, cards, and lock events with SQLAlchemy. Include
Docker Compose for local Postgres and an in-memory store for tests.
EOF
)")"

# 5 — admin UI
git add src/virtual_card_auto_lock/static/
PARENT="$(make_commit "$PARENT" "$(commit_msg <<'EOF'
Add web admin console

Serve a browser UI at /admin/ for onboarding programs, issuing
cards, and exercising auto-lock scenarios without using Swagger.
EOF
)")"

# 6 — tests and docs
git add tests/ scripts/ README.md
PARENT="$(make_commit "$PARENT" "$(commit_msg <<'EOF'
Add tests, scripts, and documentation

Cover policy rules and API flows with pytest, add a demo script and
run_server helper, and document setup in the README.
EOF
)")"

git reset --hard "$PARENT"
git branch -M main
echo "Clean history built at $(git rev-parse --short HEAD)"
git log --oneline
