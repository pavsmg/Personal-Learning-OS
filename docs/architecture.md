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

Plus packages the original list didn't anticipate: `career/` (CV/job-fit
coaching), and the two contract/transport layers — `tools_interface/` (the
registry every surface calls through) and `mcp_server/` (stdio MCP
transport). A `classification/` package (domain inference that wrote into
the vault) existed from #51 to #69 and was removed by #70.

Still unbuilt from the list: question generation (it lives in the tutoring
prompt's rules, not a module), sync, transcription as its own module (it's
a Realtime API setting today), and conversation analysis beyond grading.

`AGENTS.md` at the repo root carries the same layout in short form.

## The vault is read-only: its robots own its structure

`decisions.md` #70. The Obsidian vault has its own scheduled maintenance
robots (the vault's `ROBOTS.md`), and the work splits by what each project
is for:

- **The vault's robots own the vault's shape:** notes, maps, homes,
  labels, typed relations, duplicates, syllabi.
- **This backend owns what the user knows:** sessions, mistakes, graded
  evidence, mastery, review scheduling.

So the backend never writes to the vault and never audits it. It reads
notes, plus the files the robots maintain: `.claude/vault.toml` (rules and
vocabulary, `retrieval/vault_rules.py`), `.claude/health/maps.json` (the
knowledge tree, `retrieval/tree.py`) and `.claude/syllabi/` (each
subject's study order, `retrieval/syllabi.py`, #72). The robots'
`.claude/health/stages.json` (which subjects are settled) is theirs to
read; nothing here needs it yet (#73). It keeps a reader only where its own
features need one, and guards that reader against bad data (`load_vault`
logs a shared title and picks a fixed winner) without trying to fix the
vault. Where the two overlap, the robots' implementation wins.

Domains follow the robots' tree first (`decisions.md` #71), so a note's
own `domain:` only matters where the tree doesn't reach it. `mistakes.db`
history is keyed on the domain string: when the robots move a note to
another map, its earlier history stays filed under the old domain. That
is accepted, not guarded against.

Both sides suggest what to do next, so they keep different names. The
robots' daily summary lists **notes to write**: prerequisites *missing
from the notes* (its gap finder's "Missing prerequisites"). This backend
suggests concepts **due for review** (weak or overdue, `recommend_review`)
and, with no history yet, a foundational note **not practised yet** (the
planner's blind-spot pick). Neither side calls its list "study next",
because a gap in the notes is not a gap in what the user knows.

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
