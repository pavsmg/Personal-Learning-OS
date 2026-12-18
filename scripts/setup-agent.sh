#!/usr/bin/env bash
# Connect Claude Code to Personal Learning OS (decisions.md #76-#78):
# registers the `learning-os` MCP server for every directory (user scope)
# and links the tutor skill into ~/.claude/skills/. Safe to re-run.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UV="$(command -v uv)"
SKILL_SRC="$REPO/skills/learning-os-tutor"
SKILL_DIR="$HOME/.claude/skills"

if [[ ! -f "$REPO/backend/.env" ]]; then
  echo "backend/.env is missing: copy backend/.env.example and set VAULT_PATH first." >&2
  exit 1
fi

# The server runs from backend/, where it finds .env (VAULT_PATH, DB_PATH).
claude mcp remove --scope user learning-os >/dev/null 2>&1 || true
claude mcp add --scope user learning-os -- "$UV" --directory "$REPO/backend" run learning-os-mcp

mkdir -p "$SKILL_DIR"
if [[ -e "$SKILL_DIR/learning-os-tutor" && ! -L "$SKILL_DIR/learning-os-tutor" ]]; then
  echo "$SKILL_DIR/learning-os-tutor exists and is not a link; leaving it alone." >&2
  exit 1
fi
ln -sfn "$SKILL_SRC" "$SKILL_DIR/learning-os-tutor"

echo "MCP server 'learning-os' registered; skill linked at $SKILL_DIR/learning-os-tutor."
echo "Start a new Claude Code session and ask it to quiz you on a topic."
