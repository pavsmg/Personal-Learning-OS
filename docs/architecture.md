# Architecture

## The backend owns the logic, the model doesn't

The AI model's job is conversation, reasoning, explanation, adapting tone,
and deciding which tool to call — not owning retrieval, mastery
calculations, session planning, spaced repetition, memory storage,
statistics, or scheduling. All of that lives in the backend as durable,
provider-independent logic.

This is the principle that makes provider resilience (below) achievable at
all: swapping the LLM only ever touches the conversational layer, never the
business logic underneath it.

## Modular architecture

Specialized modules, each doing one job:

- knowledge retrieval (`retrieval.md`)
- error/mistake retrieval (`domain-model.md`)
- session planning (`learning-engine.md`)
- question generation
- real-time conversation
- evaluation
- memory
- sync
- transcription
- conversation analysis
- the language-lab module — already exists as its own scoped project (see
  "Relationship to Language-Lab" in `roadmap.md`)

Keeping these separate is what makes any one of them replaceable per
provider resilience below, and what makes it possible to build this
incrementally instead of as one monolith. See `roadmap.md` for the actual
build order across these modules.

### How that maps onto the code today

The list above is the intended decomposition, not a directory listing. What
`backend/src/learning_os/` actually contains:

| Module above | Package |
|---|---|
| knowledge retrieval | `retrieval/` (search, graph, typed relations) |
| error/mistake retrieval, memory | `mistakes/` (SQLite store, scheduling, archives) |
| session planning | `sessions/` (planner, lifecycle) |
| evaluation | `sessions/grading.py` (end-of-session evidence grading) |
| real-time conversation | `realtime/` (OpenAI Realtime) and `conversation/` (text) |
| language-lab module | `language/` (adapter + importer) |

Plus three packages the original list didn't anticipate: `career/`
(CV/job-fit coaching), `classification/` (embedding + neighbor-vote domain
inference for vault notes), and the two contract/transport layers —
`tools_interface/` (the registry every surface calls through) and
`mcp_server/` (stdio MCP transport).

Still unbuilt from the list: question generation (it lives in the tutoring
prompt's rules, not a module), sync, transcription as its own module (it's
a Realtime API setting today), and conversation analysis beyond grading.

`AGENTS.md` at the repo root carries the same layout in short form.

## Provider resilience across every component, not just conversation

`Language-Lab`'s `CLAUDE.md` already has a "Provider independence"
principle, but scoped to the real-time conversation provider specifically
(currently ElevenLabs). This project extends that same principle to every
component: voice model, LLM, transcription engine, embedding engine, search
engine. Each should be swappable without touching the durable data
(knowledge, mistakes, progression) if a service's pricing changes or it
gets discontinued — the architecture needs to be modular enough for that,
not just the conversation layer.

Concretely, this means: provider-specific details (API shapes, auth,
config) stay isolated to the module that talks to that provider. The
tool/function interface (`tools.md`) and the tracked data it reads and
writes are the stable contract everything else is built against — swapping
a provider means swapping one module's implementation behind that
contract, not rewriting the contract itself.
