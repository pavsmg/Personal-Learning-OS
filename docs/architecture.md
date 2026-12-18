# Architecture

## Agent-first: the agent tutors, this repo remembers

`decisions.md` #76–#78. An AI agent (Claude Code, Codex, Hermes, or any
harness that speaks MCP) is the bridge between the model and this repo:
it talks with the learner, decides how to teach, and judges how the
learner did. This repo is its memory: it reads the vault, plans what to
study, and records what the learner knows. **The backend never calls a
model.** Whatever needs judgment comes back through a tool.

```mermaid
flowchart TB
    learner([The learner])

    subgraph clients["Clients: the only code that runs a model"]
        agent["Agent harnesses<br/>Claude Code · Codex · Hermes<br/><i>the main way in</i>"]
        chat["Text client<br/>learning-os-chat"]
        voice["Voice client<br/>learning-os-voice"]
    end

    skill[["Tutor skill<br/>skills/learning-os-tutor/<br/>how to tutor · how to grade · career"]]

    subgraph backend["Backend tools (learning_os): never calls a model"]
        direction LR
        reader["1 · Reader<br/>search_notes · get_note · related_notes<br/>get_curriculum · get_language_profile"]
        advisor["2 · Advisor<br/>create_session · recommend_review<br/>estimate_mastery · get_learning_profile<br/>get_cv_strengths"]
        recorder["3 · Recorder<br/>save_mistake · finish_session<br/>search_mistakes · get_recent_mistakes"]
    end

    vault[("Obsidian vault<br/>+ its robots (#70)<br/><i>read-only here</i>")]
    db[("mistakes.db<br/>mistakes · evidence · sessions")]

    learner <--> agent & chat & voice
    skill -. read by .-> agent & chat & voice
    agent -- "MCP (learning-os-mcp)" --> backend
    chat & voice -- "in-process (tools_interface)" --> backend
    reader --> vault
    advisor --> vault & db
    recorder --> db
```

How each part contributes to the one goal, **keeping a true record of
what the learner knows**:

| Part | Job | Where |
|---|---|---|
| **Reader** | Finds what to teach from: the vault's notes, its knowledge tree and syllabi, the language curricula. Never writes the vault (#70). | `retrieval/`, `language/` |
| **Advisor** | Decides what's worth studying: plans a session (concepts, where to start), lists what's **due for review**, estimates mastery, lists CV strengths. | `sessions/` (planning), `mistakes/` (scheduling, mastery), `career/` |
| **Recorder** | Keeps the record: each mistake as it's corrected, and the tutor's grades when a session closes. Without it nothing is learned about the learner. | `mistakes/` (store, evidence), `sessions/` (`finish_session`) |
| **Tutor skill** | Tells whoever tutors how: the session workflow, rules 1–11, the grading rubric, career wording. The only copy (#78). | `skills/learning-os-tutor/` |
| **Clients** | Talk with the learner through a model, and hand results back through the tools. Agents are the main way in; the text and voice loops are two more, with no special standing (#77). | agents over `mcp_server/`; `clients/` |

A study session, whoever runs it: `create_session` → tutor by the skill's
rules, calling `save_mistake` at every correction → grade each planned
concept by the skill's rubric → `finish_session(session_id, grades)`.
The text and voice clients have no agent behind them, so they ask their
own model for the grades (`clients/grading.py`) before that last call.

## The backend owns the logic, the model doesn't

The AI model's job is conversation, reasoning, explanation, adapting tone,
and deciding which tool to call — not owning retrieval, mastery
calculations, session planning, spaced repetition, memory storage,
statistics, or scheduling. All of that lives in the backend as durable,
provider-independent logic.

This is the principle that makes provider resilience (below) achievable at
all: swapping the LLM only ever touches the conversational layer, never the
business logic underneath it. Since #76 the line is sharper: the backend
doesn't call a model at all, so the model and the harness around it can be
anything that speaks MCP; `tests/test_agent_boundary.py` checks that no
backend module imports a client or a model SDK.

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
| evaluation | the tutor grades (the skill's `references/grading.md`); `sessions/grading.py` records the grades as evidence; the text and voice clients' grading pass is `clients/grading.py` |
| real-time conversation | `clients/voice/` (OpenAI Realtime) and `clients/chat.py` (text) |
| language-lab module | `language/` (adapter + importer) |

Plus packages the original list didn't anticipate: `career/` (CV strengths
as data), `clients/` (the only code that calls a model), and the two
contract/transport layers — `tools_interface/` (the
registry every surface calls through) and `mcp_server/` (stdio MCP
transport). A `classification/` package (domain inference that wrote into
the vault) existed from #51 to #69 and was removed by #70.

Still unbuilt from the list: question generation (it lives in the tutor
skill's rules, not a module), sync, transcription as its own module (it's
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
