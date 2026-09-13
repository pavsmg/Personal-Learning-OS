# Exposing the backend via MCP

**Built — `roadmap.md` step 11 / Milestone 11.** `uv run learning-os-mcp`
starts a stdio MCP server (`mcp_server/server.py`) exposing the backend to
secondary AI clients (Claude Desktop, Claude Code, Cursor, future local
models) instead of each needing a bespoke integration — consistent with the
modular-architecture and provider-resilience principles in
`architecture.md`.

## Why it exists

The value is for *secondary*, non-voice clients ("what did I get wrong on
graph algorithms last week," asked from Claude Desktop). It adds nothing to
the voice loop itself: the OpenAI Realtime API's function calling doesn't go
through MCP, so `realtime/loop.py` talks to `tools_interface` directly.

That's also why it was built late rather than early — worth having, not
worth having before the voice loop worked.

## How it's built

A thin generic transport over the same `tools.md` contract, not a second
interface:

- It loops over `tools_interface.TOOLS` and registers every entry. There
  are no per-tool wrappers and no business logic in this module — adding a
  tool to the registry exposes it over MCP automatically.
- The one piece of real logic is `_public_wrapper`, which hides
  leading-underscore parameters (internal test-injection hooks like
  `career/service.py`'s `_chat_fn`) from MCP's introspection, matching what
  the registry already does for its own JSON schemas.

**MCP sees all 18 registered tools**, which is a wider surface than the
tutor model gets — the in-session tutor is limited to the 7 tools in
`TUTORING_TOOLS` (see `tools.md`). That's deliberate: a maintenance client
asking about past mistakes is not the same actor as a tutor mid-lesson.
One consequence to know about: `get_learning_statistics` is still an
unimplemented stub, so calling it over MCP raises `NotImplementedError`.
