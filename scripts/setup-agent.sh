#!/usr/bin/env bash
# Connect agent harnesses to Personal Learning OS (decisions.md #76-#78).
#
# For each harness it registers the `learning-os` MCP server (one command,
# the same for every harness) and makes the tutor skill
# (skills/learning-os-tutor/) visible where that harness loads skills.
# Safe to re-run. Config files it edits are backed up first.
#
#   scripts/setup-agent.sh                  # every harness found on PATH
#   scripts/setup-agent.sh claude opencode  # only these
#
# Harnesses: claude (Claude Code), opencode (OpenCode), hermes (Hermes Agent).
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UV="$(command -v uv)"
SKILL_SRC="$REPO/skills/learning-os-tutor"
NAME="learning-os"
# The server runs from backend/, where it finds .env (VAULT_PATH, DB_PATH).
SERVER=("$UV" --directory "$REPO/backend" run learning-os-mcp)

if [[ ! -f "$REPO/backend/.env" ]]; then
  echo "backend/.env is missing: copy backend/.env.example and set VAULT_PATH first." >&2
  exit 1
fi

link_skill() {  # link_skill <skills dir>
  local dir="$1" target="$1/learning-os-tutor"
  mkdir -p "$dir"
  if [[ -e "$target" && ! -L "$target" ]]; then
    echo "  $target exists and is not a link; leaving it alone." >&2
    return 1
  fi
  ln -sfn "$SKILL_SRC" "$target"
  echo "  skill linked at $target"
}

backup() {  # backup <file>
  [[ -f "$1" ]] && cp "$1" "$1.bak-learning-os-$(date +%Y%m%d%H%M%S)"
  return 0
}

setup_claude() {
  echo "Claude Code:"
  claude mcp remove --scope user "$NAME" >/dev/null 2>&1 || true
  claude mcp add --scope user "$NAME" -- "${SERVER[@]}" >/dev/null
  echo "  MCP server '$NAME' registered (user scope); check with: claude mcp list"
  link_skill "$HOME/.claude/skills"
}

setup_opencode() {
  echo "OpenCode:"
  local config="$HOME/.config/opencode/opencode.json"
  if grep -q "\"$NAME\"" "$config" 2>/dev/null; then
    echo "  MCP server '$NAME' already in $config"
  else
    backup "$config"
    opencode mcp add --global "$NAME" -- "${SERVER[@]}" >/dev/null
    echo "  MCP server '$NAME' added to the global config; check with: opencode mcp list"
  fi
  # OpenCode also reads ~/.claude/skills and ~/.agents/skills; its own
  # global folder is linked too, so it works without Claude Code.
  link_skill "$HOME/.config/opencode/skills"
}

setup_hermes() {
  echo "Hermes Agent:"
  local home="${HERMES_HOME:-$HOME/.hermes}"
  local config="$home/config.yaml"
  if [[ ! -f "$config" ]]; then
    echo "  $config not found; skipping." >&2
    return 1
  fi
  if grep -qE "^  $NAME:" "$config"; then
    echo "  MCP server '$NAME' already in $config"
  else
    backup "$config"
    # Written directly: `hermes mcp add` needs a working Hermes install,
    # and this only appends one entry under `mcp_servers`.
    python3 - "$config" "$NAME" "${SERVER[@]}" <<'PY'
import json, sys
path, name, command, *args = sys.argv[1:]
entry = [f"  {name}:", f"    command: {json.dumps(command)}", f"    args: {json.dumps(args)}"]
lines = open(path, encoding="utf-8").read().splitlines()
if "mcp_servers:" in lines:
    at = lines.index("mcp_servers:") + 1
    lines[at:at] = entry
else:
    lines += ["mcp_servers:", *entry]
open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
PY
    echo "  MCP server '$NAME' added under mcp_servers in $config (reload in a session with /reload mcp)"
  fi
  link_skill "$home/skills"
}

harnesses=("$@")
if [[ ${#harnesses[@]} -eq 0 ]]; then
  for h in claude opencode hermes; do
    command -v "$h" >/dev/null 2>&1 && harnesses+=("$h")
  done
fi

for h in "${harnesses[@]}"; do
  case "$h" in
    claude | opencode | hermes) "setup_$h" || echo "  ($h: not fully set up, see above)" >&2 ;;
    *) echo "Unknown harness '$h' (use claude, opencode or hermes)." >&2 ;;
  esac
done

echo
echo "Start a new session in any of them and ask it to quiz you on a topic."
