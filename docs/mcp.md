# Exposing the backend via MCP

**The main way in** (`decisions.md` #77). `uv run learning-os-mcp` starts a
stdio MCP server (or, with `--http`, a network one: see "Serving over the
network") (`mcp_server/server.py`) that exposes every backend tool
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

## Serving over the network (claude.ai, phone, other machines)

`uv --directory backend run learning-os-mcp --http` serves the same tools
over streamable HTTP at `/mcp` (`mcp_server/http.py`, `decisions.md` #87),
for clients that can't start a local process: claude.ai on the web and in
the phone app (as a custom connector), or a harness on another machine.

Settings, in `backend/.env`:

| Setting | Default | Meaning |
|---|---|---|
| `MCP_TOKEN` | none | Required secret, 32+ characters. Make one with `python -c "import secrets; print(secrets.token_urlsafe(32))"`. |
| `MCP_HOST` / `MCP_PORT` | `127.0.0.1` / `8765` | Where it listens; a tunnel on the same machine forwards here. |
| `MCP_PUBLIC_HOSTS` | empty | The tunnel's public host name(s), comma-separated; other `Host` headers are refused. |

Every request carries the token, one of two ways:

- a header, `Authorization: Bearer <token>`: Claude Code
  (`claude mcp add --transport http learning-os https://host/mcp --header "Authorization: Bearer <token>"`),
  or claude.ai where its connector dialog shows request headers;
- the URL, `https://host/<token>/mcp`, for clients that can't send a
  header, such as a claude.ai account without that beta. Treat that URL
  as the password.

Run the HTTP server where `mistakes.db` lives, and point every client at
it: two servers would mean two databases and a split record.
`docs/deploy.md` is the full setup on a home server: Docker, Tailscale
Funnel, the vault kept in sync, the claude.ai connector.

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
- The HTTP transport (`http.py`) adds only a token gate (plain ASGI, so
  streamed responses aren't buffered) in front of the SDK's streamable-HTTP
  app; the tools are the same `build_server()`.

**MCP sees all 19 registered tools**, a wider surface than the text and
voice clients' tutoring model gets (the 10 in `TUTORING_TOOLS`, see
`tools.md`): those clients drive the session lifecycle in code, while an
agent drives it itself.
