# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working in
this repository.

## Purpose

Personal Learning OS: the memory behind a personal learning coach for
cross-domain learning, review, and knowledge organization, built on top of
the user's Obsidian vault. The coach is an AI agent (Claude Code, Codex,
Hermes) using this repo's tools over MCP and its tutor skill; the backend
plans, reads and records, and never calls a model itself
(`docs/decisions.md` #76–#78). See `docs/vision.md` for the full picture.

## Current state

**Build in progress — Milestone 11 of the roadmap complete, and the
project re-centred on agents (`docs/decisions.md` #76–#79, 2026-12-18).**
The backend (`backend/`, Python + FastAPI) implements the tool registry,
retrieval, SQLite-backed mistake memory and graded evidence feeding back
into the session planner, CV strengths, Language-Lab integration (`uv run
learning-os-language-import`), and an MCP server (`uv run
learning-os-mcp`) exposing 15 tools. **MCP is the main way in**: an agent
loads the tutor skill (`skills/learning-os-tutor/`), tutors, saves
mistakes as it corrects them, grades the session and hands the grades to
`finish_session`. The text and voice loops (`uv run learning-os-chat` /
`learning-os-voice`) are two more clients of the same tools, in
`learning_os/clients/`, the only code allowed to call a model; voice is
one client among several, not the product (#77). The voice client still
can't persist mistakes in practice: `docs/decisions.md` #22 documents the
gap and **#64 decides the fix** (persist inside the turn, now inside the
voice client), not yet built. Milestone 12 (additional AI providers) is
**blocked**, not simply next: it needs a second provider's API key that
isn't available yet. Work since Milestone 11 has been hardening, settling
the boundary with the vault's own robots (#58–#73), dropping technicity
(#75) and the agent-first turn (#76–#79), which is why the newest entries in `docs/decisions.md`
run ahead of the milestone numbering. `docs/roadmap.md`
has the intended build order; `docs/milestones.md` breaks that into
checkable tasks and tracks exactly where things stand — check its "Where to
resume" section at the start of a session, and update it at the end of one,
even a short one. Don't start implementing steps out of order without
checking with the user first. Post-MVP work — prompt-rule refinements
pending a real conversation to confirm, and unscoped planner/architecture
improvement ideas — lives in `docs/backlog.md`, not `milestones.md`; check
it too at the start of a session.

## Working here

- `AGENTS.md` at the repo root is the short version of this file plus the
  package layout — read it if you want the map before the rationale.
- Read `docs/architecture.md` before writing any backend code — the
  "backend owns the logic" and provider-resilience principles there are
  meant to constrain how modules get structured from the start, not
  retrofitted later.
- **The vault robots own the vault's structure; this repo only reads it**
  (`docs/decisions.md` #70). The vault at `~/Documents/Obsidian-Digital-Brain`
  has scheduled robots (its `ROBOTS.md`) that own notes, maps, homes,
  labels, typed relations, duplicates and syllabi. Don't write to the
  vault from this repo, and don't add vault audits or authoring passes
  here: read what the robots produce (`vault.toml`, `maps.json`, the
  syllabi, `stages.json`) instead. This repo owns what the user knows: sessions,
  mistakes, evidence, mastery, review scheduling.
- **The backend never calls a model** (`docs/decisions.md` #76). Anything
  that needs judgment (tutoring, grading, CV wording, job fit) is done by
  the agent or client, which hands the result back through a tool. Code
  that calls a model lives only in `backend/src/learning_os/clients/`, and
  `tests/test_agent_boundary.py` fails if a backend module imports it or a
  model SDK.
- **The tutoring rules and grading rubric live only in the tutor skill**,
  `skills/learning-os-tutor/` (#78). Change them there: agents load it,
  and the chat and voice clients build their prompts from the same files.
- `docs/tools.md` is the contract between the model and the backend. Keep
  functions single-purpose (per the rule stated there) rather than growing
  "god functions" as new capabilities get added.
- **Log decisions as they're made.** Any nontrivial choice (a library, a
  provider, a schema shape, a build-order change) gets a new dated entry in
  `docs/decisions.md` — Context / Decision / Status — written at the time
  the choice is made, not reconstructed afterward. Update an existing
  entry's Status (Proposed → Decided, or superseded) rather than leaving
  stale entries uncorrected.
- This project's relationship to `~/Projects/Language-Lab` is itself an ADR entry
  (`docs/decisions.md` #7) — read it before touching anything that overlaps
  with Language-Lab's scope (language practice specifically).
- Read `docs/pedagogy.md` before adding a new learning mechanism (a review
  algorithm, a quiz mode, a new session-planning heuristic) — check it
  against the evidence and limitations there rather than assuming a feature
  helps because it sounds reasonable. The tutor skill's rules are such
  mechanisms: check a change to them against `pedagogy.md` too.
