# Exposing the backend via MCP

**The main way in** (`decisions.md` #77). `uv run learning-os-mcp` starts a
stdio MCP server (`mcp_server/server.py`) that exposes every backend tool
to agent harnesses: Claude Code, Codex, Hermes, Claude Desktop, or anything
else that speaks MCP. Built as Milestone 11.

## Why it matters

The agent is the tutor; this repo is its memory (`decisions.md` #76). An
agent connected over MCP, with the tutor skill (`skills/learning-os-tutor/`)
loaded, runs a whole study session: it plans with `create_session`, tutors
by the skill's rules, records every correction with `save_mistake`, grades
the session by the skill's rubric, and closes it with
`finish_session(session_id, grades)`. It can also answer "what did I get
wrong on graph algorithms last week?" or "what should I review?" from the
same tools.

Decision #4 originally treated MCP as a later addition for "secondary,
non-voice clients". #77 reverses that: the text and voice loops are now
two clients among several, and they reach the tools in-process
(`clients/chat.py`, `clients/voice/loop.py`) only because they run inside
this repo; the Realtime API's function calling doesn't go through MCP.

## Connecting an agent

`scripts/setup-agent.sh` registers the server and links the tutor skill
for Claude Code, OpenCode and Hermes Agent; README's "Use it from an
agent" has the per-harness table. The server must run from `backend/`
(it reads `backend/.env` for `VAULT_PATH`), which `uv --directory` does:

```sh
uv --directory /path/to/Personal-Learning-OS/backend run learning-os-mcp
```

Any other harness takes that command in its MCP config, and the skill
folder (`skills/learning-os-tutor/`) wherever it loads skills from.

Sessions are kept in the server process while it runs, and also in the
session ledger in `mistakes.db`, so `finish_session` still works if the
server restarted between planning and closing a session.

## How it's built

A thin generic transport over the same `tools.md` contract, not a second
interface:

- It loops over `tools_interface.TOOLS` and registers every entry. There
  are no per-tool wrappers and no business logic in this module: adding a
  tool to the registry exposes it over MCP automatically.
- The one piece of real logic is `_public_wrapper`, which hides
  leading-underscore parameters (internal hooks like `finish_session`'s
  `_log`) from MCP's introspection, matching what the registry already
  does for its own JSON schemas.

**MCP sees all 18 registered tools**, a wider surface than the text and
voice clients' tutoring model gets (the 7 in `TUTORING_TOOLS`, see
`tools.md`): those clients drive the session lifecycle in code, while an
agent drives it itself.
