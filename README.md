# Personal Learning OS

The memory behind a personal learning coach: it reads an Obsidian vault,
plans study sessions, and keeps track of what the learner knows (mistakes,
graded evidence, mastery, review scheduling). The coach itself is an AI
agent (Claude Code, Codex, Hermes or any harness that speaks MCP) using
these tools and the tutor skill; this repo's own text and voice loops are
two more clients of the same tools (`docs/decisions.md` #76–#78).

**Status: Milestones 1–11 complete; Milestone 12 (additional AI
providers) superseded, since the model is now the harness's choice
(`docs/decisions.md` #83).** Work since Milestone 11 has been hardening and settling the
boundary with the vault's own maintenance robots rather than new
milestones (`docs/decisions.md` #58–#79). The vault's robots own its
structure; this project only reads the vault (#70). Since #76 the backend
never calls a model: agents do the tutoring and grading, and hand the
results back through the tools. See
`docs/milestones.md` for
exactly what's done and what's next. Start with
`docs/vision.md` for what this is and why, and `docs/roadmap.md` for build
order.

## Use it from an agent

The MCP server and the tutor skill don't depend on any one harness: MCP is
an open protocol, and the skill is a plain `SKILL.md` folder. One script
sets them up for Claude Code, OpenCode and Hermes Agent (safe to re-run;
it backs up any config file it edits):

```sh
scripts/setup-agent.sh                  # every harness found on PATH
scripts/setup-agent.sh claude opencode  # only these
```

What it does, per harness (the server command is the same everywhere:
`uv --directory backend run learning-os-mcp`, which reads `backend/.env`):

| Harness | MCP server | Tutor skill |
|---|---|---|
| Claude Code | `claude mcp add --scope user learning-os` | linked into `~/.claude/skills/` |
| OpenCode | `opencode mcp add --global learning-os` (in `~/.config/opencode/opencode.json`, under `mcp.servers`) | linked into `~/.config/opencode/skills/` (OpenCode also reads `~/.claude/skills/`) |
| Hermes Agent | added under `mcp_servers` in `~/.hermes/config.yaml` | linked into `~/.hermes/skills/` |

Then start a new session in any of them and ask it to quiz you on
something, or what you should review. Check the connection with `claude
mcp list` or `opencode mcp list` (a running OpenCode service needs a
restart to see a new server), or `/reload mcp` inside a Hermes session.
Any other MCP harness takes the same server command in its own config, and
the same skill folder wherever it loads skills from.

To use it from claude.ai (browser or phone app) or another machine, run
`learning-os-mcp --http` on the machine that holds the database, behind a
secret token and an HTTPS tunnel; `docs/mcp.md` "Serving over the
network" has the settings, and `docs/deploy.md` the full home-server setup
(Docker, Tailscale Funnel).

The skill tells the agent how to tutor, when to save a mistake, and how to
grade the session before closing it with `finish_session`. Each graded
session's rationales are written to `backend/logs/<session_id>.log`.

## Backend dev setup

The backend lives in `backend/` (Python + FastAPI, managed with
[`uv`](https://docs.astral.sh/uv/); see `docs/decisions.md` #9–11 for why).

```sh
cd backend
uv run learning-os        # starts the HTTP service on http://127.0.0.1:8000
```

That HTTP service is only `/` and `/health` (config sanity: is the vault
path there, is an API key set). **The tools are not exposed over HTTP** —
everything real happens through the CLIs below and the MCP server, which
call `tools_interface` in-process.

### All commands

| Command | What it does |
|---|---|
| `learning-os` | FastAPI health/status service |
| `learning-os-mcp` | stdio MCP server: all 19 tools, for agents (`docs/mcp.md`); `--http` serves them over the network behind a token |
| `learning-os-chat [topic]` | Text tutoring client (calls OpenAI) |
| `learning-os-voice [topic]` | Voice tutoring client (OpenAI Realtime) |
| `learning-os-language-import` | Import Language-Lab's `MISTAKES.md` files as error patterns |
| `learning-os-pattern-import` | Import another lab's `MISTAKES.md` as error patterns (`--area`, `--source`) |
| `learning-os-observations` | Review/correct graded outcomes by hand |
| `learning-os-backup` | Force a DB backup + refresh the JSON exports |
| `learning-os-backfill-evidence` | Grade old session logs that have no grades (calls OpenAI) |
| `learning-os-graph` | Measure the typed-relation layer (`rank`) |

The last two are maintenance/measurement tools, run on demand — not part
of a session. Auditing the vault itself (relations, duplicate titles) is
the vault robots' job, not a command here.

`learning-os-chat` and `learning-os-voice` are clients with their own
model: they need `OPENAI_API_KEY`, and they grade their own sessions
before handing the grades to the backend. Both accept an optional topic and a
`-d`/`--debug` flag that prints every tool call (name, arguments, and result)
as it happens, for inspecting exactly what the model is calling behind the
scenes:

```sh
uv run learning-os-chat --debug                  # let it pick a topic, show tool calls
uv run learning-os-chat --debug gradient descent # explicit topic, show tool calls
uv run learning-os-voice --debug                 # same, for a voice session
```

Omit `--debug` for a clean session with no tool-call output. Either way, every
session — text or voice — writes a full transcript with its tool calls to
`backend/logs/<session_id>.log` (gitignored). `--debug` only controls what the
terminal shows as it happens; the log is written regardless.

`mistakes.db` is the only data in this project that git can't recover, so it
gets a rotating binary backup plus a git-tracked JSON export
(`docs/decisions.md` #10, #46). Both refresh automatically whenever a mistake
is saved; run them on demand — or from cron — with:

```sh
uv run learning-os-backup                # force a backup + refresh the export
uv run learning-os-backup --export-only  # refresh the export only
```

Graded outcomes can be reviewed and corrected by hand (result-only; the
original grade stays on record) — see `docs/decisions.md` #63:

```sh
uv run learning-os-observations list --session <id>
uv run learning-os-observations review --session <id> --concept <name> --outcome partial --reason "..."
```

Run the test suite (or a single test) with:

```sh
cd backend
uv run pytest                          # whole suite
uv run pytest tests/test_main.py -v    # one file
```

## Docs

- [`docs/vision.md`](docs/vision.md) — what this is, what it should feel
  like to use
- [`docs/pedagogy.md`](docs/pedagogy.md) — whether/why this should actually
  help, honestly, including the counter-arguments
- [`docs/architecture.md`](docs/architecture.md) — design principles
- [`docs/domain-model.md`](docs/domain-model.md) — core entities
- [`docs/tools.md`](docs/tools.md) — model/backend function interface
- [`docs/retrieval.md`](docs/retrieval.md) — retrieval over the vault
- [`docs/learning-engine.md`](docs/learning-engine.md) — the session loop
- [`docs/mcp.md`](docs/mcp.md) — the MCP server, the main way in
- [`skills/learning-os-tutor/`](skills/learning-os-tutor/SKILL.md) — the
  tutor skill: how an agent tutors, grades and records
- [`docs/technologies.md`](docs/technologies.md) — flat inventory of
  technologies/techniques in use today and plausible for later
- [`docs/roadmap.md`](docs/roadmap.md) — build order
- [`docs/milestones.md`](docs/milestones.md) — detailed task-by-task
  tracker for the original build; start here each session
- [`docs/backlog.md`](docs/backlog.md) — post-MVP work: pending
  real-conversation validations and unscoped improvement ideas
- [`docs/decisions.md`](docs/decisions.md) — ADR log
- [`AGENTS.md`](AGENTS.md) — the instructions for any agent working on this
  repo, whatever the harness (`CLAUDE.md` only imports it)
  (package layout, what to read before changing what)
