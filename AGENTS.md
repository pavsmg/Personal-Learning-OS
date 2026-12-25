# AGENTS.md

The instructions for every agent working in this repository, whatever the
harness: Claude Code reads this file through `CLAUDE.md`'s import, and
Codex, OpenCode and Hermes read it directly. Keep it the only copy: put
nothing in `CLAUDE.md` that other harnesses should also know.

## Project

Personal Learning OS is a local Python backend that is a learning coach's
memory over the user's Obsidian vault. It reads vault notes, plans
sessions, records mistakes, error patterns and session-graded evidence in SQLite, schedules
review, and integrates Language-Lab practice history. Its tools are exposed
over MCP to agent harnesses (Claude Code, Codex, Hermes), which do the
tutoring with the tutor skill in `skills/learning-os-tutor/`. The text and
voice loops in `learning_os/clients/` are two more clients of the same
tools (ADR #76-#78).

See `docs/vision.md` for the full picture.

## Current State

Milestones 1-11 are complete, and the project was re-centred on agents
(ADR #76-#79, 2026-12-18): MCP is the main way in, the backend plans, reads
and records but never calls a model, and voice is one client among
several. Work since Milestone 11 has been hardening, settling the boundary
with the vault's robots (#58-#73), dropping technicity (#75) and the
agent-first turn (#76-#79), so the ADR numbers run ahead of the milestone
numbers.

- Milestone 12 (a second provider) is superseded (ADR #83): the model is
  the harness's choice and the backend calls none. Moving the text and
  voice clients off OpenAI is an optional backlog item.
- The voice client still can't persist mistakes in practice: ADR #22
  documents the gap and #64 decides the fix (persist inside the turn, now
  the voice client's job), not yet built.
- `docs/roadmap.md` has the build order and `docs/milestones.md` the
  checkable tasks. Do not work out of the documented order without user
  approval. Post-MVP work (prompt-rule refinements pending a real session,
  unscoped planner and architecture ideas) lives in `docs/backlog.md`.

## Start And Finish Every Session

1. Read `docs/milestones.md`, especially **Where to resume**, and
   `docs/backlog.md` before choosing work.
2. Read the documentation relevant to the change before editing. Backend work
   always requires `docs/architecture.md`; tool changes require
   `docs/tools.md`; data or scheduling changes require `docs/domain-model.md`
   and `docs/learning-engine.md`; retrieval work requires `docs/retrieval.md`;
   new learning mechanisms require `docs/pedagogy.md`.
3. Read `docs/decisions.md` for previous rationale. Record every nontrivial
   choice there (a library, a provider, a schema shape, a build-order
   change) at the time it is made, not reconstructed afterward, as a dated
   entry with Context / Decision / Status. Update an existing entry's
   status (Proposed → Decided, or superseded) rather than leaving it stale.
4. Update `docs/milestones.md`'s **Where to resume** at the end of the
   session, including short documentation-only sessions. Keep post-MVP work
   and pending live validation in `docs/backlog.md`, not milestones.

## Architecture Rules

- Backend code owns retrieval, session planning, scheduling, mastery
  calculations, and persistence. **The backend never calls a model**
  (ADR #76): judgment (tutoring, grading, CV wording) belongs to the agent
  or client, which hands results back through a tool such as
  `finish_session(session_id, grades)`. Code that calls a model lives only
  in `learning_os/clients/`; `tests/test_agent_boundary.py` enforces it.
- The tutoring rules and grading rubric live only in the tutor skill
  (ADR #78). Change them there; the clients read the same files. They are
  learning mechanisms: check a change against `docs/pedagogy.md`.
- Read `docs/architecture.md` before writing backend code: its "backend
  owns the logic" and provider-resilience principles shape how modules are
  structured from the start, not retrofitted later. `docs/tools.md` is the
  contract between the model and the backend; keep each function
  single-purpose rather than growing "god functions".
- Keep provider-specific API, auth, and configuration details isolated. The
  stable `tools_interface` contract and durable data must not depend on an LLM,
  voice, transcription, embedding, or search provider.
- Keep modules narrowly scoped. Add small single-purpose tools to the registry
  rather than a combined operation or duplicated logic in the clients or the
  MCP transport. A tool is registered only once it works (ADR #79).
- MCP is a thin generic transport over `tools_interface.TOOLS`; do not add
  business logic or individual tool wrappers there.
- The vault robots own the vault's structure; this repo only reads it
  (ADR #70). The vault (`~/Documents/Obsidian-Digital-Brain`, see its
  `ROBOTS.md`) has scheduled robots that own notes, maps, homes, labels,
  typed relations, duplicates and syllabi. Do not write to the vault, audit
  it, or author relations from here; read `vault.toml`, `maps.json`, the
  syllabi and `stages.json` instead.
- Preserve the existing Language-Lab boundary. It remains a separate project
  at `~/Projects/Language-Lab`; read ADR #7 before language-practice changes.
- `pavsmg/cs-hands-on` (`~/Projects/cs-hands-on`, formerly the Linux
  practice lab) is the hands-on workspace where practice commands run; it
  tracks nothing, this repo records (ADR #96).

## Learning And Data Constraints

- The system measures conceptual understanding, not overall or applied
  competence. Do not present scores as stronger claims than the evidence
  supports.
- Preserve retrieval practice: ask for production before explaining, correct
  errors promptly, and avoid lecture-and-affirm behavior. Treat new learning
  mechanisms as pedagogy decisions, not implementation details.
- The live store is `backend/data/mistakes.db` (gitignored); its rotating
  backup and its git-tracked JSON exports — mistakes, evidence, reviews,
  patterns —
  refresh automatically on writes. Do not casually alter, delete, or
  hand-edit durable learning data.
- The Obsidian vault is the source corpus, read-only to this repo. Its
  typed-relation layer is only partially populated, so relation-aware
  consumers need untyped fallbacks and
  must state the population their result covers. Never treat non-transitive
  relations as transitive.
- The voice client has known behavior pending live validation. Keep changes
  narrow, preserve non-blocking realtime dispatch, and do not claim live
  behavior is confirmed from offline tests alone. It is one client among
  several, not the product (ADR #77).

## Layout

- `backend/src/learning_os/retrieval/`: vault loading, search, and graph
  traversal.
- `backend/src/learning_os/mistakes/`: SQLite-backed mistakes, evidence,
  scheduling, archives, and backups.
- `backend/src/learning_os/sessions/`: planning, lifecycle, and recording
  the grades a session's tutor hands in.
- `backend/src/learning_os/topics/`: topics and their life cycle (stage,
  origin, the learner's questions, items,
  priorities, the study queue, the Study Desk;
  ADR #92).
- `backend/src/learning_os/tools_interface/`: provider-independent registry
  and dispatch contract.
- `backend/src/learning_os/mcp_server/`: the MCP transport, the main way
  in for agents: stdio, or streamable HTTP behind a token (`http.py`,
  ADR #87).
- `backend/src/learning_os/career/`: CV strengths as data.
- `backend/src/learning_os/clients/`: the clients that run a model, and the
  only code allowed to: `chat.py` (text), `voice/` (OpenAI Realtime),
  `grading.py` (their end-of-session grading pass), `backfill.py`,
  `llm_client.py`.
- `skills/learning-os-tutor/`: the tutor skill (session workflow, tutoring
  rules, grading rubric, career guidance) for agents and clients.
- `backend/src/learning_os/language/`: Language-Lab adapter/importer.
- `deploy/`: the home-server deployment (Dockerfile, Compose with
  Tailscale Funnel and vault sync; `docs/deploy.md`, ADR #88).
- `backend/tests/`: offline test suite; real-vault tests skip when the vault
  is unavailable.

## Development

Run backend commands from `backend/` with `uv`:

```sh
uv run pytest                              # 483 tests (1 skips until the vault has syllabi), offline
uv run pytest tests/test_some_area.py -v
uv run learning-os                         # health/status HTTP only, no tools
uv run learning-os-mcp                     # stdio, exposes all 29 tools to agents
uv run learning-os-mcp --http              # the same over HTTP; needs MCP_TOKEN in .env
uv run learning-os-chat --debug [topic]    # text client (needs OPENAI_API_KEY)
uv run learning-os-voice --debug [topic]   # voice client (needs OPENAI_API_KEY)
```

Maintenance and measurement commands, run on demand rather than per
session: `learning-os-language-import`, `learning-os-pattern-import`,
`learning-os-observations`, `learning-os-backup`,
`learning-os-backfill-evidence`, `learning-os-graph`. `README.md` has the
one-line description of each.

Use `--debug` and session logs in `backend/logs/<session_id>.log` to inspect
model tool use. Automated tests must not make real API calls. Validate changed
behavior at the narrowest appropriate layer; explicitly record when a claim
still requires a real text or voice session.

Never commit secrets or `.env` files. Respect unrelated worktree changes;
this repository may be edited concurrently.
