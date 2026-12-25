# Decisions

Architecture Decision Record log. Every nontrivial choice made on this
project gets an entry here, written when the choice is made — not
reconstructed after the fact. Format: Context / Decision / Status.

Entries 1–7 below are seeded from the original brainstorming conversation
(2026-08-05) that produced this project's vision. They were originally
marked **Proposed** rather than **Decided**, pending confirmation once the
relevant part of the roadmap was actually reached rather than treated as
locked in from day one. As of Milestone 11 (2026-08-11), all of 1–6 have
been built against and confirmed — see each entry's Status line for what
actually happened.

---

## 1. Backend owns domain logic; the model only handles conversation and tool selection

**Context:** Deciding where retrieval, mastery calculation, session
planning, spaced repetition, memory storage, and scheduling should live —
in the LLM's prompt/reasoning, or in backend code the LLM calls into.

**Decision:** All of that logic lives in the backend as durable,
provider-independent code (`architecture.md`). The model's job is limited
to conversation, reasoning, explanation, tone, and deciding which tool to
call.

**Status:** Decided (2026-08-11) — confirmed by Milestone 11: mastery
calculation, session planning, and mistake persistence have stayed
backend-only through 11 milestones and three different consumers (text
loop, voice loop, MCP server), with no logic duplicated into any of them.

---

## 2. Provider resilience extends to every component, not just the conversation layer

**Context:** `Language-Lab` already has a "provider independence"
principle, but scoped only to the real-time conversation provider.

**Decision:** Extend the same principle to every component — voice model,
LLM, transcription engine, embedding engine, search engine. Each must be
swappable without touching durable data (knowledge, mistakes, progression).

**Status:** Decided (2026-08-11) — confirmed for the LLM (Chat Completions
vs. Realtime, #14/#20) and the voice provider (#5) so far, both isolated
behind the tool contract with no durable-data coupling. Search-engine and
embedding-engine swappability is unexercised so far (`search_notes` has
only ever had one implementation, #12) — the principle stands as a
constraint on new code, not yet validated by an actual swap for those two.
Milestone 12 (a second realtime voice provider) was to be the next real
test; superseded by #83: the model is now the harness's choice, and the
backend calls none (#76).

---

## 3. Modular architecture, one module per capability

**Context:** Needed a structure that supports building incrementally and
replacing any one component per decision #2.

**Decision:** Separate modules for knowledge retrieval, error retrieval,
session planning, question generation, real-time conversation, evaluation,
memory, sync, transcription, conversation analysis, plus the existing
Language-Lab module.

**Status:** Decided (2026-08-11) — confirmed by the actual package layout
(`retrieval/`, `sessions/`, `mistakes/`, `career/`, `realtime/`,
`language/`, `mcp_server/`, `conversation/`), each with a single
capability and no cross-module reach-in beyond the shared
`tools_interface` contract.

---

## 4. MCP exposure deferred past the voice MVP

**Context:** MCP would let other AI surfaces (Claude Code, Claude Desktop,
Cursor) query the learning engine directly. But the OpenAI Realtime API's
function calling doesn't go through MCP, so it adds nothing to the voice
loop itself.

**Decision:** Build the voice MVP first; MCP server is a later-stage
addition (`mcp.md`), valuable for secondary non-voice clients, not core to
initial build.

**Status:** Decided (2026-08-11) — built as Milestone 11, after the voice
MVP (Milestones 8–9) as planned. See #24 for the implementation record.
**Superseded by #77 (2026-12-18):** MCP is now the main interface, and
voice one client among several.

---

## 5. OpenAI Realtime API as the initial voice provider

**Context:** Needed a concrete first real-time voice provider to start
building/testing against. `Language-Lab` already uses ElevenLabs for its
own conversational agents.

**Decision:** Start with the OpenAI Realtime API (low latency, WebRTC,
interruptions, function calling) — deliberately a different choice from
Language-Lab's ElevenLabs, and explicitly a starting point for
experimentation, not a permanent commitment (see decision #2).

**Status:** Decided (2026-08-11) — built as Milestones 8–9, confirmed
working for real voice conversations. Still the only provider integrated;
evaluating a second one was Milestone 12, superseded by #83 (now an
optional backlog item for the voice client).

---

## 6. Text-first build order

**Context:** Realtime audio adds meaningful complexity (latency,
interruption handling, transcription) on top of the core learning-engine
logic.

**Decision:** Validate the learning engine and tool-calling loop over
text-only conversations first (`roadmap.md`, steps 1–7) before adding
voice (steps 8–9).

**Status:** Decided (2026-08-11) — followed as built: Milestones 1–7 were
all text-only, and the pedagogy gate (#19) was passed before voice work
(Milestones 8–9) started, exactly as this decision required.

---

## 7. Language-Lab stays separate until Personal Learning OS reaches build stage

**Context:** `Language-Lab` (`~/Projects/Language-Lab`) already implements a
scoped-down version of this vision for language practice specifically, with
its own independently-evolving backlog.

**Decision:** The two stay separate projects for now. `Language-Lab`
continues evolving independently. Once Personal Learning OS moves from idea
to build, `Language-Lab` gets integrated as its language-learning module
rather than rebuilt from scratch — its CEFR/curriculum/vocabulary handling
becomes one domain plugged into the bigger system.

**Status:** Decided (2026-08-05) — this one was already settled in the
original vision note, unlike 1–6 above.

---

## 8. Career/CV coaching added as a scoped feature, placed after mistake-memory (step 7)

**Context:** User requested a feature to summarize tracked technical
strengths into CV-ready language and, given a target job description,
identify which strengths to foreground and which required skills are gaps.
This reads mastery/mistake data that only becomes meaningful once
`domain-model.md`'s learner profile is actually populated by real sessions
— it has nothing to contribute before that.

**Decision:** Add two read-only functions to `tools.md`'s new Career group
(`summarize_skills_for_cv`, `analyze_job_fit`), reusing the existing
learner-profile schema with no new domain-model entities. Placed as
`roadmap.md` step 7 / `milestones.md` Milestone 7 — after Milestone 6
(mistake-memory) so real data exists, before the Realtime/voice work (now
steps 8–9) since it's a text-only capability and the project's text-first
principle (decision #6) says non-voice work belongs before realtime
complexity.

**Status:** Decided (2026-08-10).

---

## 9. Backend language/framework: Python + FastAPI

**Context:** Milestone 0 needs a concrete language/framework to scaffold
against. Neither `Language-Lab` component commits this project to a choice
(`realtime-test/` is Node, `turkish-nlp` is Python). Async I/O matters later
for the OpenAI Realtime API (WebSocket, Milestone 8) and the MCP server
(Milestone 11).

**Decision:** Python, with FastAPI as the web framework — async-native
(covers the later realtime/MCP needs), and gives request/response typing
that maps naturally onto `tools.md`'s function contract. Dependency
management via `uv` (already installed locally; fast, single tool for
venvs + deps + running scripts).

**Status:** Decided (2026-08-10).

---

## 10. Persistence: SQLite as the live store, with backups and a git-tracked flat-file export

**Context:** Milestone 0 needs a persistence approach for mistake/session/
profile data (`domain-model.md`). Considered flat files only (à la
`Language-Lab`'s `MISTAKES.md`/`PRACTICE_LOG.md`), SQLite only, or a
combination. Concern raised: SQLite is a binary file, so `git diff` on it
is useless even though `git checkout` still recovers a deleted/corrupted
file byte-for-byte — git alone doesn't give an inspectable audit trail.

**Decision:** SQLite is the live, queryable store the backend actually
reads/writes (fits `search_mistakes`-style precise querying that
`domain-model.md` asks for). Two things layered on top: (1) periodic
backups of the `.db` file for accidental-deletion protection, (2) a
git-tracked flat-file (Markdown/JSON) export written alongside normal
writes, giving a diffable human-readable history without making SQLite the
audit trail itself. Persistence stays isolated behind its own module
(per decision #2/#3's provider-resilience principle) so a future migration
to another SQL engine only touches that module, not callers of `tools.md`'s
functions.

**Status:** Decided (2026-08-10).

---

## 11. Backend runs as a local process during initial development

**Context:** Milestone 0 needs to decide where the backend runs to start
development — doesn't need to be the final answer per `milestones.md`.

**Decision:** Local process (`uv run`) for now, not containerized.
Simplest path to a running Milestone 0/1 scaffold; containerization can be
revisited once the vision doc's cross-device sync/portability goals are
actually being built toward.

**Status:** Decided (2026-08-10) — provisional, may revisit.

---

## 12. `search_notes` uses naive weighted keyword/token scoring, no external search library or embeddings

**Context:** `retrieval.md` deliberately left retrieval technology an open
question at project inception ("no specific retrieval technology has been
chosen yet"). Milestone 2 needed a concrete `search_notes` implementation to
validate against the real vault.

**Decision:** In-process scoring over the whole loaded vault: tokenize the
query, score each note by (exact-phrase title match bonus) + weighted
per-token counts across title/tags/body, no external search library (no
SQLite FTS, no Whoosh) and no embeddings/vector search. Swappable later
behind the same `search_notes(query)` signature per the provider-resilience
principle (#2) — callers never see the scoring internals.

**Status:** Decided (2026-08-10) — interim/provisional, same as #11. This
resolves only the keyword-search half of `retrieval.md`'s open question;
embeddings/semantic search remains open, to revisit once real conversational
sessions (Milestone 5) exercise search quality against real usage.

---

## 13. Tool-calling contract represented as an in-process registry (`Tool` dataclass + `TOOLS` dict + `call_tool`)

**Context:** Milestone 3 needed to turn `tools.md`'s prose function list into
actual code: something a future caller (Milestone 7's Realtime integration,
Milestone 11's MCP server) can look up by name and invoke, not just 18
independently-typed Python functions with no common handle.

**Decision:** `tools_interface/registry.py` defines a minimal `Tool`
dataclass (name, description, handler), a `TOOLS: dict[str, Tool]` populated
at import time, and `call_tool(name, **kwargs)` for dispatch. Deliberately
no JSON-schema generation or pydantic-model-per-parameter validation layer
yet — that's real work with a real consumer at Milestone 7/10, not needed to
satisfy this milestone's "one consistent interface" requirement, and
building it now would be guessing at a shape those milestones haven't
determined yet. Structured return types (`MistakeEntry`, `SessionPlan`/
`SessionSummary`, `MasteryEstimate`, `JobFitAnalysis`) use pydantic
`BaseModel` for free JSON serialization later, matching `retrieval/models.py`'s
existing pattern.

Also decided: `mistakes/` and `sessions/` each got a real `service.py` (typed
stub functions raising `NotImplementedError`, living in the module their
future real implementation will occupy) since Milestone 1 already created
those folders. Progression, Language module, Stats, and Career have no
module folder yet — no milestone has created one — so their stubs live
provisionally in `tools_interface/stubs.py` rather than inventing new module
boundaries this milestone wasn't scoped to decide.

**Status:** Partially superseded by #14 — the "real consumer at Milestone
7/10" assumption was wrong. Milestone 5's own text chat loop needed
JSON-schema generation immediately (OpenAI's function-calling requires a
JSON Schema per tool), so `Tool.parameters_schema` was added there instead,
computed automatically via introspection at `register()` time with no
changes needed to any call site. The registry/dispatch design itself
(`Tool`, `TOOLS`, `call_tool`) is otherwise unchanged and still Decided.

---

## 14. OpenAI Chat Completions for Milestone 5's text-only conversations

**Context:** Milestone 5 needed a concrete text-capable LLM to wire the
planner/retrieval/tool-calling loop against. User had a working
`OPENAI_API_KEY` already (used earlier this session), and `decisions.md` #5
already picked OpenAI for the later Realtime voice API (Milestone 7) — user
chose to keep one provider through both, though `architecture.md`'s
provider-resilience principle doesn't require that (`llm_client.py` is the
only file that touches the OpenAI SDK's response shape; the rest of
`conversation/loop.py` works against a provider-agnostic `LLMReply` type).

**Decision:** OpenAI Chat Completions API via the official `openai` SDK.
Model is configurable (`Settings.openai_model`, `OPENAI_MODEL` env var),
defaulting to `gpt-5.4-mini` — checked against the live API
(`client.models.list()`) rather than assumed, and confirmed to support
function-calling with a real test call before committing to it. Only the 3
real retrieval tools (`search_notes`/`get_note`/`related_notes`) are exposed
to the model during conversation; `create_session`/`finish_session`/
`summarize_session` are backend-orchestrated around the conversation, not
model-callable tools, so session lifecycle stays a backend decision.

**Status:** Decided (2026-08-10).

---

## 15. Mastery scope narrowed to conceptual understanding, not overall competence

**Context:** `pedagogy.md`'s "Illusion of competence from conversational
fluency" risk (conversational fluency is a bad proxy for durable/applied
learning) was flagged but never resolved into a concrete, honestly-scoped
goal — `vision.md`'s "current level per domain" language and the single
`mastery: float` field on `MasteryEstimate` (`tools_interface/models.py`)
both implicitly claimed to assess overall competence, which conversational
testing can't reliably do.

**Decision:** Recalibrate the system's stated goal across `pedagogy.md`,
`vision.md`, and `domain-model.md`: what conversational testing honestly
verifies is conceptual/declarative understanding (definitions, mechanisms,
distinctions between related ideas), not applied/practical competence
(solving novel problems, executing a skill under real conditions). Docs
updated to state this explicitly rather than leaving the risk flagged but
unaddressed. Code implication, not yet acted on: `MasteryEstimate.mastery:
float` is a single blended score and doesn't reflect this distinction —
flagged in `domain-model.md` as something to resolve before `estimate_mastery`
(Milestone 6) is actually implemented, rather than changing the schema now
ahead of a real consumer (the session planner) that should drive its
final shape.

**Status:** Decided (2026-08-10).

---

## 16. Session planner formalized as two explicit modes: automatic proposal vs. learner-directed topic

**Context:** `learning-engine.md` described the planner as if it always
decides the session unilaterally ("a planner decides the day's
objective..."), but the actually-implemented `create_session(topic: str,
...)` (Milestone 4, done) requires a topic — the reverse gap: docs implied
fully automatic, code only supports learner-directed. User asked to make
both paths explicit: the planner can either propose a session automatically
or build one around a topic the learner names.

**Decision:** `learning-engine.md` now documents two explicit modes,
automatic and learner-directed, both producing the same `SessionPlan` and
entering the same conversation flow — the difference is only in how the
objective/concepts get selected. Mode selection is a backend/orchestration
choice made before the conversation starts, consistent with `create_session`
being backend-orchestrated rather than model-callable (#14). Code
implication for Milestone 6: `create_session`'s `topic` parameter becomes
optional (`topic: str | None = None`), falling back to `recommend_review`'s
picks when omitted — added as an explicit sub-task under Milestone 6 in
`milestones.md` rather than left implicit inside "wire recommend_review back
into the planner."

**Status:** Decided (2026-08-10).

---

## 17. Milestone 6: SQLite persistence, resolved schemas, and where Progression logic lives

**Context:** Milestone 6 needed to turn `save_mistake`/`search_mistakes`/
`get_recent_mistakes`/`get_learning_profile`/`estimate_mastery`/
`recommend_review` from stubs into real logic, and two things #15/#16 had
flagged but not yet acted on needed resolving in the process, not deferred
again.

**Decisions:**
- **Persistence:** real SQLite via stdlib `sqlite3` (no new dependency),
  fulfilling #10 for mistake data specifically — decided now rather than
  keeping mistakes in-memory (Milestone 5's precedent for sessions) because
  the DoD ("a mistake made in one session visibly changes what the next
  session's planner chooses to review") only means something if it survives
  past a single process, and #10 already committed to SQLite for exactly
  this data two milestones ago. `mistakes/store.py`; `Settings.db_path`
  (default `data/mistakes.db`, already covered by the existing `*.db`
  gitignore entry). Connections are opened fresh per call, not cached — no
  new cache-clearing needed in `conftest.py`.
- **`MistakeEntry` gains `domain: str`** (`mistakes/models.py`) — missing
  before despite `get_recent_mistakes`/`get_learning_profile`/
  `estimate_mastery` all needing to filter/group by it. Inferred once per
  session, server-side, not asked of the model as a free guess: anchor
  note's frontmatter `domain:` → its first vault tag → `"general"`. Same
  inference now also sets the new `SessionPlan.domain` field
  (`sessions/models.py`).
- **`MasteryEstimate` resolved per #15's flag**: `mastery: float` renamed to
  `conceptual_understanding: float`, plus a new `mistake_count: int`. The
  count is the actual fix, not the rename alone — a `1.0` with
  `mistake_count=0` is machine-readably "no signal yet," not "proven solid."
  Formula: `1.0 - average(confidence of recorded mistakes for that
  concept)`, clamped `[0, 1]`, defaulting to `1.0` with zero mistakes
  (documented limitation: this conflates "never tested" with "solid,"
  inherent to a mistake-only memory model per `domain-model.md`'s own
  framing — not something this milestone can fully solve, only state
  honestly). `MasteryEstimate` itself moved from `tools_interface/models.py`
  into `mistakes/models.py` (see below — avoids a circular import, and it's
  mistake-derived data anyway).
- **Progression functions moved into `mistakes/service.py`**, out of
  `tools_interface/stubs.py` — corrects part of #13's "provisional...
  pending their own module" placement. They're entirely computed from
  mistake data, so once that data is real, co-locating the computation with
  it is simpler than inventing a separate module. (This move is also what
  necessitated moving `MasteryEstimate` alongside them: `mistakes/service.py`
  needs it, and `mistakes` importing from `tools_interface` while
  `tools_interface/__init__.py` imports from `mistakes` would be a real
  circular import, not just an style preference.)
- **`corrected` stays `False` at save time.** It means "the learner has
  since demonstrated they understand this," not "the tutor explained the
  right answer" — the latter happens for every saved mistake by design,
  which would make the field meaningless if it defaulted `True`. Nothing in
  this milestone re-verifies and flips it; that's a real, explicitly scoped
  gap for a future milestone (some "confirm previously-flagged concept is
  now solid" mechanism), not a bug.
- **`save_mistake`'s `domain` argument is model-supplied**, guided by the
  system prompt to echo the session's actual domain, not backend-injected.
  Backend-injecting it would need session-context-aware tool dispatch,
  which `tools_interface.call_tool`'s generic `handler(**kwargs)` dispatch
  doesn't support today and no other tool needs yet — worth building if a
  second real need appears, not speculatively now. Worst case of trusting
  the model here is a slightly-off domain string on one entry: low-stakes,
  correctable later.
- **`CONVERSATION_TOOLS`** (`conversation/loop.py`) gains `save_mistake`
  (required — this is the actual detection-wiring) and
  `get_recent_mistakes` (lets the model check a domain's known gaps at
  session start, strengthening the existing "revisit shaky concepts" prompt
  rule with real persisted data instead of only in-conversation memory).

**Validated end-to-end with real data**, not just unit tests: one real
session flagged and saved a genuine `Adam optimizer` mistake (confirmed by
querying the live SQLite DB directly, not assumed); `create_session(topic=None)`
immediately afterward proposed that exact concept as the day's session. See
`milestones.md` Milestone 6 for the full transcript excerpt.

**Status:** Decided (2026-08-10).

---

## 18. Milestone 7: Career functions read the whole profile, use the LLM for semantic matching, and their own module

**Context:** `summarize_skills_for_cv()`/`analyze_job_fit(job_description)`
needed real implementations reading `mistakes/service.py`'s
`get_learning_profile`.

**Decisions:**
- **`get_learning_profile`'s `domain` param made optional**
  (`domain: str | None = None`), consistent with `get_recent_mistakes`/
  `recommend_review`'s existing pattern — `None` means all domains, grouped
  by `(domain, concept)` rather than just `concept` (a concept name could
  in principle repeat across domains, e.g. "Overfitting" in both
  classical-ml and statistics — group correctly rather than assume
  uniqueness).
- **Stated plainly, not discovered-and-hidden:** the mistake-only memory
  model means `get_learning_profile` can only surface concepts with at
  least one recorded mistake — a concept never gotten wrong is invisible to
  it entirely. `summarize_skills_for_cv` therefore can't claim to be a
  comprehensive skill inventory; it describes *concepts tested and shown
  solid understanding of*, and says so explicitly in its own output when
  coverage is thin (empty-strengths case), continuing #15's honesty
  standard. **Confirmed against real usage, not just reasoned about in the
  abstract:** all 3 mistakes produced by real conversation sessions came
  back high-confidence (correctly — they were genuine, clear errors), so
  *none* crossed the 0.7 strength threshold from live conversation data
  alone — `summarize_skills_for_cv()` correctly returned its honest
  no-data message against real data before any strength existed. A fourth
  entry was added directly (not conversation-triggered) with a
  deliberately low confidence (0.15, simulating a minor/trivial slip) to
  also exercise and confirm the populated-strengths path against a real
  LLM call, which returned appropriately scoped CV language ("demonstrated
  understanding of optimizers through tracked review... during tutoring
  sessions" — not overclaiming production experience).
- **Both functions call the LLM** (`llm_client.chat_completion`, extended
  with an optional `tool_choice` param for `analyze_job_fit`'s forced
  structured output) — unlike Milestone 5's `summarize_session`, which
  deliberately stayed naive/non-LLM because it only needed literal
  substring matching against a small known concept list. Matching a job
  posting's free-form prose against tracked concepts is a genuinely
  different, open-ended semantic task naive keyword matching would do
  badly at; recognizing that difference (rather than applying the same
  "keep it naive" precedent everywhere by default) is the actual judgment
  call here. **Confirmed against a real posting**: the model correctly
  distinguished "topic touched but weak" (`Gradient descent`, `Adam
  optimizer`, `Turkish alphabet` — all real tracked entries with low
  conceptual_understanding) from "topic touched and strong" (`Optimizer`),
  folding the former into the gap description rather than forcing a false
  strength match — not hallucinated relevance.
- **New `career/` module** (`models.py`/`prompt.py`/`service.py`/`cli.py`),
  following Milestone 6's exact precedent for Progression: implement for
  real, move out of `tools_interface/stubs.py` into a real module.
  `JobFitAnalysis` moved from `tools_interface/models.py` into
  `career/models.py` (that file is now deleted — it held nothing else).
- **Structural fix, not an import-order workaround:** `llm_client.py`
  moved from `conversation/` to top-level `learning_os/llm_client.py`.
  `career/service.py` needing `chat_completion` created a real cycle
  (`tools_interface` → `career` → `conversation` (via `llm_client`) →
  `tools_interface`, since importing any submodule of `conversation` forces
  `conversation/__init__.py` to run first, which imports `loop.py`, which
  needs `tools_interface`) — fixed by recognizing `llm_client` is genuinely
  shared infrastructure now, not conversation-specific, so it shouldn't
  live nested inside a package only one of its two consumers belongs to.
  `to_openai_tools` (which only `loop.py` ever calls) moved into
  `conversation/loop.py` itself rather than travelling with the client.
- **Registry gained an internal-parameter convention:** both Career
  functions take an injectable `_chat_fn` (leading underscore) for test
  dependency injection, mirroring `conversation/loop.py`'s existing
  `chat_fn` pattern. Since these functions are registered tools, their
  parameters get auto-converted to JSON Schema (`decisions.md` #13's
  correction) — but a `Callable` parameter isn't JSON-Schema-representable,
  which surfaced immediately as a real `PydanticInvalidForJsonSchema` error
  on import, not a theoretical concern. Fix: `tools_interface/registry.py`'s
  `_schema_for` now skips any parameter whose name starts with `_` —
  a reusable convention for "internal, not model-facing" rather than a
  one-off special case for this parameter.

**Status:** Decided (2026-08-10).

---

## 19. Pedagogy gate (per `roadmap.md`, before Milestone 8/voice): GO, with two logged non-blocking notes

**Context:** `roadmap.md`/`pedagogy.md` both gate voice work (Milestone 8)
on re-checking `pedagogy.md`'s realistic goals against everything built
across Milestones 1–7 before sinking effort into realtime audio on top of
a loop that hasn't been checked. Milestone 5's own pedagogy check-in
already did a first-pass version of this (3–4 sessions, found and fixed one
real correction-drift gap); this gate reviews more broadly across all ~7
real sessions run since (M5–M7), asks for an explicit decision, not just
another check-in note.

**Review, against `pedagogy.md`'s four "realistic goals" criteria:**

- **Does the agent actually test recall, not just discuss? — Yes,
  consistently, across every real session run so far.** Every session
  opened with a question, not a lecture. Real corrections observed:
  `Adam optimizer` ("just faster gradient descent" → corrected with real
  note wording, twice across M5 and M6 validation runs), `Turkish alphabet`
  (three separate wrong claims corrected in-turn across two different real
  runs, each grounded in the note's actual letter count/pronunciation
  facts), `Gradient descent` ("always finds the global minimum" → corrected
  immediately, *and* the session's closing explicitly circled back to that
  exact shaky point before wrapping — rule 6, "revisit shaky concepts,"
  working exactly as designed, not just as a hope). The one real gap found
  (Milestone 5: a wrong claim hedged as "...right?" could slide by
  uncorrected) was fixed in `prompt.py` and re-verified against the *same*
  failing case, not just assumed fixed.
- **Conceptual understanding, not overall competence — honored in what the
  system actually outputs, not just in the docs.** Real
  `summarize_skills_for_cv` output: "Demonstrated understanding of
  optimizers *through tracked review*... *during tutoring sessions*" — not
  "proficient in" or "experienced with." The scoping ADR #15 asked for
  shows up in real generated text, not only in `domain-model.md`'s prose.
- **Consistency over the baseline — not yet assessable, correctly not
  being forced.** All real sessions so far are agent-run validation, not
  longitudinal personal usage; `pedagogy.md` itself says this needs usage
  history an MVP won't have yet. Nothing to report here is itself the
  correct state at this stage — flagging it as still open, not silently
  skipping it.
- **Don't chase retention metrics prematurely — correctly not attempted.**
  Validation stayed behavioral (is it testing recall) throughout, per
  `pedagogy.md`'s own instruction.

**Two non-blocking notes, logged rather than silently dropped:**

1. **Cross-domain interleaving isn't actually implemented.**
   `pedagogy.md`'s "Cross-domain breadth vs. depth" risk says interleaving
   only helps "if the retrieval and planning layers actually mix domains
   rather than defaulting to single-topic sessions" — checked against real
   behavior, not assumed: `create_session("Gradient descent")` returns
   `['Gradient descent', 'Adam optimizer', 'algorithm', 'ANN',
   'backpropagation']` — every concept from the same neighborhood,
   `related_notes`' 1-hop expansion never leaves the anchor's domain in
   practice. `vision.md`'s cross-domain ambition and the current planner's
   naive single-topic-anchor heuristic (Milestone 4, still a "v1, doesn't
   need to be smart" implementation) don't match yet. Not a recall-testing
   problem (that's solid, per above) and not something voice work makes
   worse — a session-planner quality gap, worth a future backlog item
   (interleave a second, unrelated domain's due-for-review concept into a
   session rather than only expanding the anchor's own neighborhood), not
   a blocker for Milestone 8.
2. Carried forward from Milestones 6–7, unchanged: `MistakeEntry.corrected`
   never flips `True`; `save_mistake`'s `domain` is model-supplied, not
   backend-verified.

**Decision: GO.** Text-only pedagogical foundation (recall-testing,
honest scope, mistake-memory feedback loop) is solid enough, checked
against real usage rather than assumed, to build Milestone 8's voice
integration on top of. Neither non-blocking note above is a recall-testing
defect — they're scoped, known limitations, not silently-accepted risk.

**Status:** Decided (2026-08-11).

---

## 20. Milestone 8: use the SDK's built-in Realtime client, flat tool shape, text-input validation, M8/M9 scope split

**Context:** `roadmap.md` step 8 needed a working OpenAI Realtime API
integration: connect, configure a session, wire the tool contract into its
function-calling shape, handle voice/modalities/barge-in.

**Decisions:**
- **Use `openai`'s built-in `client.realtime.connect(model=...)`**
  (already present in the installed SDK, 2.53.0 — confirmed by reading
  `openai/resources/realtime/realtime.py` and `openai/types/realtime/*`
  directly, not assumed) rather than hand-rolling WebSocket code the way
  `Language-Lab/realtime-test/index.js` does. Gives a typed async
  connection (`connection.session`/`.response`/`.input_audio_buffer`/
  `.conversation.item`, `async for event in connection`) — eliminates most
  of the protocol-level risk a raw implementation would carry.
  `Language-Lab`'s script remained the reference for the *audio pipeline*
  only (PipeWire echo-cancel + `parec`/`paplay`), ported to Python via
  `asyncio.create_subprocess_exec` in `realtime/audio.py` — confirmed this
  environment actually has that stack and real audio hardware
  (`pactl list short sinks/sources`) before relying on it.
- **The Realtime API's function-tool shape is flat** —
  `{"type":"function","name":,"description":,"parameters":}` — unlike Chat
  Completions' nested envelope (`conversation/loop.py`'s `to_openai_tools`).
  New `realtime/tools.py:to_realtime_tools` handles this envelope
  specifically; confirmed via `RealtimeFunctionToolParam` before writing
  any code, and confirmed again live (`session.updated`'s `tools` echoed
  back with real `name` attributes, not dict keys — required an attribute-
  access fix during validation, not a design change).
- **`serialize_for_json`/`to_json` extracted** from `conversation/loop.py`
  into top-level `learning_os/serialization.py` — both the text and
  realtime loops need to turn a tool result (a pydantic model or list of
  them) into a JSON string for their respective wire formats. Pure
  extraction, no behavior change (`test_conversation_loop.py` passed
  unchanged after).
- **Scope split from Milestone 9, stated explicitly**: `REALTIME_TOOLS =
  ["search_notes", "get_note", "related_notes"]` only — `save_mistake`,
  `get_recent_mistakes`, `finish_session`, `summarize_session`, and
  transcript recording are *not* wired into the realtime loop.
  `roadmap.md` already phases this as Milestone 9's "port the full session
  loop... from text to voice" — Milestone 8 stays a protocol/tool-calling
  proof, not a feature port, so it doesn't overlap M9's explicit task.
- **Validation used text input, not real human speech** — stated as a
  real constraint, not glossed over: nothing about this milestone lets an
  AI assistant produce genuine spoken audio input or perceive real speaker
  output. The Realtime API accepts text (`conversation.item.create` with
  `input_text`) in the same live session while still producing real audio
  *output*, so the protocol/tool-calling/audio-generation path got a real
  end-to-end check without needing a human. Confirmed live: a real
  `search_notes` → `get_note` tool chain (the model chose to call both
  before answering, unprompted), a real transcript ("Gradient descent is
  an optimization algorithm... Now, how would you explain what the
  gradient is?" — the *same* teacher-style prompt rules from
  `conversation/prompt.py` carried over correctly, including asking a
  follow-up rather than just answering), and 477,600 bytes of real PCM16
  24kHz audio, verified as a valid WAV (not just assumed non-empty).
  Separately, confirmed the `pactl`/`parec` subprocess plumbing itself
  spawns and captures real bytes (echo-cancel module loads, mic captures,
  clean unload verified via `pactl list` afterward showing no leftover
  virtual devices) — not a substitute for a real spoken exchange, just
  confirmation the mechanism Milestone 9 depends on isn't broken. A true
  human-voice round trip is Milestone 9's explicit "run at least 3 full
  voice sessions," or something to try directly now since real hardware is
  present (`uv run learning-os-voice`).
- **Barge-in improves on the reference script**: on
  `input_audio_buffer.speech_started` while a response is in progress,
  `realtime/loop.py` calls `connection.response.cancel()` (stops server-
  side generation) *and* `speaker.restart()` (cuts local playback) —
  `Language-Lab`'s script only did the local-playback half.
- **Config**: `openai_realtime_model` (default `gpt-realtime-mini`,
  verified against the live model list before trusting it, same discipline
  as #9/#14) and `openai_realtime_voice` (default `marin` — the SDK's own
  docstring recommends `marin`/`cedar` for best quality).

**Status:** Decided (2026-08-11).

---

## 21. Per-session transcript + tool-call log for the voice loop (follow-up to Milestone 8)

**Context:** User actually ran `learning-os-voice` for real and asked
whether there was any way to review a session's transcript or which tools
got called — there wasn't. `realtime/loop.py` printed live status
(`[listening...]`, spoken transcript deltas) but never recorded anything,
and never printed tool-call activity at all (an oversight, not a documented
scope decision, unlike transcript *persistence into the domain model*,
which is genuinely Milestone 9's job).

**Decision:** New `realtime/session_log.py`'s `SessionLog` — a plain-text,
timestamped, per-session log at `logs/<session_id>.log` (relative,
gitignored, mirrors `data/mistakes.db`'s convention), recording session
start (domain/objective/concepts), each user/assistant turn, tool calls
(name, arguments, full output), and errors. `realtime/loop.py` also now
prints tool-call activity live, not just to the file. Explicitly **not**
the same thing as Milestone 9's `record_turn`/`summarize_session` wiring —
this is a local human-readable convenience log, not domain-model
persistence; Milestone 9 still needs to do its own job when it lands.

Side effect worth recording: creating a real `backend/.env` (to fix the
user's `vault_path` config error) exposed a fragile test —
`test_health_reports_ok_without_config` assumed no `.env` file existed on
disk to prove the "no config" path, which broke the moment a real one did.
Fixed by running that test from an empty `tmp_path` directory
(`monkeypatch.chdir`) so it's isolated from real developer-machine state,
not by deleting the `.env` file it was implicitly depending on the absence
of.

**Status:** Decided (2026-08-11). Still in force; one path changed since —
the module moved to `learning_os/session_log.py` (top level, not under
`realtime/`) in **#47**, when text sessions started writing through the
same log.

---

## 22. Milestone 9: real voice parity confirmed for correction/planning; a genuine, evidence-based gap for mistake persistence, documented not silently accepted

**Context:** Milestone 9 ported the rest of the text loop onto voice —
`TUTORING_TOOLS` (shared with text, closing a drift risk where
`realtime/loop.py`'s tool list had gone stale after Milestone 6 added
`save_mistake`/`get_recent_mistakes` to text but not voice), `record_turn`
transcript recording, and `finish_session`/`summarize_session` in the
event loop's `finally` block. Deliberately did not replicate text's
`END_SESSION_NUDGE` mechanic — no clean signal channel exists for it in
voice without real added complexity, and it's not filling a real gap: the
system prompt's rule 6 ("circle back to shaky concepts") already fires
proactively, confirmed directly in real Milestone 6 transcripts before
this milestone even started.

**Real validation, 5 real sessions total (3 required + 2 diagnostic):**

- **Full parity confirmed**: conversational mistake correction, 4/4 —
  every deliberately wrong claim got caught and corrected in-turn,
  grounded in real note content, matching text's behavior exactly.
  Transcript recording → real `SessionSummary` output. Automatic mode
  (`topic=None`) correctly called `recommend_review()` and picked
  `Turkish alphabet` — the actual weakest tracked concept — confirming
  Milestone 6's planner-feedback loop works identically when driven
  through voice, not just text.
- **Real gap found, not fixed, documented instead**: `save_mistake` never
  fired — confirmed via direct SQLite row-count check (not assumed) across
  **4 separate real attempts**: the original prompt, a substantially
  strengthened "mandatory, not optional" rewrite of rule 3, and tested
  against both `gpt-realtime-mini` and the full `gpt-realtime` model —
  same null result every time. The same instructions reliably triggered
  `save_mistake` via Chat Completions (text mode, Milestones 6–7). This
  looks like a genuine Realtime-API characteristic — plausibly that
  audio-generating models deprioritize "side-effect" tool calls (not
  needed to answer the user in the moment) in favor of continuous spoken
  flow — not something two targeted prompt/model fix attempts could
  resolve. **User decision: document as a known, unresolved limitation
  rather than pursue a backend-triggered heuristic nudge now** (uncertain
  payoff against what may be a model-level tendency, more open-ended real
  API cost). The strengthened rule 3 wording stays (a strictly clearer
  instruction, harmless for text mode where it already worked, may help
  future realtime model versions or real spoken-audio input rather than
  the text-input validation substitute used here).

**Practical consequence, stated plainly**: mistakes made and corrected in
a real spoken session are *not* currently being persisted to
`mistakes.db`, so they won't inform `recommend_review`/`estimate_mastery`
the way a text session's mistakes do. Voice sessions today: real teaching
loop, not yet a real memory loop. This is the concrete scope of "not full
parity" — everything else checked out identical to text.

**Status:** Decided (2026-08-11), superseded 2026-09-11 by **#64**. The
diagnosis in this entry holds — the tool genuinely never fires — but the
resolution ("document as an unresolved limitation") no longer stands. #64
establishes that the fix is not a better prompt, a different realtime
model, or a backend nudge, but removing the model from the persistence
path entirely. Read #64 before treating this gap as open-ended.

---

## 23. Milestone 10: import Language-Lab mistakes as real `MistakeEntry` rows, not a read-only adapter

**Context:** `milestones.md` explicitly asked for a logged decision:
read `Language-Lab`'s tracked files (`ROADMAP.md`/`MISTAKES.md`/
`PRACTICE_LOG.md`) directly, or build an adapter into this project's own
`domain-model.md` schema. My first pass (during planning) concluded
"read directly, never convert" — `Status: Active/Watching/Resolved` and no
per-entry timestamp don't map cleanly onto `MistakeEntry`'s typed
`confidence: float`/`timestamp: datetime`, and forcing it seemed like
fabricating precision the source data doesn't have.

**The user pushed back, correctly, and the decision reversed before any
code was written**: the Language-Lab data that exists today is test
entries, not real accumulated practice history — nothing precious to
preserve exactly-as-is. Treating it as a permanently-separate read-only
lookup would throw away real value a conversion gives for free: imported
as real `MistakeEntry` rows, language mistakes compete in the *same*
`recommend_review` scheduling as vault-domain mistakes, and become visible
to Career/CV coaching (`get_learning_profile`) — neither of which a
read-only adapter provides. This also matches `decisions.md` #7's actual
stated intent better than my first pass did: "Language-Lab gets
integrated... rather than rebuilt from scratch," meaning its separate
mistake-tracking is meant to be *absorbed*, not kept parallel forever.

**Decision**: `language/importer.py` imports `MISTAKES.md` into
`mistakes.db` via the existing, unmodified `save_mistake` (domain = the
language name, lowercase). Mapping, agreed with the user as reasonable-for-now
("applies for knowledge no matter the domain," not language-specific,
free to revise later):
- `confidence`: `Active → 0.7`, `Watching → 0.4`, `Resolved → 0.1`.
- `severity`: `seen_count >= 2 → "moderate"`, else `"minor"` — a real
  signal already in the source data (a pattern confirmed twice is more
  entrenched), not invented.
- `corrected` stays `False` for all imports (including `Resolved` ones) —
  deliberately not threading a way to override `save_mistake`'s existing
  behavior, since `corrected` doesn't feed `estimate_mastery`'s math today
  (only `confidence` does — `decisions.md` #17); a `Resolved` entry's low
  confidence (`0.1`) already produces a correctly-high
  `conceptual_understanding` without it.
- Idempotent by design: checks `get_learning_profile(domain=language)` for
  an existing same-named concept before inserting, so re-running as
  Language-Lab's files change over time is always safe, not a one-shot
  migration.
`ROADMAP.md` (syllabus/coverage status) and `PRACTICE_LOG.md` (session
narrative) stay live reads via `get_curriculum`/`get_language_profile`'s
`recent_practice` field — genuinely not mistakes, no schema conflict, no
reason to force them into a typed store.

**Known limitation, flagged rather than fixed or silently ignored**:
`sessions/service.py`'s `_infer_domain` derives domain from the vault's
generic `#languages` tag (confirmed: the vault's own `CLAUDE.md` tags
*every* language with one shared tag, not per-language), so a *new*
mistake caught during a vault-triggered session (e.g.
`create_session("Turkish alphabet")`) lands in `domain="languages"`, not
`domain="turkish"` — it won't automatically join the same bucket this
import created unless the model happens to pass a specific language
string to `save_mistake` on its own. Fixing `_infer_domain` to detect a
specific language is real, separate work, out of this milestone's scope —
noted honestly, not patched over.

**Validated for real, not assumed**: `uv run learning-os-language-import`
against the actual `mistakes.db` imported exactly 6 English entries (the
only language with real data), confirmed idempotent (0 imported on
re-run). `recommend_review()` with no domain filter afterward returned
language concepts interleaved with vault-domain ones by weakness, proving
the "same scheduling loop" claim isn't theoretical. A real conversation
session (inspecting `state.messages` directly, not inferring from prose)
confirmed the model actually called `get_language_profile("English")` and
`get_curriculum("English")`, and the real imported data (the "make +
object" pattern, "Grammar Precision — In progress") directly shaped its
opening question.

**Status:** Decided (2026-08-11).

---

## 24. Milestone 11: MCP server as a generic, thin transport layer over `tools_interface.TOOLS`

**Context:** `mcp.md` scopes this milestone explicitly: "a thin transport
layer over the same `tools.md` function contract, not a separate
interface to design and maintain." The official `mcp` Python SDK is at
major version **2.0.0** — my own recollection of its API (`FastMCP`,
decorator-based registration) predates that major bump and was treated as
unverified going in, the same discipline Milestone 8 used for the
Realtime SDK. Checking the actually-installed source (not memory)
confirmed there is no `FastMCP` in 2.0.0 at all: the real API is
`mcp.server.MCPServer`, constructed with `name=`/`description=`, with an
`add_tool(fn, name=, description=)` method that introspects a real
callable's signature via `inspect.signature(fn, eval_str=True)` rather
than taking an explicit JSON-schema parameter.

**Decision:** `mcp_server/server.py` builds one `MCPServer` and registers
all 18 `tools_interface.TOOLS` entries in a single generic loop over
`TOOLS.items()` — not 18 hand-written wrappers. Each registered callable
is a thin `wrapper(**kwargs) -> call_tool(name, **kwargs)`, routing every
call through the existing, unmodified dispatcher. Per-tool special-casing
would have violated `mcp.md`'s "no new logic" framing directly, so the
loop being fully generic is the actual test of whether the design held,
not just a style preference. All 18 tools — including the two still-stub
functions (`retrieve_vocabulary`, `get_learning_statistics`) — are
exposed identically; a client calling a stub gets a real
`is_error=True` MCP result carrying the `NotImplementedError` message,
not a silently faked success or a filtered-out tool list. Runs over
**stdio** (`run(transport="stdio")`), the transport Claude Desktop/Code
actually use for locally-configured servers, not the HTTP/SSE variant
meant for remote servers.

**Real bug found and fixed, not designed around in advance:** two tools
(`summarize_skills_for_cv`, `analyze_job_fit`, from `career/service.py`)
take an internal `_chat_fn` parameter — a leading-underscore test-injection
hook that `tools_interface/registry.py`'s own schema generation already
excludes. MCP's `func_metadata()` raises `InvalidSignature` on *any*
leading-underscore parameter, rejecting the whole function outright. Fix:
`_public_wrapper()` computes the handler's real signature via
`inspect.signature(handler, eval_str=True)`, filters out
underscore-prefixed parameters, and sets the plain `wrapper`'s
`__signature__` attribute to the filtered result — `inspect.signature()`
(and therefore MCP's own introspection) respects a manually-set
`__signature__` directly. Applied uniformly to all 18 tools rather than
special-cased to the 2 affected ones, keeping the registration loop
generic.

**Validated for real, not assumed:** two independent real-protocol paths,
both via the SDK's own `ClientSession` (not a hand-rolled fake):
(1) `InMemoryTransport` — real server + real client speaking the real MCP
protocol over in-process streams, used for the offline pytest suite
(`tests/test_mcp_server.py`): confirms all 18 tools list with matching
descriptions, a real `search_notes` call against a synthetic vault
round-trips correctly serialized data, and `get_learning_statistics`
surfaces as a real MCP error, not a swallowed exception.
(2) A genuine OS subprocess: `stdio_client` spawning the actual
`uv run learning-os-mcp` entrypoint against the real vault
(`~/Documents/Obsidian-Digital-Brain`) and the real `mistakes.db` —
`search_notes("graph")` returned the real vault note, `get_recent_mistakes`
returned real imported mistake data from `decisions.md` #23's Language-Lab
import. This is the same DoD scenario `mcp.md` names ("what did I get
wrong on graph algorithms last week," asked from outside the voice app),
exercised end-to-end over the actual transport a secondary client would
use, not simulated.

**Status:** Decided (2026-08-11).

---

## 25. System prompt rule 10: disclose ungrounded concepts at the moment of quizzing, not on casual tangents

**Context:** Rule 5 already instructs the model to ground sessions in real
vault content via `search_notes`/`get_note`/`related_notes`, but nothing
tells it what to do when those tools come back empty for a concept — it
could silently answer from training data with the same confident tone as a
grounded answer, indistinguishable to the learner. Two concrete risks
this create: (1) no honesty signal when a learner asks about something
genuinely outside the vault, and (2) if the model then quizzes on and
corrects that ungrounded concept, a `save_mistake` call could log a
mistake whose `concept` doesn't match any real vault note title (violating
rule 3's own stated expectation), polluting `recommend_review`/
`estimate_mastery`/Career-coaching data with untraceable entries.

**Considered and rejected: disclosing on every ungrounded utterance.**
Flagging *any* topic outside the vault — including casual tangents ("how
does this compare to RMSProp?") — was rejected as real, not hypothetical,
friction: it conflicts with rule 4 (short, conversational, no lecturing)
and rule 8 (open naturally), and `pedagogy.md`'s own "friction risk"
section names exactly this failure mode — anything that makes the tool
feel naggier works against consistency of use, the metric the project's
own docs identify as the most realistically measurable early win. It would
also surface false positives often, since `search_notes` is naive
keyword/token scoring (`decisions.md` #12, no embeddings) — a real vault
note can fail to surface on off-phrasing, which would make the disclaimer
fire on content that does exist and teach distrust of the flag itself.

**Decision:** scope the check narrowly. New rule 10 in `prompt.py`: only
disclose when the model is about to *quiz* (test recall on) a concept —
not during casual discussion — and `search_notes`/`get_note` returned
nothing real for it. This is exactly the case where a false "verified"
signal would corrupt tracked data, so it's where the honesty cost is
worth paying; casual tangents don't get logged as mistakes either way, so
they don't need the disclaimer. Also added: never call `save_mistake` for
a concept flagged this way, closing the rule-3 concept-matching gap
directly rather than relying on the model to notice the conflict itself.

**Status:** Proposed (2026-08-12) — implemented in `prompt.py`, offline
test suite passes (128 tests, wiring-level only — nothing here exercises
real model behavior). Not yet validated against a real conversation the
way Milestone 5's pedagogy rules were (`decisions.md` entries for M5/M9
both required a real transcript showing the rule actually fires before
being called Decided). Needs: a real session where the learner raises a
concept genuinely absent from the vault mid-session, checked via
`--debug`/the session log to confirm `search_notes` actually returned
empty and the model disclosed rather than answered silently.

---

## 26. System prompt rule 11: require an applicative follow-up, not just a correct definition

**Context:** `pedagogy.md`'s own "Realistic goals" section already names this
as an explicit, accepted scope limit: the system verifies "conceptual
understanding... not whether \[the learner is] skilled at applying it
under real, unscripted conditions." Discussed with the user via a YouTube
video summarizing a popular (not peer-reviewed) taxonomy of thinking
modes — critical, abstract, applicative, systematic, associative,
convergent, divergent, lateral, holistic. Cross-checking that taxonomy
against the current prompt (`prompt.py`) showed the system exercises
essentially two of the nine (critical thinking via rule 2's
correct-or-not check; convergent thinking via the same recall-and-confirm
loop) and nothing that tests **applicative** thinking specifically —
transferring a correctly-recalled principle to a new situation. That gap
matches `pedagogy.md`'s own stated limitation exactly, which is what
made it worth acting on rather than treating as a novel claim from an
unvetted source.

**Explicitly not treated as evidence:** the video's framework is a
popular self-development taxonomy, not cited research — unlike
`pedagogy.md`'s own mechanisms (retrieval practice, spacing, generation
effect, desirable difficulty, interleaving), which are traceable to real
learning-science findings. It's used here only as an organizing lens that
happened to point at a gap the project's own docs had already flagged,
not as a new evidence source the design now depends on. The taxonomy
itself is logged as vault note `Modes of Thinking.md` (tagged
`#transconcept`, matching how the vault already tags cross-domain
recurring ideas like `Heuristic.md`) for the user's own reference — that
note is knowledge-base content, not something the system reads at
runtime.

**Decision:** new rule 11 in `prompt.py`. Once the learner correctly
explains a concept, the model must follow up at least once with a novel
scenario requiring application before treating the concept as covered —
not simply moving to the next item after a correct definition. Scoped as
a universal rule (not domain-gated) since applying a concept to a new
case is a generically useful check across every domain this project
covers, not a language-specific or ML-specific concern.

**Status:** Proposed (2026-08-12) — implemented in `prompt.py`, offline
test suite passes (131 tests, wiring-level only). Not yet validated
against a real conversation, same bar as rules 10 (`decisions.md` #25)
and the Milestone 5/9 pedagogy rules before them. Needs: a real session
where the learner gives a correct definition, checked (via `--debug`/the
session log or the transcript itself) for whether the model actually
poses an application scenario before moving on, rather than accepting the
definition and pivoting straight to the next concept.

---

## 27. Fix `parse_roadmap` truncating soft-wrapped status lines

**Context:** `language/loader.py`'s `parse_roadmap` matched `ROADMAP.md`
one physical line at a time via `ROADMAP_LINE_RE`. Real roadmap files
soft-wrap long status text onto an indented second line (e.g. `- 1.
Grammar Precision — In progress (adverb/adjective complement pattern` /
`  surfaced 2026-08-02)`) — the continuation line doesn't match the
`- N.` entry pattern, so it was silently skipped, truncating the status
mid-sentence with an unclosed parenthesis. Harmless while `get_curriculum`
was optional context for the model to glance at; became a real problem
once `decisions.md` #26/`sessions/service.py`'s planner fix started using
that output directly as `plan.concepts` in the system prompt.

**Decision:** `parse_roadmap` now tracks the current entry while
iterating and merges any indented, non-empty line following a matched
entry into that entry's status text, flushing on the next `- N.` match or
a blank/unindented line. Verified against the real English `ROADMAP.md`:
`create_session("ENGLISH ROADMAP")` now produces complete, unclosed-paren-free
concept strings.

**Status:** Decided (2026-08-12) — 133 tests pass, including two new
cases (`test_language_loader.py`): joining a soft-wrapped continuation,
and confirming an unindented trailing paragraph after the list doesn't
get merged in. Verified against real data, not just the synthetic
fixture.

---

## 28. Rule 10 refined: Language-Lab-sourced concepts are grounded, not vault-ungrounded

**Context:** First real session with `--debug` on since #25/#26 shipped
(topic "English"). Real, useful evidence: the planner fix (#26) worked —
the opening question came from a curriculum-sourced concept (`Vocabulary
Precision & False Friends`), not a generic vault note title — and rule 10
fired for the first time ever, disclosing honestly when asked for an
example. But the transcript also showed *why* it fired: the model called
`get_note` using the mistake-tracking label itself
(`'"capacities" used where "capabilities" is meant'`) as if it were a
vault note title. Confirmed against the real vault — no such note exists,
never will, because that label comes from `mistakes.db`/Language-Lab, not
the vault. So the `null` and the resulting "I don't have notes on that in
your vault" were technically true but misleading: the same session had
just opened by citing this *exact* tracked pattern via
`get_recent_mistakes`. Rule 10 (and rule 5, which pushes toward vault
grounding in the first place) were written assuming every "concept" is
vault-shaped — the planner fix in #26 broke that assumption on purpose,
and neither rule was updated to know the difference.

**Decision:** rule 5 now names the source explicitly per domain type —
vault tools for vault-anchored domains, rule 9's Language-Lab tools for
language domains — and states plainly that a curriculum/mistake label was
never going to match a vault note, so don't try. Rule 10 gets an explicit
carve-out: concepts already grounded via `get_language_profile`/
`get_curriculum`/`get_recent_mistakes` are real tracked data, not
vault-ungrounded, and shouldn't trigger the disclosure or a `get_note`
lookup at all.

**Status:** Proposed (2026-08-12) — same bar as #25/#26: this specific
wording hasn't been re-run against a real conversation yet. The
underlying honesty *mechanism* rule 10 implements is validated (it fired
correctly, on real evidence, in the session that exposed this gap) — but
this exact refined wording needs its own real check: a future English/
Language-Lab session should confirm the model no longer calls `get_note`
on a curriculum/mistake label, and doesn't disclose a vault gap for
concepts it already has real tracked data on.

---

## 29. Rule 1 amended: stop reformulating "how would you explain X" after the learner says they don't know

**Context:** Same real transcript that produced #28. After the learner
said "I really don't know the difference" between capacities/
capabilities, the model asked a reworded version of the same question
("in a sentence about an AI, would you say...") instead of explaining.
When the learner then explicitly asked "can you give an example to
distinguish the two?", the model still hadn't explained by the point the
transcript ended. User feedback, directly: this is "limiting and
honestly frustrating," and correctly identified the mechanism — rule 1
said "ask before you explain," full stop, with no exit condition for a
learner who has already told you they don't know. Retrieval practice (the
evidence `pedagogy.md` cites for ask-before-tell) only strengthens
material already encoded; it has nothing to operate on when the learner
has zero prior exposure to a specific vocabulary distinction. Continuing
to probe past an honest "I don't know" isn't testing recall, it's just
friction — and the user's broader point holds: vocabulary distinctions
especially can't be reasoned out from first principles the way a
mechanism (gradient descent, Adam) sometimes can; forcing guesswork at
an arbitrary word pair doesn't teach anything a direct explanation
wouldn't teach faster and more honestly.

**Decision:** rule 1 now treats "ask before tell" as one attempt, not a
loop. The first time the learner directly signals they don't know, the
model must stop reformulating and give a short, direct explanation
(ideally with a contrasting example) instead. Scoped as universal
(applies to any domain, not just language/vocabulary) since the
underlying problem — forcing production from someone with nothing to
produce from — isn't specific to vocabulary, though vocabulary is named
explicitly as the clearest case, per the user's own framing.

**Status:** Proposed (2026-08-12) — implemented in `prompt.py`, offline
suite passes (133 tests, wiring-level only). Needs a real re-run of a
similar scenario (a genuine "I don't know" on something the learner has
no prior exposure to) to confirm the model actually explains after one
signal instead of continuing to probe, same bar as #25/#26/#28.

---

## 30. Rule 5 amended: word-level vocabulary doesn't require a note or tracked entry to exist

**Context:** #29 fixed the *looping* symptom (ask-before-tell with no
exit), but the user pushed further, correctly identifying a second,
separate bug underneath it: rule 5 still framed grounding as something
every concept needs before the model can talk about it — a note for
vault domains, a Language-Lab entry for language domains. That's the
wrong model specifically for word-level vocabulary. In the user's own
words: "the vault's intention is never to be filled as if it was a
dictionary," and Language-Lab's tracked mistakes are only the subset of
vocabulary that has already surfaced as an error, not the full space of
words a learner might ask about. Requiring retrieval before explaining a
specific word pair means either (a) the model stalls or discloses a gap
for something it can already explain correctly from general knowledge, or
(b) the vault would need to grow a dedicated note per word to satisfy the
rule — exactly the "endless notes... to revolve around one word" the user
flagged as absurd. Distinct from #28: #28 fixed *disclosing* a false gap
for concepts genuinely already tracked elsewhere; this fixes the prior
assumption that word-level vocabulary needs to be tracked anywhere at all
before it can be explained.

**Decision:** rule 5 now states explicitly that it governs the session's
overall concepts, not every specific word raised inside one — a
vocabulary distinction doesn't need a note or tracked entry to exist
first; general language knowledge is the expected source for those, and
the model should explain directly rather than trying to retrieve or
disclose a gap. Rule 10 needed no further change: it was already scoped
to vault-anchored concepts only (per #28), so it was never firing on
language-domain vocabulary in the first place — the gap was entirely in
rule 5's implicit "ground everything" framing.

**Status:** Proposed (2026-08-12) — offline suite passes (133 tests).
Needs a real re-run: a fresh, previously-untracked vocabulary question in
a language session should get a direct explanation with no retrieval
attempt and no "I don't have notes on that" disclosure, same bar as
#25/#26/#28/#29.

---

## 31. Session planner: language-specific domain inference and curriculum-sourced concepts

**Context:** User reported a real, concrete pedagogy complaint: an
automatic-mode session opened by asking "how many letters does Turkish
have," which felt irrelevant to actually learning a language. Diagnosis,
via `--debug`: two stacked bugs. (1) `_infer_domain` derived domain from
a vault note's generic `#languages` tag rather than the specific
language, so a Turkish mistake was tagged domain `languages` — meaning
`get_language_profile("Turkish")`/`get_curriculum("Turkish")` could never
see it, and vice versa (this is the gap `decisions.md` #23 had already
named but never fixed). (2) `create_session`'s anchor+`related_notes`
heuristic treats every vault note title as an equally valid quiz target,
with no way to distinguish a reference note (`Turkish alphabet.md` — a
letter chart) from an actual practicable concept.

**Decision:** `_infer_domain` (`sessions/service.py`) now checks the
anchor note's title against the four tracked languages (`LANGUAGES`,
moved to `language/service.py` so both modules can share it) before
falling back to the generic tag. `create_session` sources `plan.concepts`
from `get_curriculum(language)` when real structured curriculum data
exists for that language, falling back to the original vault
anchor+`related_notes` heuristic when it doesn't (an honest "nothing
tracked yet" state, not a bug — Turkish's `ROADMAP.md` is still
unstructured prose as of this writing).

**Status:** Decided (2026-08-12) — validated twice over: structurally,
against real vault + Language-Lab data (3 new tests in
`test_sessions_service.py`; confirmed via direct script that
`create_session("Turkish alphabet")` now resolves `domain="turkish"`, and
`create_session("ENGLISH ROADMAP")` sources concepts from real curriculum
status); and behaviorally, in the real "English" session that later
exposed #28's finding — the opening question was genuinely
curriculum-sourced (`Vocabulary Precision & False Friends`), not a
generic vault note title. **Note:** implemented and tested earlier in
this same working session but not logged here at the time — added
retroactively while setting up `backlog.md`, per this doc's own rule that
every nontrivial choice gets an entry.

---

## 32. Real spaced-repetition scheduling for `recommend_review`

**Context:** First item off `backlog.md`'s improvement-ideas list.
`recommend_review` ranked purely by `1 - average(confidence)` — the
single worst-understood concept, globally, forever — despite
`MistakeEntry.timestamp` being recorded on every `save_mistake` call and
never read anywhere. `pedagogy.md` already claims spaced repetition is
implemented ("a spaced-repetition scheduler in different clothing"); it
wasn't, in the one place that actually drives what gets reviewed.

**Decision:** naive v1 interval model — `_review_interval_days` maps
understanding linearly onto 1–14 days (poorly understood → reviewed
again almost immediately; well understood → long gap). `_overdue_ratio`
divides real elapsed time by that interval: >1 means overdue, <1 means
not due yet, and the ratio itself (not a due/not-due split) is the sort
key, so a long-overdue well-understood concept can still outrank a
barely-overdue poorly-understood one — real spaced-repetition semantics,
not just "worst score wins." Concepts tied on urgency (most commonly:
several mistakes saved in the same real session, seconds apart) fall back
to raw understanding, worst first — the previous ranking, now demoted to
a tiebreak rather than the primary signal. `recommend_review` still
returns every tracked concept, just reordered — no filtering to
"due-only," so automatic-mode session planning doesn't start erroring
just because nothing is strictly overdue yet.

**Real bug caught during implementation, not just in review:** the first
version used raw (unrounded) elapsed time in the ratio. Two mistakes
saved seconds apart — the ordinary case, e.g. several corrections in one
session — got near-zero but essentially random relative orderings from
wall-clock/floating-point noise, which flipped the sign of an existing
passing test (`test_recommend_review_sorts_worst_first`) nondeterministically
between runs. Fixed by rounding `days_since` to the nearest whole day
before computing the ratio, so same-day entries genuinely tie instead of
racing — confirmed stable across 5 repeated real runs of the full test
file after the fix, not just a single passing run.

**Status:** Decided (2026-08-13) — 135 tests pass (2 new: equal
understanding at different recency ranks the older one first; a
long-overdue well-understood concept outranks a barely-overdue weak one,
the actual behavioral change this fix is supposed to produce). Verified
against the real `mistakes.db`: `Optimizer` (very well understood,
2 days old) and `"capacities" used where "capabilities" is meant`
(reviewed twice minutes ago) both correctly dropped toward the bottom of
`recommend_review()`'s real output, despite being tracked concepts,
because they're not actually due yet — the previous algorithm would have
ranked purely by confidence and ignored that entirely. This is a scheduling
fix, not a claim about live model behavior, so no real-conversation
recheck is needed the way prompt-rule changes require.

---

## 33. Domain-aware automatic mode: `recommend_domain()`

**Context:** Second item off `backlog.md`. Automatic-mode topic selection
(`create_session(topic=None)`) called `recommend_review()` with no domain
filter — a single global top-1 pick across every concept in every domain.
Even after #32's spacing fix, this has a real, distinct fairness gap: a
concept's `_overdue_ratio` is relative to its *own* interval, not an
absolute cross-domain urgency measure. A domain of consistently
hard-to-grasp concepts has structurally short intervals and will keep
generating fresh, quickly-recurring high ratios; a domain of easier
concepts has structurally longer intervals and takes proportionally
longer to climb back above 1.0 even when it's genuinely gone unreviewed —
biasing automatic mode toward "hard domains" or frequently-revisited
concepts specifically, not toward whichever domain has actually been
neglected the longest.

**Decision:** new `recommend_domain()` in `mistakes/service.py`,
completely independent of the ratio math: groups all mistakes by domain,
takes each domain's single *most recent* mistake timestamp (not its
oldest — a domain with one stale concept and one freshly-touched concept
is still an active domain), and returns whichever domain's most-recent
timestamp is furthest in the past. `create_session`'s automatic-mode
branch now calls `recommend_review(domain=recommend_domain())` instead of
`recommend_review()` unfiltered — domain chosen first, then that domain's
own top concept per #32's ranking. Returns `None` (not an error) when
there's no mistake data at all yet, same contract shape as
`recommend_review`.

**Status:** Decided (2026-08-13) — 139 tests pass (3 new in
`test_mistakes_service.py`: picks the staler of two domains; correctly
uses each domain's most-recent entry rather than its oldest; returns
`None` on no data — plus 1 in `test_sessions_service.py` proving the
actual planner-level behavior change: a domain whose top concept has a
*lower* raw overdue ratio still wins automatic mode when its domain has
gone untouched far longer than the higher-ratio domain). Verified against
the real `mistakes.db`: `recommend_domain()` picks `languages` (one
entry, aging quietly since 2026-08-11) over `english` (actively reviewed
as recently as today) — the exact fairness outcome this was built for.
Scheduling logic, not a live-model-behavior claim, so no real-conversation
recheck needed.

---

## 34. Rank `related_notes` by link type, not alphabetically

**Context:** Third item off `backlog.md`. `VaultIndex.related()`
returned the union of outgoing links and backlinks as one flat
alphabetically-sorted list, with no notion of which neighbor actually
mattered more — `create_session`'s fallback path (still the only concept
source for every non-language domain) takes the first `max_concepts - 1`
of whatever that list returns, so alphabetical accident directly decided
what got quizzed on. Surfaced concretely discussing a real "start a
session on TCP" scenario: `related_notes("TCP")` returns **20** notes on
the real vault (TCP is a hub, not a leaf) — `create_session` would have
anchored on `FTP` and `Linux Networking` (alphabetically first) over
`Handshake`/`UDP` (TCP's own direct, author-curated links), which are
obviously more central to actually understanding TCP.

**Decision:** `related()` now ranks in three tiers, using graph structure
already present, no new tracking: **mutual** links (in both the note's
outgoing links and its backlinks) first — the strongest real signal of
conceptual coupling; **outgoing-only** next — the note's own author
deliberately linked out to it; **incoming-only** last — something else
mentions this note, which for a well-connected hub can mean a broad
index-style note linking to dozens of unrelated things, not a sign of
real relevance to *this* note. Alphabetical within each tier for
determinism.

**Status:** Decided (2026-08-13) — 141 tests pass (2 new in
`test_retrieval_index.py`: tier ordering with a synthetic mutual/
outgoing-only/incoming-only graph; alphabetical-within-tier). Verified
against the real vault: `related_notes("TCP")` now returns `Handshake`,
`packet switching`, `TCP-IP`, `UDP` (TCP's real, direct associations)
ahead of `FTP`/`Linux Networking`, which is the actual behavioral change
this was built for. Pure ranking logic, no live-model-behavior claim, so
no real-conversation recheck needed.

**Separate bug found during validation, not fixed here, logged instead:**
`create_session("TCP")` anchors on `TCP-IP`, not `TCP` — `search()`'s
`EXACT_TITLE_BONUS` check is `query_lower in title.lower()`, a substring
test, so "TCP" gets the *same* full exact-match bonus against "TCP-IP" as
against "TCP" itself, and "TCP-IP" then wins on body-token tiebreaks.
Orthogonal to `related()`'s ranking (this is in `search()`, over anchor
*selection*, not neighbor ranking within an already-chosen anchor) — not
in scope for this fix. Added to `backlog.md`.

---

## 35. Rule 5: grounding applies to mid-conversation concepts too, not just the planned list

**Context:** Discussing a real "start a session on TCP" scenario
surfaced that rule 5's wording — "ground... before quizzing on a
concept" — never actually said whether that covers a concept the learner
raises spontaneously (e.g., bringing up UDP mid-TCP-session) or only the
concepts baked into `plan.concepts` at session start. In practice this
mostly already worked, since `search_notes`/`get_note`/`related_notes`
are live tools available every turn, not gated to planning time — but the
rule's *text* left it to interpretation. Given rules 1/10/11 all turned
out to have real gaps traced to exactly this kind of unstated scope, this
one was closed proactively rather than waiting for a transcript to expose
it.

**Decision:** rule 5 now states explicitly that grounding applies to any
concept about to be quizzed on, planned or not — a mid-conversation
detour into a related idea needs the same `search_notes`/`get_note`/
`related_notes` grounding as anything on today's list, not an implicit
exemption for being unplanned. Doesn't touch rule 5's existing vocabulary
carve-out (#30) — vocabulary distinctions still don't require grounding
regardless of when they come up; this clause is only about conceptual/
domain content raised outside the original plan.

**Status:** Proposed (2026-08-13) — 141 tests pass (wiring-level only).
Needs a real session: bring up a related-but-unplanned concept
mid-conversation and confirm, via `--debug`/the session log, that the
model actually calls the grounding tools for it before quizzing, rather
than answering from general knowledge just because it wasn't on the
original list.

---

## 36. Replace naive keyword scoring in `search_notes` with BM25

**Context:** Before patching the known substring-vs-equality bug in
`EXACT_TITLE_BONUS` (found validating #34), took a wider look at whether
`search()`'s scoring was improvable rather than just fixing the one bug.
It was — real numbers, not just theory: `TCP.md` (846 chars, "tcp" ×3)
scored *below* `TCP-IP.md` (4171 chars, "tcp" ×9) even discounting the
bonus bug, because raw body-token counts have zero length normalization —
a long, broad note systematically outranks a short, precise one. Also
confirmed no IDF: searching "transport layer" let `TCP-IP` creep into
rank #2 partly because "layer" is common across 60 of 1520 notes and
scored the same per-occurrence as a rare, distinctive term.

**Decision:** replaced the naive weighted-count scorer with BM25 computed
independently per field (title, body — not full BM25F's combined
cross-field pseudo-frequency, a deliberate simplification), combined with
the existing field-importance weights (`TITLE_WEIGHT`/`BODY_WEIGHT`/
`TAG_WEIGHT` unchanged in value — they're relative-importance ratios
between fields, not scale-dependent, so they carry over). Standard
textbook BM25 parameters (`k1=1.5`, `b=0.75`), not vault-tuned —
deliberately adopting a real, well-understood formula instead of more
hand-picked magic numbers. `EXACT_TITLE_BONUS` now requires true title
equality, not `query in title` substring containment (the originally
found bug) — kept as a small additional signal on top of BM25 rather than
removed, since BM25's own title-field scoring already favors short,
closely-matching titles fairly strongly on its own once length
normalization is correct.

**Why per-field BM25 instead of full BM25F:** full BM25F combines
per-field term frequencies into one pseudo-frequency before applying a
single IDF; independent per-field BM25 (each field with its own IDF and
length normalization) is simpler to reason about, test, and tune, at the
cost of not being the textbook-exact multi-field formula. A defensible,
documented simplification, not an accidental one.

**Considered and deferred, not rejected: embeddings/semantic search.**
Already named as future work in #12. BM25 fixes the two concretely
identified problems (length normalization, IDF) without a new dependency
or ongoing embedding cost; embeddings would additionally solve
different-wording-same-meaning queries that no lexical scorer can (a
query using none of a note's actual words), which BM25 does not and
cannot fix — a genuinely separate capability, not a strictly-better
version of the same thing, and a bigger standalone decision than this one
warranted.

**Status:** Decided (2026-08-13) — 144 tests pass (3 new: exact-equality
beats substring-title match; length normalization favors a short focused
note over a long diluted one with more raw occurrences; IDF favors a rare
term over a common one at equal term-frequency/length). Verified against
the real vault: `search("TCP")` now ranks `TCP` above `TCP-IP` (the
original bug); `search("transport layer")` no longer surfaces `TCP-IP` in
the top 5 at all (previously rank #2); `create_session("TCP")` now
correctly anchors on `TCP` itself and produces
`['TCP', 'Handshake', 'packet switching', 'TCP-IP', 'UDP']` — the exact
sensible neighborhood from the original TCP discussion, combining this
fix with #34's tiered `related()` ranking. Pure ranking/retrieval logic,
no live-model-behavior claim, so no real-conversation recheck needed.

---

## 37. Weighted-graph centrality: in-degree as a foundational-ness signal, first application (blind-spot cold start)

**Context:** User's idea from earlier in this session, logged in
`backlog.md`: the more a vault note is pointed at, the more foundational
it likely is — naive in-degree centrality. Flagged at the time as needing
its own scoping discussion (where it plugs in, how normalized) before
building, since several applications were named without picking one.

**Decision — the core primitive:** `VaultIndex.most_important(limit)` in
`retrieval/index.py`, ranking notes by backlink count descending. Pure
aggregation over `_backlinks`, already built at index time — no new
indexing pass, matching the original idea's own observation that this is
cheap. Deliberately backlinks only, not outgoing links too: the actual
claim is about being pointed at, not about how much a note itself
references elsewhere. Exposed via `retrieval/service.py`'s
`most_important_notes` and exported from `learning_os.retrieval`,
matching the existing `search_notes`/`get_note`/`related_notes` pattern.

**Decision — first application, picked over the other three named
in `backlog.md`:** a cold-start fallback for `create_session`'s automatic
mode. Previously, zero mistakes tracked anywhere meant an immediate
`ValueError` ("name a topic explicitly") — a real dead end for a fresh
install or a completely untouched domain. `_find_blind_spot_topic`
(`sessions/service.py`) now scans the top 20 most-important vault notes
for the first one with zero entries in `get_learning_profile()` (i.e.
never tracked as a mistake, in any domain) and offers that instead,
before falling through to the existing error. Objective phrasing
distinguishes this from a real "due for review" pick: "Explore {topic} —
a foundational concept not yet reviewed." The other three applications
named in `backlog.md` (tiebreak within `related()`'s tiers; a priority
layer on top of #32/#33 for competing overdue concepts; weighting
Career/CV strength toward hub concepts) remain unbuilt, left in
`backlog.md` — this primitive supports all of them without committing to
which comes next.

**Real, non-obvious finding while testing:** `_find_blind_spot_topic`'s
own "all candidates already tracked" branch turns out to be
mathematically unreachable through `create_session` — `recommend_domain`/
`recommend_review` only return empty when the *entire* mistakes table is
empty, which is exactly the one condition under which
`_find_blind_spot_topic` gets called at all, so `get_learning_profile()`
inside it is always querying an empty table in that calling context. The
branch is still correct, real behavior of the helper in isolation (worth
keeping — it's not called only from here, and its own contract should be
correct regardless of caller), but had to be tested by importing
`_find_blind_spot_topic` directly rather than through `create_session`,
since the integration path can never actually reach it.

**Status:** Decided (2026-08-13) — 149 tests pass (6 new: `most_important`
ranks by backlink count / respects limit / handles an empty vault;
`create_session` falls back to the blind-spot pick with the right
objective wording when nothing's tracked; `_find_blind_spot_topic`
returns `None` directly when all candidates are already tracked). Verified
against the real vault: top-10 most-important notes are genuinely
foundational hub concepts across multiple domains (`HTTP`,
`Machine Learning`, `operating system`, `Big O notation`, `kernel`,
`router`, `Chemical Reaction`, `NLP`, ...), not noise; `_find_blind_spot_topic()`
called directly against the real `mistakes.db` correctly picks `HTTP` —
the most-important real note that happens to have zero tracked mistakes
today. The known raw-in-degree tradeoff from the original backlog note
(conflating "foundational" with "generic and overused") still applies and
is unresolved — PageRank-style recursive weighting remains the named fix
if that proves to matter in practice, same as before.

---

## 38. Importance-based tiebreak within `related()`'s tiers

**Context:** Second application of #37's centrality primitive, and the
first of the three `backlog.md` named as still open after #37. `related()`
already ranks into three tiers (mutual/outgoing-only/incoming-only, #34),
but fell back to plain alphabetical order within each — for a
well-connected hub note with many same-tier neighbors, the neighbor
surfaced first was arbitrary rather than the one actually most central to
the vault.

**Decision:** added `VaultIndex._importance(key)`, a thin wrapper around
the backlink-count expression `most_important` already computed inline —
shared now across 4 call sites (3 in `related()`, 1 in `most_important`,
refactored to use it too) so the two rankings can't silently drift apart.
`related()`'s three tier sorts now use `(-importance, key)` as their sort
key — same tuple idiom `most_important` already used — instead of plain
alphabetical. Tier order itself is unchanged, only the ordering within
each tier.

**Status:** Decided (2026-08-13) — planned in plan mode (2 Explore/Plan
subagent passes confirming exact current code and tracing test impact
before writing anything), then implemented exactly as planned. 150 tests
pass (1 new: two same-tier candidates where the alphabetically-later one
has strictly more backlinks now correctly ranks first — a real behavior
change no prior test could have caught). Verified against the real vault:
`related("TCP")`'s mutual tier flips from `Handshake, packet switching,
TCP-IP, UDP` to `TCP-IP, Handshake, UDP, packet switching`, matching a
hand-computed expected order exactly; `most_important(limit=10)`'s output
confirmed unchanged after the `_importance` refactor (pure dedup, no
behavior change there). Pure ranking logic, no live-model-behavior claim,
so no real-conversation recheck needed.

---

## 39. Priority layer: vault importance as a tiebreak on top of spaced-repetition urgency

**Context:** Last-but-one remaining application of the centrality
primitive (#37/#38) named in `backlog.md`: "a priority signal layered on
top of #32/#33 for which concept within an already-overdue domain is
most worth consolidating first." Planned in plan mode, with two
Explore/Plan subagent passes confirming exact current code before writing
anything, since this one touched a genuine architectural fork.

**Architecture decision:** `recommend_review` is one of the 18 registered
model-facing tools (`tools.md`) — the model can call it directly
mid-conversation. Blending importance into it directly would mean
`mistakes/service.py` importing `learning_os.retrieval` (confirmed no
circular-import risk either direction, but `architecture.md` frames these
as deliberately separate, swappable modules) and would silently change a
documented tool's live behavior with no stated expectation of it.
Decided: keep `recommend_review`'s contract and output byte-for-byte
unchanged. Added `recommend_review_scored` (`mistakes/service.py`) — same
ranking, with each concept's raw `_overdue_ratio` attached — and made
`recommend_review` a thin wrapper over it. The actual importance-blending
(`_prioritize_by_importance`, new `OVERDUE_TIE_BUCKET_SIZE` constant) lives
in `sessions/service.py`, consistent with where `_language_concepts`
(#31) and `_find_blind_spot_topic` (#37) already do cross-cutting planner
logic rather than reaching into the lower modules. New
`VaultIndex.importance(title)`/`concept_importance` (public single-note
counterpart to `most_important`) returns 0 for a concept that isn't a
real vault note title, rather than erroring — handles the real, common
case (6 of 10 tracked concepts today are freeform language-mistake
descriptions, not vault titles) with no special-casing needed by callers.

**Decision — the tiebreak mechanism:** concepts whose `_overdue_ratio`
rounds to the same `OVERDUE_TIE_BUCKET_SIZE=0.25`-wide bucket are
re-ranked by backlink count; Python's stable sort keeps
`recommend_review_scored`'s own urgency/understanding order as the
tiebreak beneath that. A genuine urgency gap (different bucket) is never
overridden by importance, regardless of how foundational either concept
is. `0.25` is a naive-v1 constant in the same spirit as
`MIN`/`MAX_REVIEW_INTERVAL_DAYS`/`BM25_K1` elsewhere — not tuned against
real data, a defensible starting point.

**Real-data limit, confirmed directly, stated plainly rather than
implied away:** the only domain with 2+ tracked concepts today
(`classical-ml`: `Adam optimizer` ratio 1.047, `Optimizer` ratio 0.166 —
0.88 apart, several buckets under the scheme above, and tied on
importance at 2 backlinks each regardless) does not exercise this
feature. Re-running the full real pipeline confirms
`_prioritize_by_importance` is a no-op on both real domains checked
(`languages` has one concept; `classical-ml`'s gap is genuine, not close)
— `create_session(topic=None)`'s pick is unchanged today. This is an
honest data-shape fact, not a bug: no pair of concepts in the current
`mistakes.db` both share an overdue bucket and differ in importance.

**Status:** Decided (2026-08-13) — 161 tests pass (11 new: `recommend_review_scored`
parity with `recommend_review` plus empty-case; `importance()`'s three
cases in `retrieval/index.py`; four `_prioritize_by_importance`/
`create_session` tests proving the actual behavior change synthetically
— same-bucket concepts re-ranked by importance, a genuine urgency gap
never overridden, unresolved concepts get importance 0 and keep relative
order, and an end-to-end `create_session` case with synthetic timestamps
mirroring #32/#33's own validation pattern; two real-vault
`concept_importance` checks). Verified against the real vault/DB as
described above. Live-model-behavior claim only insofar as
`recommend_review`'s tool contract was checked to be unchanged (confirmed
by the existing test suite passing unmodified) — the new
`_prioritize_by_importance` logic is pure backend ranking, not a prompt
change, so no real-conversation recheck is needed.

---

## 40. Career/CV summary weighted toward demonstrated mastery of hub concepts

**Context:** Last remaining application of the centrality primitive named
in `backlog.md`. `summarize_skills_for_cv` sent every qualifying strength
to the LLM with no notion of which was more foundational — a demonstrated
strength in something central to the vault (e.g. `Optimizer`) read no
differently from one in something peripheral.

**Scoping decision:** applied to `summarize_skills_for_cv` only, not
`analyze_job_fit`, despite both being registered Career tools
(`tools.md`). Job-fit matching should reflect relevance to *that specific
job*, not general vault centrality — a job can genuinely need a niche
skill that isn't foundational to this vault at all, so blending
vault-wide importance into job matching would be the wrong signal there.
Confirmed by a new regression test that `analyze_job_fit`'s prompt
contains no `vault_importance` field.

**Decision:** `career/service.py`'s `summarize_skills_for_cv` computes
`concept_importance` (#39's primitive) per qualifying strength, sorts
strengths by it descending, and passes an importance dict through to
`career/prompt.py`'s `build_cv_summary_prompt`/`_format_profile`, which
now render a `vault_importance=N` field per line and instruct the model
to lead with and emphasize higher-importance concepts within each domain
— explicitly *not* to drop a genuine niche strength for having low
importance, only to not lead with it. Concepts that aren't real vault
note titles get importance 0 and simply sort last, no special-casing
needed (same handling as #39). `_format_profile`'s `importance` parameter
is optional and defaults to omitting the field entirely, so
`build_job_fit_prompt`'s call site is untouched.

**Status:** Decided for the data-plumbing/prompt-construction logic
(163 tests pass, 2 new: importance-sort actually reorders — inserted
importance-ascending, asserted importance-descending in the prompt text
— and the `analyze_job_fit` regression guard). Verified against the real
DB/vault: only one real strength currently qualifies (`Optimizer`,
understanding 0.85, importance 2), so — same honest limitation as #39 —
there's nothing to visibly reorder today, but the prompt construction was
confirmed correct against real data end-to-end. **Proposed**, not fully
Decided, for the actual claim that matters: whether the LLM's summary
genuinely leads with foundational concepts when several real strengths
exist. That's a live-model-behavior claim (a prompt-template change) and
needs a real `summarize_skills_for_cv()` call once enough tracked
strengths exist to make the ordering visible — added to `backlog.md`'s
pending-validation list, same bar as the tutoring prompt rules.

---

## 41. Rule 5 gap found live: the session's own anchor concept opened ungrounded

**Context:** A real `learning-os-chat --debug` transcript (topic "TCP",
2026-08-13) showed the session's only tool call before the opening
question was `get_recent_mistakes` (rule 7) — no `search_notes`/`get_note`
call for "TCP" itself, which was both the session's anchor concept
(`plan.concepts[0]`) and the very thing the opening question ("how would
you explain TCP in your own words?") quizzed on. The direct explanation
given two turns later, after the learner signaled "I don't know" twice
(rule 1), was also delivered with no grounding call preceding it.
`search_notes("TCP")` was first invoked several turns after that, only
because the learner explicitly asked for related concepts — at which
point it returned a real, substantive vault note ("**TCP** (Transmission
Control Protocol) is a connection-oriented transport-layer protocol...")
that had been sitting there ungrounded the whole time.

This is a different gap from the two already tracked: not #35 (grounding
*unplanned* mid-conversation concepts — this was the *planned* one, the
thing the whole session is built around), and not rule 10 (which only
fires when a lookup comes back *empty* — here no lookup was attempted at
all, so no disclosure fired and the letter of rule 10 was technically
satisfied while the explanation was, in effect, silently sourced from the
model's own training knowledge with the same confident tone a grounded
answer would carry).

Likely contributing cause: rule 8 ("open the session yourself... don't
wait for the learner to start") gave no instruction to ground before that
opening question, leaving "open immediately" and "ground first" in
apparent tension; the model picked speed.

**Decision:** strengthened rule 5 (`conversation/prompt.py`) with an
explicit clause: grounding the anchor concept applies to the *opening*
question too, not only to concepts raised later — call
`search_notes`/`get_note` on the session's own anchor concept before
asking anything, even the first question. Rule 8 now cross-references
rule 5 directly ("Ground the anchor concept per rule 5 first; do this
before your greeting, not after") instead of staying silent on the
ordering.

**Status:** Decided (2026-08-15) — **confirmed live**, the same bar #25's
rule 10 was held to. Two fresh `--debug` runs on vault-anchored topics,
each exercising only the opening turn (that is the entire claim):

- `TCP` (the topic that originally failed): tool call **#1** is
  `search_notes("TCP")`, returning the real vault note, followed by
  `get_recent_mistakes` (rule 7), and only then the opening question
  "How would you explain TCP in your own words?" — the exact ordering
  that was inverted before.
- `Gradient descent` (a topic with tracked mistake history, so rule 7 has
  something to find): identical pattern — `search_notes` first,
  `get_recent_mistakes` second, opening question last.

Proposed on 2026-08-13 and confirmed on 2026-08-15; the offline suite
never could have caught this, since it asserts wiring rather than live
model behavior.

**Observed during validation, unrelated to this rule:** `create_session("TCP")`
infers `domain='general'`, because the vault's TCP note carries neither a
frontmatter `domain:` nor any tags, so `_infer_domain` falls through to
its default. Mistakes saved in that session would be filed under
`general` rather than anything networking-shaped, which quietly weakens
`recommend_domain`'s (#33) per-domain rotation. Logged in `backlog.md`.

---

## 42. `--debug` renders full tool calls, as one shared module for both loops

**Context:** #41 was found by reading a real `--debug` transcript, and
nearly wasn't: both loops printed each tool call as a single line
truncated at 200 chars (`f"\n[tool call] {name}({args}) -> {content[:200]}"`),
duplicated in `conversation/loop.py` and `realtime/loop.py`. That format
is adequate for "did a call happen" but not for the questions
`backlog.md`'s pending-validation list actually asks — *which* concept
was grounded, *when* relative to the opening question, and whether the
result came back substantive or empty. A `search_notes` result is
comfortably past 200 chars, so exactly the part that decides the question
(the returned note content) is the part that got cut. Counting calls by
hand across an interleaved transcript to establish ordering was the other
half of the problem.

**Decision:** a single `learning_os/debug_output.py` with
`print_tool_call(number, name, arguments, result_json)`, imported by both
loops. Divider-delimited block per call, sequence number in the header,
arguments and result both pretty-printed as indented JSON, nothing
truncated. Placed at the package root rather than inside either loop's
package: it is shared presentation used by two sibling consumers, and
`architecture.md`'s "backend owns the logic" split makes tool-call
rendering a backend concern, not something either transport re-implements
for itself. The text loop threads an `itertools.count` through
`ConversationState` so numbering is continuous across a whole session
rather than restarting each turn; the voice loop keeps a local counter
since its session is one long-lived coroutine.

Debug-only presentation, so this deliberately gets no test of its own —
the offline suite asserts on behavior, and asserting on print formatting
would just pin the string.

**Status:** Decided (2026-08-13) — 163 tests pass. Not a
live-model-behavior claim; it is the instrument the remaining
live-behavior claims (#41 especially) get checked with.

---

## 43. Session difficulty/duration from tracked evidence, in evidence-scoped vocabulary

**Context:** `backlog.md`'s session-planner item. `target_difficulty` is
hardcoded `DEFAULT_TARGET_DIFFICULTY = "beginner"` and
`expected_duration_minutes` is `max(15, 5 × concept_count)` — both flagged
provisional in Milestone 4 "until Milestone 6 gives mastery data to inform
them for real". Milestone 6 shipped that data; the planner never came back
for it.

Scoping it surfaced the reason the item is worth doing at all, and it
isn't the arithmetic: **neither field has a reader.** They are written in
`create_session`, declared on `SessionPlan`, and consumed by nothing —
`build_system_prompt` interpolates `domain`, `objective`, and `concepts`
only, and `tools.md` doesn't mention either field. Deriving better values
without wiring them into the prompt would be a no-op with tests attached.
So the change is two halves, and the second carries the value.

Two properties of the mistake store constrain the mapping:

- `DEFAULT_CONCEPTUAL_UNDERSTANDING = 1.0` means a never-tracked concept
  scores a *perfect* 1.0. Averaging `estimate_mastery` over a plan's
  concepts would therefore rate every fresh session as maximally
  understood, and would invert the blind-spot cold-start path (#37), whose
  entire purpose is picking a foundational concept with *no* tracked
  history. "Untracked" has to be its own state, not a high score.
- The store records only failures. `mistake_count` counts mistakes, and
  `MistakeEntry.corrected` never flips to `True`, so nothing anywhere
  records a concept being handled *correctly*. High understanding can only
  ever mean "old, few, low-confidence mistakes" — never demonstrated
  success. Evidence is one-sided, and the label has to stay inside what
  that supports.

**Decision:**

1. **Evidence classes, not an averaged scalar.** One
   `get_learning_profile(domain)` call classifies each planned concept as
   `untracked` (absent from the profile), `shaky`, or `settled` (split on
   `conceptual_understanding`). `target_difficulty` derives from the
   *tracked* concepts only; with none tracked it keeps today's default,
   which is the honest answer when there is no evidence either way. Ties
   lean toward the deeper start, per `pedagogy.md`'s desirable-difficulty
   point — smooth sessions are the failure mode, not the goal.
2. **Depth-scoped vocabulary** (`foundational` / `consolidating` /
   `extending`) replaces `beginner`/`intermediate`/`advanced`.
   `pedagogy.md`'s "Realistic goals" section requires every mastery/level
   signal to be scoped to conceptual understanding and to not imply
   overall competence; "advanced" reads as a competence claim, and given
   the failures-only store there is no data behind it. The field now names
   *where to start the questioning*, which is a claim the data can carry.
3. **Duration stays out of the prompt.** Mastery data sizes it honestly
   (shaky concepts cost more minutes than settled ones, 15-minute floor
   kept), and it remains a planning/telemetry value. Putting a minute
   budget in front of the model invites clock-watching, which pulls
   directly against rule 2 (resolve the current claim before moving on)
   and rule 11 (applicative follow-up before a concept counts as covered)
   — the two rules most recently strengthened, and the ones a rushed
   session drops first.
4. **Prompt wiring states where to start, not a level to announce**:
   foundational opens from mechanism and definitions; extending skips the
   definition and opens with a rule-11 applicative scenario. Both loops
   share `build_system_prompt`, so voice inherits this with no separate
   change — though note voice sessions can't persist mistakes (#22), so
   voice consumes this evidence without ever generating any.

**Explicit non-goal:** per-concept evidence annotations in the prompt
(`TCP (3 mistakes tracked)`, `Handshake (no history)`). Probably where the
real value sits, since a single session-level label flattens a plan whose
concepts genuinely differ — but it needs a new `SessionPlan` field and a
`domain-model.md` change, which is a separate decision from the one this
entry closes. Named here so it doesn't get silently absorbed.

**Status:** Decided (2026-08-16) — built. `sessions/service.py` gained
`_evidence_classes` (per-concept untracked/shaky/settled, split at
`SHAKY_SETTLED_THRESHOLD = 0.5` on `conceptual_understanding`),
`_target_difficulty` (the none/all-shaky/all-settled/mixed → foundational/
foundational/extending/consolidating aggregation described above), and
`_expected_duration` (per-class minutes: `MINUTES_SHAKY_CONCEPT = 7` >
`MINUTES_PER_CONCEPT = 5` (untracked baseline) > `MINUTES_SETTLED_CONCEPT
= 3`, 15-minute floor kept). `create_session` now calls these instead of
the flat `DEFAULT_TARGET_DIFFICULTY`/`5 × concept_count`.
`conversation/prompt.py` gained the second half — a `Starting point:`
line in `SYSTEM_PROMPT_TEMPLATE` plus `_STARTING_POINT_GUIDANCE`, wired
through `build_system_prompt` — closing the "no reader" gap the Context
section named; duration deliberately stays out of the prompt, per point 3
above.

Checked against real data before picking 0.5: today's store's 10 tracked
pairs (understanding 0.02–0.85) split cleanly either side of that line,
nothing sitting near the boundary — see `SHAKY_SETTLED_THRESHOLD`'s
comment in `sessions/service.py` for the actual numbers. That's also this
decision's honest limit: 10 pairs, mostly domains with a single tracked
concept, is enough to sanity-check the split (`Gradient descent` at 0.03
correctly lands shaky) but not enough to tell whether 0.5, the flat
none/all/mixed aggregation, or the 7/5/3-minute split are the *right*
constants rather than just defensible ones — likely the first things
worth revisiting once real session volume (the same constraint #44 is
staged behind) gives more than one or two tracked concepts per domain to
check the mapping against. `uv run pytest`: 203 passed (197 before this
entry — 6 new tests: 3 for the evidence-class aggregation/duration split
in `test_sessions_service.py`, 3 for the prompt wiring in the new
`test_conversation_prompt.py`).

---

## 44. Evidence memory: two-sided evidence, and an honest comparison against Anki

**Context:** Stated goal (2026-08-15): emulate Anki's spaced repetition as
closely as is sensible, and beat it where this system structurally can.
This entry exists because the immediate question — should untracked
concepts default to 0 instead of 1.0 (#43) — turns out to be unanswerable
inside the current model, and the reason why is the design question worth
settling.

Today the store is one-sided: `save_mistake` writes a row when something
goes wrong, nothing is written when something goes right, and
`MistakeEntry.corrected` never flips to `True`. Understanding is
`1.0 - average(confidence of recorded mistakes)`, and the interval is that
number mapped linearly onto 1–14 days (#32).

With one-sided evidence, **no default for "never tested" is honest**:

- `1.0` (today) makes an untested concept look perfectly mastered — it is
  the empty-sum identity of a failure metric, not a claim, but every
  consumer has to remember to check `mistake_count` to know that.
- `0.0` inverts the absurdity instead of fixing it: a concept you failed
  once scores `1 - 0.4 = 0.6`, so "never seen" would rank *below*
  "demonstrably failed", and — since successes are never recorded — it
  could never rise. A concept you know well but never got wrong would sit
  at 0 permanently.

One scalar is carrying two independent facts: how much evidence exists,
and what that evidence says. That is the actual defect.

**What Anki actually does** (stated so the comparison is real):
its current default scheduler, FSRS, models memory as difficulty,
stability, and retrievability, and schedules a card for the moment
predicted recall decays to a target retention (0.9 by default), with
parameters optimized from the user's own review log. SM-2, its
predecessor and still the legacy option, multiplies a card's interval by
a per-card ease factor and collapses it on a lapse. Both take a
**self-reported** grade (Again/Hard/Good/Easy) on an atomic item, and both
depend on that grade arriving on every single review. Exact FSRS
parameter/version details should be re-checked against Anki's own docs
before any implementation — the design below deliberately doesn't depend
on them.

**Where this system differs structurally** — the part that decides whether
copying Anki is even the right target:

- *Advantage — observation quality.* Anki's grade is self-reported after
  the answer is revealed, which is exactly the condition under which
  hindsight bias inflates self-assessment. Here the grade comes from an
  explanation the learner produced *before* seeing any answer (rules 1, 2,
  11). That is a better observation, not just a different one.
- *Advantage — what an item can test.* A card tests recall of one fixed
  face. A conversation can test explanation in the learner's own words and
  transfer to a novel scenario (rule 11), which is the thing `pedagogy.md`
  says separates real understanding from recited fluency.
- *Advantage — typed misconceptions.* `MistakeEntry` records category and
  explanation, so a failure says *how* it failed. Anki knows only that a
  card lapsed. Re-quizzing can target the specific error rather than
  repeating the same prompt.
- *Advantage — no authoring cost.* The vault is the deck; BM25 search and
  `related_notes` build items, so nothing has to be hand-written into
  cards first.
- *Decisive disadvantage — throughput.* Twenty minutes of Anki yields on
  the order of 100–200 graded observations. Twenty minutes of conversation
  yields roughly five. That is a two-order-of-magnitude gap in the input
  any scheduling algorithm eats, and it is why this design must not copy
  FSRS's fitted-parameter approach: fitting needs something like 10^3
  observations, and this system will have 10^1 for a long time (today: 10
  tracked pairs, 8 of them a single mistake).
- *Disadvantage — capture reliability.* Anki cannot miss a review. Here
  capture depends on the model calling a tool mid-conversation, which
  rule 3 already fights for and which does not work at all in voice (#22).

**Proposed decision** (design only — no code, see Status):

1. **A two-sided `evidence` table**, not a rewrite of `mistakes`:
   `(domain, concept, timestamp, outcome, quality, source, session_id)`.
   Existing mistake rows stay exactly where they are and are read as
   negative evidence, so the export/backup trail stays intact and nothing
   already recorded is destructively migrated. (Amended 2026-08-15: as
   first written this sentence claimed #10's git-tracked export as an
   existing safeguard. It wasn't — #10 was decided and never built. It
   exists now, as #46; the claim was made true rather than left standing
   as an assumption.)
2. **Capture at end of session, in one judged pass — not per turn.**
   Asking the model to call a `save_success` tool on every correct answer
   doubles the burden rule 3 already struggles to enforce. Instead,
   `finish_session` grades each planned concept once from the transcript:
   `not_reached / incorrect / partial / correct / correct_with_application`
   (the last being rule 11's transfer question actually cleared). This
   follows the career module's precedent (#19): use an LLM where the task
   is genuinely semantic, unlike `summarize_session`'s deliberate
   substring naivety.
   **Side effect worth naming: this would also fix #22.** Voice sessions
   can't call `save_mistake` reliably, but their transcripts are already
   logged — a transcript-graded pass captures voice evidence without
   depending on in-conversation tool calls at all. The documented voice
   limitation stops being structural.
3. **Anki-shaped per-concept state with fixed, documented constants**:
   stability (in days) and difficulty, updated multiplicatively per
   observation — success extends stability, failure cuts it — scheduled on
   FSRS's *semantics* (review when predicted recall reaches a target
   retention) but never with per-user parameter fitting, per the
   throughput argument above.
4. **`_overdue_ratio` keeps its exact shape** (elapsed ÷ interval, >1 means
   overdue). This replaces *how the interval is computed*, not the
   scheduling interface, so `recommend_review_scored`, `recommend_domain`
   (#33), the importance tiebreak (#39) and the session planner keep
   working untouched.
5. **"No evidence" stays representable as absence**, never as 0 or 1 —
   #43's small fix becomes standing policy: the scalar reports what
   evidence says, and absence of evidence is reported as absence.
6. **`corrected` finally gets meaning**: a later `correct` observation
   marks that concept's earlier mistakes corrected, closing a
   carried-forward known gap.

**What this explicitly does not claim.** Not that it beats Anki on
retention. `pedagogy.md`'s honest position stands: this system's case is
lower-friction habit formation and coverage of open-ended material, not
proven retention per unit time. Better-quality observations that are 100×
sparser are not automatically a better scheduler, and for atomic factual
recall (vocabulary, formulas, dates) Anki should be expected to stay
ahead. The defensible split is: Anki for atomic facts, this system for
explanation and transfer. Every signal here remains scoped to conceptual
understanding, not competence (`pedagogy.md`, "Realistic goals").

**Status:** Decided and built (2026-08-17). *Scheduler superseded by
#91 (2026-12-20):* concepts are now scheduled by FSRS itself with its
default parameters, not this entry's hand-picked multipliers and 30-day
cap; the two-sided evidence, `not_reached` and the understanding score
stand. Prerequisite (b) — "enough
real sessions for a two-sided store to have anything to hold" — was
**deliberately overridden**, not naturally satisfied: at the time of
building, the live store still held only 20 rows across 5 domains, not
meaningfully more than the 10 that originally motivated staging this
behind (b). The override is sound because (b)'s actual concern was
data-hungry *parameter fitting*, and this design was already written to
never fit per-user parameters (point 3) — the objection never applied to
the schema/capture mechanism itself, only to a fitted scheduler this
design doesn't build. The concrete trigger: reviewing a real physics
session found the model had called `save_mistake` on 3 of 8 turns it had
explicitly graded correct, permanently degrading those concepts'
understanding scores under the one-sided store — waiting only let more
bad data accumulate in a schema already known to be wrong.

**What was built, against the proposed decision's six points:**

1. **Two-sided `evidence` table**, additive — `mistakes` untouched,
   `EVIDENCE_SCHEMA` in `mistakes/store.py`, `Evidence`/`EvidenceOutcome`
   in `mistakes/models.py`. A second flat export
   (`data/evidence_export.json`), kept separate from the mistakes export
   so its lossless-round-trip test stays untouched by an unrelated
   schema.
2. **End-of-session graded capture**, not per-turn — `sessions/grading.py`'s
   `grade_session`, called from `finish_session` (idempotent; wrapped in a
   swallow-to-stderr matching `archive.after_write`'s precedent). Reads
   `logs/<session_id>.log` as the transcript source, which is what makes
   voice gradeable too (closing #22 as a side effect, confirmed
   structurally — not yet exercised against a real voice session). Every
   `ConceptGrade`'s `rationale` (required on the model) is written to the
   session log, sampleable after the fact.
3. **Anki-shaped stability/difficulty**, fixed constants, no per-user
   fitting — `mistakes/service.py`'s `_fold_stability_difficulty`.
   `FSRS_FACTOR = 19/81`, `FSRS_DECAY = -0.5` verified against current
   FSRS documentation before use (`awesome-fsrs` wiki), not from memory,
   per this entry's own original requirement.
4. **`_overdue_ratio` kept its exact shape** — only the interval source
   changed. `MAX_REVIEW_INTERVAL_DAYS` raised 14 → 30 (user-confirmed,
   independent of two-sidedness itself): two-sided evidence can now
   honestly justify a longer gap for a demonstrably solid concept.
5. **Absence stays absence** — `not_reached` evidence is written (so a
   planned-but-never-quizzed concept isn't silently dropped) but never
   enters scoring; this entry's own open question (below) is resolved by
   that rule.
6. **`corrected` finally means something** — `record_evidence` flips it
   on a later `correct`/`correct_with_application` observation.

**The open question this entry left unresolved — concepts discussed but
never quizzed — is resolved as: `not_reached`, written but excluded from
every scoring path** (`get_learning_profile`, `estimate_mastery`,
`recommend_review_scored`), extending point 5 consistently rather than
treating discussion as evidence.

**A real, deliberate side effect not in the original proposal:**
`_conceptual_understanding` became a *weighted* average (by confidence for
a mistake, `quality` for evidence), not a plain one — even for
mistakes-only concepts, a low-confidence mistake now moves the score less
than a high-confidence one. Existing pinned test values changed to match
(`test_mistakes_service.py`).

**Verified against real data.** `uv run learning-os-backfill-evidence`
(new CLI, `sessions/backfill.py`) regraded all 5 real historical session
logs. The physics session's exact bug is closed, not just theoretically
fixed: Quantum Mechanics and Electromagnetism graded
`correct_with_application`, and their `mistakes` rows' `corrected` flag
flipped to `True` for real, confirmed via direct query. Sampled that
grade's rationale in `logs/4b599ed9-....log`: it cites the actual rule-11
transfer exchange (the follow-up scenario question and the learner's
specific answer to it), not a fluent-sounding definition — the concrete
check `pedagogy.md`'s "Realistic goals" section calls for once this gets
built, now actually performed rather than deferred (`pedagogy.md` updated
to reflect this). `estimate_mastery`/`get_learning_profile` spot-checked
against the live `mistakes.db` post-backfill: Quantum Mechanics (1
mistake + 1 `correct_with_application`) scores 0.55, notably higher than
concepts with only `partial` evidence on top of two mistakes (0.23–0.24)
— the expected direction.

`uv run pytest`: 232 passed (203 before this entry — 29 new: evidence
store round-trip/export tests, two-sided scoring tests, the grading
module's unit tests, `finish_session`'s idempotency/failure-swallowing/
undiscussed-concept tests, and the backfill script's tests).

**A real bug found and fixed during this build, worth naming:** the first
version of `end_session` (`conversation/loop.py`) didn't forward its
`chat_fn` into `finish_session`'s new grading call, so grading always fell
back to the real `chat_completion` default — caught because an unmocked
test made real API calls and wrote fabricated evidence into the live
`mistakes.db` before this was noticed and fixed. `end_session` now forwards
`chat_fn` through; `ScriptedChat` test fakes across the conversation-loop
suite now accept `tool_choice` to match the real signature they stand in
for.


**Update (2026-12-18, #76):** the backend no longer runs the grading
pass. The rubric is unchanged and now lives in the tutor skill
(`skills/learning-os-tutor/references/grading.md`); the tutor that ran the
session grades it (an agent, or the text/voice client's own model via
`clients/grading.py`) and hands the grades to `finish_session(session_id,
grades)`, which records them.
---

## 45. `estimate_mastery` reports absence of evidence as absence, not as a score

**Context:** Scoping #43 turned up that `DEFAULT_CONCEPTUAL_UNDERSTANDING
= 1.0` makes a never-tracked concept score as perfectly understood. The
question raised in review — why not default to 0.0 instead — is answered
in #44: with a failures-only store, neither number is honest. 1.0 makes
ignorance look like mastery; 0.0 would rank a never-seen concept *below*
one that was demonstrably failed (a single failed concept scores
`1 - 0.4 = 0.6`), and could never rise, because successes are not
recorded anywhere.

Tracing the call sites narrowed the blast radius well below what the
constant's prominence suggests. `_conceptual_understanding` has four
callers, and three of them — `_overdue_ratio`, `get_learning_profile`,
`recommend_review_scored` — compute from mistakes already grouped by
concept, so their input is never empty and the default cannot fire.
Every `MasteryEstimate` in a profile therefore has `mistake_count >= 1`.
Exactly one path could return the invented value: `estimate_mastery`.

Its reach is also narrower than first stated: `estimate_mastery` is *not*
in `TUTORING_TOOLS`, so the in-session tutor (text or voice) cannot call
it. It reaches callers through the tool registry — the MCP server's 18
tools (#24), so a Claude Desktop/Code client asking "how well do I know
X?" about anything untracked was the real exposure.

**Decision:** `estimate_mastery` returns `float | None`, with `None` for a
concept that has no recorded mistakes, documented in its docstring, in the
registry description the model actually reads, and in `tools.md`.
`DEFAULT_CONCEPTUAL_UNDERSTANDING` is deleted rather than left unused, and
`_conceptual_understanding` now raises on an empty list instead of
silently inventing a value — the three internal callers cannot hit it, and
the raise is what keeps that property from quietly eroding. This is #44's
policy point 5 landing early, since it is small and independent of the
rest of that proposal.

**Deliberately not fixed here, and worth naming:** the whole metric rests
on `confidence`, a field no one defines for the model. It is absent from
the tutoring prompt (rule 3 specifies `domain` and `concept` only), from
the registry description, from `tools.md`, and from `domain-model.md`,
which lists the field name and nothing more. So the model invents the
number on every correction, and the formula then reads it as "how much the
learner does *not* understand" when the name says "how sure the tutor is
that this was a mistake" — the observer's certainty and the learner's
deficit are different quantities. Meanwhile `severity`, which is the field
that would carry magnitude, is written on every row and read by no
calculation at all. Defining these belongs with #44, where what counts as
an observation has to be pinned down anyway; fixing it here would change
what every existing row means without a migration story.

**Status:** Decided (2026-08-15) — 164 tests pass, one rewritten (the old
test pinned the 1.0 default) and one added, asserting that absence and a
worst-possible score are distinguishable rather than both reading as a
number. Verified against the real `mistakes.db`: `Gradient descent`
(math-foundations) still returns 0.03 and `Optimizer` 0.85, while an
untracked `TCP` now returns `None` instead of 1.0, serializing to `null`
for MCP callers.

---

## 46. Building #10's backups and flat-file export, three months after deciding them

**Context:** #10 (2026-08-10) decided SQLite as the live store plus two
safeguards: periodic backups of the `.db`, and a git-tracked flat-file
export as a diffable audit trail. Neither was ever built — `grep -ril
export backend/src/` returned nothing. Surfaced while auditing what else
is broken, and it was the most serious thing on that list: `mistakes.db`
is the only artifact in this project git can't recover. The vault lives in
Obsidian, the code and docs live in git; the mistake history exists in
exactly one unversioned binary file. #44 then compounded it by citing the
audit trail as an existing safeguard for a future migration (that sentence
is now amended in place).

**Decision:** a `mistakes/archive.py` module, with the specifics chosen as
follows:

- **Paths derive from `db_path`, not from their own settings.** A
  redirected database — tests, a scratch copy, a second vault — must not
  be able to write into the real repo's export. Making `export_path()`
  and `backups_dir()` functions of `db_path` makes that structural rather
  than a rule to remember: the existing test suite redirects `DB_PATH`
  already, so every test got correct isolation for free.
- **JSON, not Markdown.** #10 left the format open ("Markdown/JSON"). JSON
  round-trips losslessly, so the export is simultaneously the audit trail
  and a recovery source — every field survives, which a prose rendering
  would not. Deterministically ordered (timestamp, domain, concept) and
  `sort_keys=True`, because an audit trail that reorders itself between
  writes produces diff noise instead of history.
- **Whole-file rewrite per write**, not append. At tens of rows the cost is
  nothing and the file is consistent with the database by construction.
- **`sqlite3`'s native backup API, not `shutil.copy`.** The live connection
  can be mid-write; only the native API guarantees a consistent snapshot.
- **Write-triggered but interval-gated** (`BACKUP_INTERVAL`, 1 day,
  `BACKUPS_TO_KEEP`, 10). No new data means no new backup. Since a
  write-triggered backup only fires when data changes — which is when a
  backup is least urgent — `learning-os-backup` exists as the entry point
  for a real periodic schedule (cron/systemd), which is what #10's word
  "periodic" actually requires.
- **Hooked at `store.insert_mistake`**, the single choke point every write
  path funnels through, rather than at `save_mistake` — so a future writer
  that bypasses the service layer is still covered.
- **Failures are swallowed and reported on stderr.** The row is already
  committed when the archive runs; losing the audit copy is bad, crashing
  a live tutoring session after the data is safely stored is worse. Silent
  failure would be worse still, hence the stderr line.

**Status:** Decided (2026-08-15) — 173 tests pass, 9 new, including the
two that matter most: a backup is reopened as a database and read back
(proving it's a real snapshot, not a file of plausible size), and a
forced export failure leaves the mistake committed while printing to
stderr. Verified for real: `uv run learning-os-backup` exported all 12
rows of the live `mistakes.db` to `data/mistakes_export.json` and produced
a working `data/backups/mistakes-20260815T201036Z.db`. `.gitignore`
already excluded `*.db` and `backups/`, so the export is tracked and the
binaries aren't, which is exactly #10's intended split.

**Note on what is now in git:** the export contains real mistake content
(concepts, explanations, timestamps) in a personal repo. That is what #10
asked for — a human-readable history — but it is worth being aware of
before this repo is ever shared or made public.

---

## 47. Text sessions write transcripts too, through the same log as voice

**Context:** Voice sessions have written `logs/<session_id>.log` since
Milestone 9 — transcript plus every tool call. Text sessions wrote
nothing: `--debug` printed to the terminal and the turns lived in the
in-memory `_SESSIONS` dict until the process exited. Reviewing a text
session therefore meant copying scrollback by hand before closing the
window, which is how #41's original evidence had to be gathered.

The asymmetry also blocks #44 directly: its end-of-session grading reads
the transcript, and half the sessions had no transcript to read.

**Decision:** `SessionLog` moves from `realtime/` to top-level
`learning_os/session_log.py` — two loops use it now, the same reasoning
that moved `llm_client` (#19) and placed `debug_output` (#42) at the root
— and `conversation/loop.py` writes through it at every point the voice
loop does: `SESSION START`, `USER:`, `ASSISTANT:`, `TOOL CALL:`,
`SUMMARY:`, `SESSION END`. The line format is deliberately identical, so
#44's grading can read both kinds of session with one parser rather than
two.

Tool calls are logged **regardless of `--debug`**: the flag is about what
the terminal shows while you sit there, not about whether the session
leaves a record. `ConversationState` carries the log as `SessionLog |
None`, so tests and library callers can drive the loop without opening
files.

**Test isolation, added with it:** an autouse `conftest.py` fixture points
`LOG_DIR` at a per-test `tmp_path`. Without it every test that starts a
conversation would write into the repo's real `logs/` — the same class of
problem #46 avoided by deriving its paths from `db_path`, fixed the same
way rather than left to discipline.

**Status:** Decided (2026-08-15) — 175 tests pass, 2 new (a full
start/send/end cycle produces a transcript containing the tool call, the
user turn, the summary and a terminating `SESSION END`; tool calls are
logged with `debug=False`). Verified for real: a live `TCP` session wrote
`logs/1aa66e04-….log` with all five planned concepts grounded via
`search_notes` before the opening question.

**Incidental third confirmation of #41, with useful variance:** in that
run the model called `get_recent_mistakes` *first* and then grounded all
five concepts, where the two runs recorded under #41 grounded the anchor
first and only the anchor. Rules 5 and 7 impose no order between
themselves, so all three orderings satisfy the rule — worth noting that
the behaviour is stable in *what* it does (anchor grounded before the
opening question, every time) while varying in how much else it grounds
and in what order.

---

## 48. Closing the two behavioural gaps between voice and text sessions

**Context:** Asked what other asymmetries exist between the two session
modes, after #47 removed the transcript one. Comparing the loops event by
event turned up two that change what the tutor actually does, not just
what gets recorded:

1. **Voice never opened the session.** `connection.response.create()`
   appeared exactly once in the voice loop — after a tool call. Nothing
   followed `session.update()`, and over the Realtime API nothing is
   spoken until a response is created, so the model sat waiting for the
   learner to talk first. Rule 8 ("Open the session yourself with a brief,
   natural greeting and your first question — don't wait for the learner
   to start") was therefore unreachable in voice: not a model that
   disobeys, an instruction with no path to being followed. #41's addition
   to rule 8 — ground the anchor concept *before* the greeting — was
   likewise dead text in voice, since there was no greeting.
2. **Voice had no closing turn.** The text loop hands the model
   `END_SESSION_NUDGE` and gets a spoken wrap-up before summarizing. The
   voice loop's `finally` went straight to `finish_session` /
   `summarize_session`, so ending with Ctrl+C produced only the mechanical
   substring-matching summary, never a recap.

**Decision:** `open_session()` and `request_closing()` in
`realtime/loop.py`, called after `session.update()` and on request
respectively, giving voice the same open-and-close shape as text.
`END_SESSION_NUDGE` moves out of `conversation/loop.py` into the shared
`conversation/prompt.py` and both loops import it from there — a wrap-up
that differed by modality would make these two different tutors, which is
the opposite of what a shared system prompt is for.

**Ending a voice session is now Enter, not Ctrl+C.** This is a
consequence, not a preference: an interrupt tears the task down mid-await,
which leaves no way to send the nudge and play the answer back. A stdin
watcher task (only when stdin is a TTY) sets a flag, sends the nudge, and
the event loop breaks after that response finishes playing. Ctrl+C still
works as a hard abort, now explicitly the path that skips the wrap-up.

**Status:** Decided (2026-08-15) — 178 tests pass, 3 new against a fake
connection that records what goes over the protocol: an opening
`response.create` is sent, the closing sends the nudge item *then* asks
for the response, and both loops end sessions with the same nudge object.
The audio and event plumbing around them stays untested as before, since
it needs real devices.

**Not verified live — needs a real voice session with a microphone**,
which is a different bar from the offline tests and the reason this isn't
being called confirmed: that the tutor now greets and asks its first
question unprompted, and that pressing Enter produces a spoken wrap-up
before the summary. Added to `backlog.md`.

**Asymmetries deliberately left in place**, since they are inherent rather
than accidental: voice runs `gpt-realtime-mini` against text's
`gpt-5.4-mini`, so rule-following validated in text does not transfer;
voice still can't reliably persist mistakes (#22, and #44's
transcript-graded approach is the proposed fix); the voice loop handles
API `error` events while the text loop has no equivalent and would raise;
and the text loop's tool-call loop has no iteration cap, which the voice
loop's event structure makes impossible.

---

## 49. `_infer_domain` folder fallback — phase 1 of 4, honestly scoped

**Context:** `backlog.md` had an open item: `_infer_domain`
(`sessions/service.py`) falls through to `DEFAULT_DOMAIN` (`"general"`)
when a note has neither `domain:` frontmatter nor a tag — found via the
real `TCP.md` note, which has neither. That `"general"` bucket then
competes as a real domain inside `recommend_domain()`'s rotation
(`mistakes/service.py`), which picks whichever domain has gone longest
without tracked activity.

Discussed with the user a 4-phase plan, in this order: (1) fall back to
the vault's top-level folder as a domain signal, (2) an embeddings-based
semantic classifier — each domain already in use (frontmatter/mistakes.db)
as a class, unclassified notes matched against those classes by
similarity, with a confidence threshold below which no label is forced
(same honesty pattern as #45's `estimate_mastery` reporting absence
instead of a faked score), (3) neighbor-vote inference via
`related_notes()`, staged *after* (2) rather than before it — checked
against the real vault first: `TCP.md`'s direct neighbors (`Handshake`,
`TCP-IP`, `UDP`, `Transport layer`, `OSI model`, `protocols`,
`network protocols`...) have no domain either, so neighbor-voting today
would find nothing to inherit; it only becomes useful once (2) has raised
label density, (4) deprioritizing `"general"` inside `recommend_domain()`
instead of treating it as a domain like any other.

This entry covers phase 1 only.

**Decision:** `_domain_from_folder(note)` added to `sessions/service.py`,
plugged into `_infer_domain` as the last step before the `"general"`
fallback — after frontmatter, language-title match, and tag, so nothing
that already resolved changes behavior. Takes the note's path relative to
`get_settings().vault_path`; if the note sits directly at the vault root
(no subfolder), returns `None` same as before. Otherwise the top-level
folder name, lowercased with spaces replaced by hyphens (e.g.
`Signal Processing/` → `signal-processing`), becomes the domain.

**Honest finding, verified against the real vault, not assumed:** this
phase changes the domain of **zero real notes today**. Every note that
lives in one of the vault's 6 topic folders (`Chemistry/`, `Physics/`,
`Signal Processing/`, `Artificial Intelligence/`, `Theory of
Computation/`, `Maths/` — 193 notes total) already has an inline tag that
resolves before the folder fallback is ever reached — confirmed by
loading the real vault and checking, per note, whether frontmatter/tag
would already have produced a domain before this change (they all do).
`TCP.md` itself sits at the vault root, not in a folder, so this phase
does not touch the case that motivated it — `_infer_domain('TCP')` still
returns `"general"` after this change, unchanged. This is a legitimate
safety net for notes that get organized into a folder in the future
without also being tagged, not a fix for the present gap — phases 2/4
are what actually move the real number.

The real number, measured by loading the actual vault (not a hand-rolled
shell loop — an earlier estimate given informally in conversation,
"~94% of root notes untagged," was wrong due to a bash word-splitting bug
on filenames with spaces; this is the corrected, code-path-verified
count): of 1560 notes total, 1367 sit at the vault root (no folder
signal available at all). Of those, 1030 have no `domain:` frontmatter,
and **790 have neither domain frontmatter nor any tag** — those are the
notes that fall to `"general"` today, `TCP.md` among them. That 790 is
the real target for phases 2 and 4, not this one.

**Status:** Decided (2026-08-16) — 181 tests pass (3 new: folder fallback
resolves a real-shaped untagged note in a single-word folder, a
multi-word folder name normalizes to kebab-case, and frontmatter still
wins over folder when both are present). Verified against the real vault
via the actual loader/`_infer_domain` code path: 193 real notes live in a
subfolder, 0 of them change domain because of this fix;
`_infer_domain(get_note('TCP'))` still returns `"general"`, confirming
both "no regression" and "gap still open." Phases 2–4 are not scoped yet
— tracked in `backlog.md`, to be designed and logged here individually
when picked up, not batched into this entry ahead of time.

---

## 50. `recommend_domain` deprioritizes `"general"` — phase 4 of #49's plan

**Context:** #49 named 4 phases for the `_infer_domain`-falls-to-`general`
gap. Picked up phase 4 next (out of order relative to #49's own listing,
by explicit user choice) since it's the cheapest of the remaining three
and the only one with a real effect on today's actual data — phase 2
(embeddings classifier) and phase 3 (neighbor-vote) both need real label
density to do anything, which #49 confirmed the vault doesn't have yet
around the motivating `TCP.md` case.

Before this, `recommend_domain()` (`mistakes/service.py`) picked whichever
domain had gone longest without tracked activity, treating `"general"`
exactly like any real domain — so a session that landed in `"general"`
(e.g. a TCP session, per #49) could make `"general"` win a future
automatic-mode rotation over a domain the learner actually named.

**Decision:** `recommend_domain()` now excludes `UNTRACKED_DOMAIN`
(`"general"` — a local constant in `mistakes/service.py`, deliberately not
imported from `sessions/service.py`'s `DEFAULT_DOMAIN` of the same value,
since `sessions` already imports from `mistakes` and the reverse import
would cycle) from the rotation whenever at least one real domain has any
tracked activity. `"general"` is only returned when it's the *only*
domain with tracked activity at all — the same "real signal is absent"
shape `_find_blind_spot_topic` already uses for automatic mode's
cold-start case, applied one level up (domain selection instead of
concept selection).

**Status:** Decided (2026-08-16) — 183 tests pass (2 new: a real domain
wins over a more-stale `"general"` entry; `"general"` is still returned
when it's the only domain tracked, so automatic mode doesn't regress to
`None` in that case). Verified against a copy of the real `mistakes.db`,
not just synthetic fixtures: with the real data (`languages`,
`classical-ml`, `math-foundations`, no `"general"` entries currently)
`recommend_domain()` returns `"languages"`; inserting a `"general"`
mistake backdated 90 days (older than every real domain's last activity,
enough to have won under the old raw-staleness rule) still leaves
`"languages"` as the pick — confirming the deprioritization holds against
real data, not just the synthetic ordering the unit tests construct.

---

## 51. Embeddings-based domain classifier — phase 2 of #49's plan, writing into the vault

**Context:** Picked up phase 2 next, per `backlog.md`. Each domain already
in real use elsewhere in the vault (via `infer_domain`) as a class;
unclassified notes matched against those classes by embedding similarity,
with a confidence threshold below which nothing gets forced — same
honesty pattern as #45.

**Where results live — the consequential fork, decided explicitly with the
user against my own recommendation:** I proposed a backend-owned cache
(new table, vault stays read-only like every other module today) on
provider-resilience grounds (#2: an embedding engine should be swappable
without touching durable data). The user chose the other option: write
`domain:` directly into each classified note's real frontmatter. This is
the first place this project writes to the vault instead of only reading
it — a deliberate, explicit choice, not a default. Consequence for #2's
principle: raw embedding vectors are never persisted anywhere (centroids
are recomputed from source notes on every run), so a future embedding-
provider swap only needs a rerun, not a migration — the *domain labels*
this run produces are durable vault content the same way any frontmatter
the user writes by hand is, deliberately outside that principle's scope.

**Decision:** New `classification/` module (`models.py`/`service.py`/
`cli.py`, `uv run learning-os-classify-domains --apply`, dry-run by
default). `embed_texts` added to `llm_client.py` (new
`openai_embedding_model` setting, `text-embedding-3-small`) — provider
specifics stay isolated there, matching every other provider call in this
project. `infer_domain` promoted from `_infer_domain` (`sessions/
service.py`, was private) since `classification/service.py` needs the
same resolution logic both to find which notes already have a real domain
(the classes) and which fall to `general` (the candidates) — no
duplicated logic between the two modules.

Classes are built from every note `infer_domain` already resolves to a
real (non-`general`) domain, one centroid per domain (the average
embedding of that domain's notes). A candidate note's domain is whichever
centroid it's most cosine-similar to, if that similarity clears
`DEFAULT_CONFIDENCE_THRESHOLD` (0.6, unturned like the other magic
numbers in this codebase) — below it, left unclassified, same as today.
`apply_classifications` inserts `domain: <label>` via a text-level splice
at the frontmatter's closing `---`, not a YAML round-trip, so it can't
reformat/reorder anything the user wrote by hand; skips a note that
already gained a `domain` key since classification ran, rather than
clobbering it.

**Real finding, not assumed: the first pass was actually bad, and got
fixed before touching a single real file.** Running the classifier
against the real vault with no extra filtering produced 31 "classes" from
`infer_domain`'s existing tag fallback (`note.tags[0]`) — most were real
domains (`chemistry`, 56 notes; `physics`, 49; etc.), but several were
single-note tags (`define`, `ideas`, `statistics`, `philosohy`,
`hashtag`, `infomatica`, `datastructures`, `maths`, `english`) and one,
`transconcept` (25 notes: `Object`, `Callback`, `Event`, `Serialization`,
`Cluster`...), was a real, well-populated *meta*-tag for cross-cutting CS
concepts, not a subject domain at all. Unfiltered, ~34% (25/74) of the
dry run's results landed in one of these — `JavaScript` and `WebSocket`
both got classified as `transconcept`, which is wrong. Caught before any
write happened, reported to the user with the real numbers, and fixed
with two new constants: `MIN_CLASS_SIZE = 5` (drops every true one-off
automatically — a count-based filter needs no per-tag judgment call) and
`EXCLUDED_CLASS_DOMAINS = {"transconcept"}` (an explicit, user-confirmed
exclusion for the one case count alone can't catch, since a meta-tag can
be just as well-populated as a real domain). Re-run after the fix: 19
clean classes, 49 notes classified, zero landing in a non-domain class —
manually reviewed the full list, every match is a sensible one
(`'Finite automata' -> automata`, `'Policy-Based & Actor-Critic Methods'
-> reinforcement-learning`, etc.).

**`TCP.md` itself, checked directly: still not fixed, honestly, and for a
different reason than phase 1's.** Its best match against the real
centroids is `transconcept` at 0.527 — excluded by name, and below
threshold regardless. No `networking` class exists anywhere in this
vault's real domain signal (no networking note has ever been tagged or
frontmattered with a domain), so there is nothing for phase 2 to match it
against — this isn't a threshold-tuning problem, it's a real absence of
labeled data in the one area that motivated the whole investigation.
Fixing that needs either a real networking note getting a real domain
label some other way (manually, or a future session), or phase 3
(neighbor-vote) finding a *labeled* neighbor once density is higher
elsewhere in the graph — neither is true yet for this specific cluster.

**Superseded by #70 (2026-12-17):** the classifier is deleted; the vault robots decide where a note lives, and notes inherit domain from their home map. The labels it wrote stay in the vault.

**Status:** Decided (2026-08-16) — 192 tests pass (9 new, all against a
fake embedder injected via `_embed_fn`, no real API calls in the offline
suite: general-domain exclusion, `MIN_CLASS_SIZE` and
`EXCLUDED_CLASS_DOMAINS` filtering, above/below-threshold classification,
the no-labeled-classes short-circuit, and three `apply_classifications`
cases — no existing frontmatter, existing non-domain frontmatter
preserved, and skipping a note that already has a domain). Applied for
real against the real vault, with the user's explicit go-ahead
immediately before writing: `--apply` wrote `domain:` into 49 real notes,
confirmed after the fact via `git diff` in the vault repo (currently at
`~/Documents/Obsidian-Digital-Brain`, git-tracked) — every write is a
clean 4-line frontmatter insertion with the body otherwise byte-identical,
including on notes that already had unrelated uncommitted edits pending
in the same file (`Agent Concepts.md`, `LLM & Generative Models.md`, `AI
branches.md` — the insertion layers on top of the user's own pending
edit without touching it). Real API cost: embedding ~1,150 notes
(centroid sources + candidates) against `text-embedding-3-small`, a
fraction of a cent. Phase 3 (neighbor-vote) is next per `backlog.md`, and
now has real data to work with in the domains phase 2 touched, even
though the TCP cluster specifically still has none.

---

## 52. Discovering new domains by clustering, and seeding `networking` — closing the TCP case for real

**Context:** #51 built a *supervised* classifier: it can only assign a
note to a domain someone already used somewhere. `TCP.md` stayed
unclassified because no `networking` domain existed anywhere in the
vault's real signal — not a threshold problem, an absence-of-labels
problem, as #51 stated honestly. Asked to actually close that gap: find
what real topics exist among the 741 still-unlabeled notes, and propose
new domains grounded in their real content, not guessed.

**Decision:** One-off exploratory clustering pass (not added to the
permanent codebase — a script, not a new module): embed all 741
`general`-bucketed notes, then greedily group them by cosine similarity
against running cluster centroids (threshold 0.64), same math as #51's
classifier reused for a different purpose (discovery instead of
matching). Produced 528 clusters from 741 notes (411 singletons — most
notes genuinely don't share a tight topic with anything else unlabeled),
11 of them ≥5 members. Reviewed every one manually before proposing
anything — this did **not** auto-create domains from cluster output.

Two of the 11 clusters were the same real topic split by the greedy,
order-dependent algorithm (`Ethernet/Link layer/Transport layer/
Application layer/TCP-IP/OSI model/Packet`, 7 notes, and `Internet/
internet protocols/ip/Internet layer/network protocols/TCP`, 6 notes) —
merged by hand into one `networking` domain, 13 seed notes including
`TCP` itself. One cluster (`Ser un buen hombre/Sustitutos de la
masculinidad/Societal analysis/Honor/MASCULINITY/Masculinity crisis`, 6
notes) was clearly non-technical personal/sociology content, not tutoring
material — flagged to the user explicitly rather than assumed either way;
excluded by their choice, not mine.

Presented all 9 candidates with their real member lists before writing
anything. User approved 8 (all but the non-technical one): `networking`
(13), `linux` (15, merging the `Disks and Filesystems/.../Linux
Fundamentals` and `Unix-like OS/Minix/GNU-Linux/Linux/GNU` clusters the
same way), `javascript` (10), `algorithms` (8), `databases` (7),
`computer-architecture` (6), `data-structures` (6), `bash-scripting` (5).
70 notes seeded via `apply_classifications` (the same function #51
built — confidence 1.0, since these are manually curated, not
threshold-matched). Re-ran `learning-os-classify-domains`: the 8 new
domains, now real classes with real centroids, matched 32 more real
notes on their own — `packet switching`, `HTTP`, `Socket`, `TLS`, `FTP`
→ `networking`; `glibc`, `kernel`, `Boot Process` → `linux`; etc. Applied
after showing the list and getting explicit confirmation, same as every
other real write in #51.

**`TCP.md` itself: `domain: networking`, confirmed by reading the file
directly.** The case that started the whole #49 investigation is closed
— not by a smarter matching algorithm, but by there finally being a real
`networking` domain for it to belong to.

**Deferred, not decided: multiple domains per note.** Asked whether
genuinely cross-cutting notes (e.g. a note relevant to both `networking`
and `cybersecurity`) should get more than one `domain:`. Recommendation
given, not yet acted on: scope it narrowly if it happens — `domain:` as a
vault frontmatter list is a small, additive change (YAML already supports
it, `_insert_domain_frontmatter` would need a "note already has a domain
list" case), but `MistakeEntry.domain`, `SessionPlan.domain`, and
`recommend_domain()`'s rotation are all typed as a single `str` throughout
the durable data model and the `tools.md` contract — making a session or
a mistake genuinely multi-domain is a real schema change with its own
ripple effects (which domain's spaced-repetition clock does a shared
mistake update? does it count toward both domains' `recommend_domain`
staleness?), not a small addition alongside this one. Not scoped, no code
written — a future decision on its own, if it turns out to matter once
more notes carry multiple genuine domains than today's clustering found
(none of the 9 candidate clusters actually overlapped with each other in
this pass).

**Status:** Decided (2026-08-16) — no new automated tests: this session
produced curated, one-time domain-seeding decisions (which real notes
belong to `networking`, `linux`, etc.), not new reusable logic —
`apply_classifications` and the classifier itself were already covered by
#51's suite (192 tests, still passing, untouched by this entry). Verified
against the real vault directly: 102 more real notes now carry a real
`domain:` (70 seeded + 32 classified against the new classes), unlabeled
count dropped from 741 to 639, and `TCP.md` — read directly, not
assumed — now says `domain: networking`.

---

## 53. Phase 3: neighbor-vote inference (`related_notes`)

**Context:** Last of #49's four phases. `backlog.md` had flagged it as
possibly redundant with #52's clustering — checked against the real vault
before writing any code, not assumed: with the domains #51/#52 already
seeded, 344 of the 639 still-unlabeled notes have at least one real
neighbor with a domain, and 292 have a clear plurality among them. Real
signal, worth building.

**Decision:** New `classification/neighbor_vote.py`,
`classify_by_neighbor_vote(vault_path, min_votes)`. For each note
`infer_domain` leaves at `general`, collects the real domain of every
graph neighbor (`VaultIndex.related` — mutual/outgoing/incoming tiers,
combined, run against a local index built from the same `load_vault` call
rather than the cached global one, matching #51's pattern), excluding
neighbors with no domain or with a domain in `EXCLUDED_CLASS_DOMAINS`
(same list #51 built for `transconcept`). Assigns the plurality domain if
it clears `min_votes` and isn't tied with another domain; confidence is
vote share, not a similarity score, but read by `apply_classifications`
the same way regardless of which method produced it.
`learning-os-classify-domains` gained `--method {embeddings,neighbor-vote}`
rather than a second CLI — same action (classify unlabeled notes),
different signal, same writer underneath.

**`min_votes` tuned against real evidence, not guessed:** the naive
threshold (`>= 2` votes, no tie) produced 123 real matches, but manual
review of the list surfaced two real mislabels — `Windows` and `MS-DOS`
both matched `linux` at 2/2, because both are *contrasted with* Linux in
their linking notes, not part of it. Raising the bar to `>= 3` (this
module's default) dropped the result to 64 and removed both mislabels on
review — nothing that looked wrong at `>= 2` survived being wrong at
`>= 3`, and nothing that looked right at `>= 2` was lost either.

**Two honest borderline cases left in, not silently smoothed over:**
`macOS` and `Android` both matched `linux` at full 1.00 confidence (every
labeled neighbor agreed) — not noise, but a real naming-scope question:
neither is actually Linux, and the `linux` domain #52 seeded reads more
like "Unix/OS-family fundamentals" in practice than strictly Linux
itself. Not fixed here — flagged to the user, who chose to apply them
as-is rather than have me unilaterally rename or exclude.

**Status:** Decided (2026-08-16) — 197 tests pass (5 new: clear-plurality
classification, a tied vote produces no result, below-`min_votes` is
excluded (and the same case passes at a lower `min_votes`),
`EXCLUDED_CLASS_DOMAINS` neighbors don't count toward the vote or its
denominator, and a note with no neighbors stays unclassified). Applied
for real against the real vault, confirmed with the user first: `--apply`
wrote `domain:` into 64 more real notes (`UDP`, `JWT`, `init`,
`HTTP requests`, `ARP`... — spot-checked `UDP.md`'s diff directly, a
clean 4-line insertion). Unlabeled count: 639 → 575. All four phases of
#49's plan are now built.

---

## 54. Lowering neighbor-vote to `min_votes=2`, with a real manual review instead of a blanket threshold change

**Context:** Asked to lower #53's `min_votes` default (3) back to 2 and
manually review the doubtful results, rather than accepting #53's
tradeoff (fewer notes, no known errors) as final.

**What manual review actually means here, not just re-running the
threshold:** re-ran `classify_by_neighbor_vote(min_votes=2)` against the
vault as it stood after #53 (575 unlabeled, more labeled neighbors
available than when #53's own `min_votes` comparison was done) — 107
candidates. Rather than trust confidence scores, read the real note
content (not just titles) for every result that looked structurally
risky: every exact `2/2` vote (highest risk, same shape as the
`Windows`/`MS-DOS` cases #53 already found), plus every low-vote-share
multi-way split. Found 18 real errors this way (~17% of the 107),
several by actually opening the note rather than guessing from the
title — `ultra-learning` reads as a self-directed study methodology
(`Metalearning`/`Focus`/`Drill`/`Retrieval`...), not a `classical-ml`
concept, but collided with ML's own "meta-learning" term through a
same-named neighbor; `deep learning`'s own text says "subconjunto de
Machine Learning," and a real `deep-learning` domain already exists, but
lost the plurality to `agents-llm` by one vote; `Windows.md` is a
genuinely empty note, so any domain assigned to it is meaningless.
Confirmed several borderline cases as actually fine by reading them
too — `device`/`storage device` both explicitly discuss the Linux `/dev`
convention in their own text, so `linux` isn't a stretch there the way it
was for `Windows`/`MS-DOS`.

**Full list of the 18 excluded, by failure pattern:**
- *Contrasted-with, not part-of* (the `Windows`/`MS-DOS` pattern from
  #53, recurring): `Windows`, `Wininit.exe`, `MS-DOS`, `Comandos de
  compilación Mingw` (targets Windows despite using GNU tools).
- *Wrong domain entirely*: `GUI` → `bash-scripting` (the opposite of a
  shell), `ultra-learning` → `classical-ml`, `deep learning` →
  `agents-llm` (should be `deep-learning`, which exists), `client-server
  model` → `databases` (a general architecture concept, not DB-specific).
- *Too generic for any single domain*: `Python objects`, `PYTHON
  ROADMAP`, `Python interpreter` (all → `agents-llm`, purely because
  Phase 2's `agents-llm` class absorbed general "Python Tooling &
  Libraries" notes — see the naming-scope caveat below), `programming
  language`, `interface`, `server` (the most split vote of the whole run:
  5 different domains competing, confidence 0.33 — the split itself was
  the tell), `software application`, `USB flash drive`, `PCI devices`,
  `stock firmware`.

**Naming-scope pattern, not a new one — the same caveat #53 already
raised for `linux`/macOS/Android, now visibly hitting `agents-llm`
too:** several of the 18 exclusions trace back to a domain seeded in #52
being broader in practice than its name suggests. `agents-llm` absorbed
general Python-tooling notes during #52's clustering, which is why
`Python objects`/`Python interpreter`/`PYTHON ROADMAP` all pulled
`agents-llm` votes from real neighbors — not classifier noise, but a
domain whose real membership is wider than its label. Not renamed or
re-scoped here; flagged for whoever revisits domain naming next.

**Decision:** Applied the other 89 (`107 - 18`) via the existing
`apply_classifications`, no code changes — this was a manual curation
pass over `classify_by_neighbor_vote(min_votes=2)`'s output, not a change
to `DEFAULT_MIN_VOTES` (still 3) or any classifier logic. `min_votes=2`
stays an explicit CLI override (`--min-votes 2`) for a human-reviewed run
like this one, not the shipped default — #53's own finding (naive `>= 2`
lets real mislabels through) still stands as the reason for that.

**Status:** Decided (2026-08-16) — no new tests (curation, not logic;
`classify_by_neighbor_vote` and `apply_classifications` are already
covered by #51/#53's suite, 197 tests, still passing, untouched).
Verified directly against the real vault: `Windows.md` and `deep
learning.md` confirmed to still have no `domain:` (correctly excluded);
`GRUB.md` confirmed to have `domain: linux` (correctly applied). Vault
total: 1560 notes, **1074 (68.8%) now carry a real domain**, 486 (31.2%)
still don't — up from 985/1560 (63.1%) before this entry.

---

## 55. Second clustering pass over neighbor-vote's "stuck" notes — four new domains, two folded into existing ones

**Context:** Of the 486 notes still without a domain after #54, 164 sit in
a specific dead end: they have real graph neighbors (so `#53`'s
neighbor-vote isn't skipping them for lack of signal), but *none* of those
neighbors carry a domain either — the exact shape of the original `TCP`
problem `#49` opened with. Re-ran `#52`'s clustering approach (embed each
note's title+body, greedy nearest-centroid clustering, similarity
threshold 0.5), scoped to just these 164 notes instead of the whole vault.

**Result:** 98 clusters, 81 of them singleton/pair noise. 17 clusters had
3+ members. Presented each real cluster's actual titles to the user
(not just a proposed name) and got an explicit decision per cluster,
rather than assuming size alone justifies a new domain:

- **`python` (new, 5 notes)** — CPython, Global Interpreter Lock, PyPy,
  IPython, bytecode. No `python` domain existed; without one, these would
  have drifted into `agents-llm` by neighbor-vote later, repeating the
  exact naming-scope problem `#54` just flagged for that domain. Creating
  this domain doesn't fix already-mislabeled `agents-llm` notes (that's
  still the open "revisit `agents-llm`/`linux` scope" backlog item), but
  stops it from getting worse going forward.
- **`frontend` (new, 8 notes)** — Create React App, React Project
  Structure Reference, Vite, Virtual DOM, Rendering (5, one cluster) +
  TailwindCSS, CSS, CSS box model (3, a second cluster, same domain by
  user choice). Kept separate from the existing `javascript` (12 notes)
  domain rather than folded in — user's call, on the reasoning that
  React/CSS is libraries-and-styling, not the language itself.
- **`software-engineering` (new, 9 notes)** — three small clusters folded
  into one domain by user choice: Microservices/Microservice/Software
  architecture; Software Development Kit/Software development/Integrated
  Development Environment; Software Quality Standards/Models. Meta/generic
  content, similar in kind to what `#51` excluded via
  `EXCLUDED_CLASS_DOMAINS` — created anyway per explicit user decision,
  not by the classifier's own default judgment.
- **`personal-development` (new, 11 notes)** — Tactical masculine virtues,
  Ser un buen hombre, Sustitutos de la masculinidad, Societal analysis, Lo
  que está pasando, Honor, Male role according to psychology, Evolutionary
  psychology, Maestría o dominio, Masculinity crisis, Coraje. The first
  non-technical domain in the system. Two smaller non-technical clusters
  found in the same pass — dance (3 notes: Dancing, Bachata, Cumbia) and
  personal finance (3 notes, Spanish: Presupuesto de proyectos, Costo de
  venta, Gastos) — were explicitly left unlabeled: user chose to include
  only the 11-note cluster, both because of its size and because the
  smaller two sit right at `MIN_CLASS_SIZE`.
- **Folded into existing domains, not asked as a separate question** (low
  stakes, unambiguous fit): MIMD/SISD/Flynn Taxonomy (3) and
  Mutex/race condition/semaphore (3) → `computer-architecture`, already
  the closest existing home for CPU/systems content, +6 total; X Window
  System/Linux compositor/Hyprland (3) → `linux`, +3.
- **Left alone, not proposed as anything:** a 4-note cluster ("PLAN",
  "ENLARGEMENT", "Detailed description of device measures", "General
  advice TD") too ambiguous to confidently name — didn't read the notes
  or guess a label, just excluded it from the batch. Also skipped:
  Unicode/UTF-8/encoding (5 notes, too generic for a domain of its own,
  same reasoning as `#51`'s exclusions), `.csv`/`.tsv`/file format (3,
  too small), Scientific knowledge/Science/Metodología (3, too generic).

**Decision:** Applied 42 total classifications via the existing
`apply_classifications` — no code changes, this is data curation +
extending the set of known domains, same pattern as `#52`'s seeding.

**Status:** Decided (2026-08-16). `uv run pytest`: 197 passed, unchanged
(no logic touched). Vault total: 1560 notes, **1116 (71.5%) now carry a
real domain**, up from 1074/1560 (68.8%) before this entry. Vault git repo
committed separately (271 pure-frontmatter files from `#54`'s batch, then
this entry's 42 — both verified programmatically to be *only* a `domain:`
frontmatter addition with zero other diff, to avoid entangling with the
user's own concurrent note-writing in the same repo); ~40 notes where my
`domain:` write landed in the same file as unrelated user content edits
were deliberately left uncommitted for the user's own review.

## 56. Rescope `linux` and `agents-llm` — split into `operating-systems`, `knowledge-representation`, `python`

**Context:** `backlog.md` had an open item (surfaced in #53/#54) flagging
that `linux` (81 notes) and `agents-llm` (36 notes) read broader than
their names suggest — an artifact of #52's clustering, which seeded
domains from whatever a cluster's centroid happened to group, not from a
deliberate taxonomy. Queried live membership of both domains against the
real vault and found each was actually two or three distinct groups glued
together under one label:
- `linux` (81): ~53 genuinely Linux-specific notes; ~20 general OS/
  systems-programming fundamentals with nothing Linux-specific about them
  (`process`, `fork`, `exec`, `kernel`, `daemon`, `CPU scheduler`,
  `Inter-Process Communication`, `device`, `hardware`, `firmware`,
  `computer program`, `software`, `storage device`, `symlink`,
  `library (linux)`, `portability`, `multi-process architecture`,
  `operating system`, `orphan process`, `kernel module`, `kernel panic`);
  ~7 notes about entirely different OS families (`macOS`, `iOS`,
  `Android`, `UNIX`, `Unix-like OS`, `Minix`, `GNU`).
- `agents-llm` (36): ~26 genuine agents/LLM notes, including an 8-note
  knowledge-representation sub-cluster (`Knowledge Graph`, `Ontology`,
  `RDF`, `SPARQL`, `Symbolic AI`, `GraphRAG`,
  `Knowledge Representation & Graphs`, `Property Graph`); ~10 generic
  Python/data-science tooling notes (`NumPy`, `Pandas`, `Matplotlib`,
  `Seaborn`, `ScikitLearn`, `PyTorch`, `Jupyter Notebook`, `Python`,
  `Python Modules`, `Python Tooling & Libraries`) that belonged in the
  already-existing `python` domain (5 notes, from #55), not `agents-llm`.

User confirmed the direction (move notes into correctly-scoped domains,
creating new ones where warranted) and, via two follow-up questions,
resolved the two open sub-decisions explicitly rather than leaving them
to my judgment: the ~7 other-OS-family notes fold into the new
`operating-systems` domain rather than staying under `linux`; the 8-note
knowledge-representation cluster gets its own new `knowledge-representation`
domain rather than staying folded into `agents-llm`.

**Decision:** Reclassified 46 notes total — 28 (`linux` →
`operating-systems`, the 20 fundamentals + 7 other-OS-family notes), 8
(`agents-llm` → `knowledge-representation`), 10 (`agents-llm` → `python`).
This is a *reassignment* of an existing `domain:` value, not filling in a
missing one, so it bypassed `apply_classifications` (which deliberately
skips notes that already carry a domain, per #54/#55's write path) — used
a small one-off script instead that asserted each target file had
exactly one `domain:` line matching the expected old value before
overwriting it, verified against a dry run before any write. No changes
to `classification/service.py` or `apply_classifications` itself; this is
data curation, same category as #52/#55's seeding, just a rename/move
instead of a fill.

**Status:** Decided (2026-08-16). `uv run pytest`: 197 passed, unchanged
(no logic touched). Vault git diff confirmed programmatically: all 46
files show exactly one line changed (`domain: <old>` → `domain: <new>`),
zero other diff — committed as a single vault commit. Domain counts after
this entry: `linux` 81 → 53, `agents-llm` 36 → 18, `operating-systems`
(new) 28, `knowledge-representation` (new) 8, `python` 5 → 15. Total
notes carrying a domain unchanged at 1116/1560 (71.5%) — this entry only
moves existing labels, doesn't add new ones. Closes the `backlog.md`
"Revisit `agents-llm` and `linux`'s scope" open item.

---

## 57. Preferring tracked concepts over blind graph traversal, for every domain — not just languages

**Context:** `backlog.md`'s "Extend the 'prefer tracked data over blind
graph traversal' fix beyond language domains" item. #31 fixed a real,
concrete pedagogy bug — an automatic-mode session opened by asking "how
many letters does Turkish have," because `create_session`'s
anchor+`related_notes` heuristic can't tell a reference/index note
(`Turkish alphabet.md`, a letter chart) from an actual practicable
concept, and happily pulled it into the concept list as a graph neighbor.
#31's fix was language-scoped only: `_language_concepts` now sources a
language session's concepts from `get_curriculum(language)` — real,
structured, already-being-practiced data — instead of vault traversal,
whenever curriculum data exists.

Every non-language domain (chemistry, physics, classical-ml, ...) still
has no equivalent. In `create_session`'s non-language branch:

```python
concepts = [anchor_title]
for note in related_notes(anchor_title):
    if len(concepts) >= max_concepts:
        break
    concepts.append(note.title)
```

`related_notes(anchor_title)` returns every 1-hop graph neighbor with no
notion of "is this something worth being quizzed on," exactly the defect
#31 fixed for languages. A chemistry session could just as easily pull in
`CHEMISTRY ROADMAP` (an index note) as a concept, the same shape of bug,
just never actually observed yet because no one filed a complaint like
the Turkish one for a non-language domain. Post-#44, `mistakes.db`/
`evidence` now hold real per-domain, per-concept tracked history for
every domain, not just languages — the data #31 lacked for this case now
exists.

**Why this isn't just "call `_language_concepts`'s pattern for every
domain."** `_language_concepts` *replaces* the anchor-derived concept list
outright, discarding `anchor_title` itself whenever curriculum data
exists — correct for languages, where Language-Lab's curriculum is more
authoritative than the vault heuristic even for a note the search
explicitly matched. It is not correct here: a chemistry or physics vault
note *is* the real content, not an index page standing in for the
subject, and a learner-directed session naming a specific topic (e.g.
`create_session("gradient descent")`) should still get `Gradient descent`
as a concept — silently substituting whatever else is tracked in
`classical-ml` instead would ignore what was actually asked for, a
regression `_language_concepts` doesn't risk (Language-Lab curricula
don't have single-note "topics" to override in the same sense).

**Decision:** keep `anchor_title` as `concepts[0]` unconditionally, in
both automatic and learner-directed mode — never overridden. Only reorder
how the *remaining* `max_concepts - 1` slots get filled from
`related_notes(anchor_title)`: a neighbor with real tracked evidence in
this domain (present in `get_learning_profile(domain)`) is preferred over
one with none, before falling back to `related_notes`' own existing order
to fill whatever's left. No candidate is dropped — this reorders, it
doesn't filter — so a domain with little tracked history still gets a
full concept list exactly as today, just increasingly favoring confirmed-
practicable concepts as more real evidence accumulates. New helper in
`sessions/service.py`:

```python
def _prefer_tracked_concepts(candidates: list[Note], domain: str) -> list[Note]:
    tracked = {estimate.concept.lower() for estimate in get_learning_profile(domain=domain)}
    preferred = [note for note in candidates if note.title.lower() in tracked]
    rest = [note for note in candidates if note.title.lower() not in tracked]
    return preferred + rest
```

applied as `_prefer_tracked_concepts(related_notes(anchor_title), domain)`
in place of the raw `related_notes(anchor_title)` call above. Placed in
the single shared `else` branch (not gated on `domain not in LANGUAGES`),
so a language with no curriculum data yet — which already falls through
to this same vault-traversal branch — benefits too, for free.

**Explicit non-goals**, named so they don't get silently assumed later:
this does not touch anchor selection (`search_notes`, automatic mode's
`recommend_review_scored`/`_prioritize_by_importance` pick) at all, and it
does not attempt to distinguish "reference note" from "practicable
concept" structurally (e.g. via note length, a frontmatter flag, or
category) — it only leans on whether a concept has ever actually been
quizzed, which is silent on a domain's first-ever session in it (nothing
tracked yet, so `_prefer_tracked_concepts` is a no-op and today's
existing blind-traversal risk is unchanged for a genuinely cold domain).
That residual gap is the same "no evidence yet" honesty this project
already accepts elsewhere (`decisions.md` #45) rather than a new problem
to solve here.

**Status:** Decided and built (2026-08-18). `_prefer_tracked_concepts`
added to `sessions/service.py`, wired into `create_session`'s shared
vault-traversal branch in place of the raw `related_notes(anchor_title)`
call, exactly as scoped — no changes to anchor selection.

`uv run pytest`: 238 passed (232 before — 6 new: reordering without
dropping candidates, case-insensitive match, a no-op when nothing in the
domain is tracked yet — all three direct unit tests on
`_prefer_tracked_concepts`; plus `create_session`-level tests confirming
a tracked related note is preferred over an untracked one, the anchor is
never overridden even when untracked itself, and an untracked domain
preserves today's existing order unchanged).

---

## 58. Real voice-session bug: mis-transcription and playback stutter, two targeted config/timing fixes

**Context:** User ran a real `learning-os-voice` electromagnetism session
(speakers, open mic — not headphones) and reported two problems: the
tutor "did not catch what I was saying," and the AI's voice was laggy
immediately after it started speaking. The session log
(`logs/60d700b2-....log`) confirms the first, concretely — in response to
"How would you explain the basic idea of electromagnetism?" the recorded
transcript reads:

> USER: Good riddance and be safe, Force. May the Force be with you.

That text has no relation to anything the tutor said or the topic under
discussion — the pattern (a plausible-sounding but unrelated stock
phrase) is a known Whisper failure mode on quiet, noisy, or otherwise
low-quality input, not a genuine mis-hearing of real words. The user's
setup (open mic + speakers, not a headset) is exactly the scenario where
this is most likely: room noise and the assistant's own voice have more
opportunity to reach the mic than with headphones, even with PipeWire's
`module-echo-cancel` (`realtime/audio.py`) doing its job.

For the lag: `Speaker.start()`/`open_session()` both run back-to-back at
session start (`realtime/loop.py`), and `open_session()` immediately
triggers the model to start talking. If the `paplay` subprocess hasn't
finished connecting to its PipeWire sink by the time the first
`response.output_audio.delta` events arrive, the very first response's
audio can stutter while the pipeline catches up — matching "laggy
immediately after it started speaking" specifically (a one-time startup
symptom, not a report of sustained lag throughout).

**Decision — two narrowly-scoped fixes, not a full audio pipeline
redesign:**

1. **`noise_reduction: {"type": "far_field"}`** added to the session's
   input audio config. Per the SDK's own documentation, `far_field` is
   explicitly recommended for "laptop or conference room microphones" as
   opposed to `near_field` for headsets — matches this setup exactly.
   Filters audio *before* it reaches VAD/transcription, which is
   documented to reduce both false-positive turn detection and this
   category of transcription failure.
2. **`transcription.language = "en"`**, but only when `plan.domain not in
   LANGUAGES`. The SDK's docs state supplying the language "improves
   accuracy and latency." Scoped to non-language domains deliberately: a
   Turkish-practice session's learner may genuinely be speaking Turkish,
   and forcing `"en"` there would actively hurt transcription instead of
   helping it — the exact class of mistake #31's language-domain handling
   already exists to avoid elsewhere in this project.
3. **`SPEAKER_WARMUP_SECONDS = 0.3`** sleep inserted between
   `speaker.start()` and `open_session()`. Not tuned against a real
   measurement of PipeWire/paplay handshake time — a defensible starting
   point (same "direction principled, magnitude isn't tuned" spirit as
   `SHAKY_SETTLED_THRESHOLD` elsewhere), long enough to clear typical
   subprocess/device connection overhead without adding a noticeably
   perceptible delay before the tutor starts talking.

**Explicitly not done:** no VAD `threshold` change (the default 0.5 was
kept — raising it trades quiet-speech sensitivity for noise robustness,
and there isn't yet evidence this was a VAD false-positive rather than a
transcription-quality problem specifically); no redesign of `Speaker`'s
write path into a queued/decoupled writer (the observed symptom points at
one-time startup latency, not sustained buffer starvation, so the
smaller, more targeted fix was preferred).

**Status:** Decided and built (2026-08-18) — `_session_config`
unit-tested directly (`noise_reduction` present; `language="en"` set for
a non-language domain, omitted for a language domain). `uv run pytest`:
241 passed (238 before, 3 new). **Not yet verified live** — this is a
config/timing change to real audio behavior that can only be confirmed by
actually running another voice session; added to `backlog.md`'s pending
real-session validation list.

**Superseded in part by #59**: the user tried again and hit deeper
problems this entry's fixes didn't touch — see #59.

---

## 59. Second real voice-session bug report: blocked event loop, audio cutoff at close, VAD fragmenting speech

**Context:** User tried `learning-os-voice` again after #58's fixes and
reported it was worse in new ways: the tutor interrupted them mid-answer
before they'd finished a thought; it "didn't capture what I was saying at
all"; a real API error appeared; the closing recap's audio got cut off
mid-sentence even though the transcript showed a complete sentence; and
the assistant's own voice sounded "raspy, buggy" specifically whenever it
was its turn to speak. The real session log
(`logs/1ee432b2-....log`) confirms concrete evidence for three of these,
independently of each other:

```
[03:37:48] USER: science.
[03:37:51] USER: Thank you.
[03:37:52] ASSISTANT: Sure, let's break it down a bit more...
[03:37:52] ERROR: RealtimeError(message='Cancellation failed: no active
  response found', type='invalid_request_error',
  code='response_cancel_not_active', ...)
[03:39:47] ASSISTANT: That's totally fine. If you feel ready to wrap up...
```

Three unrelated fragments where one continuous answer should be ("science."
then "Thank you." two seconds apart as *separate* transcribed turns) is
what a too-short silence-detection window looks like. The
`response_cancel_not_active` error is `realtime/loop.py`'s barge-in
handler (`connection.response.cancel()` on `input_audio_buffer.
speech_started` while `response_in_progress`) racing a response that had
already finished server-side by the time the cancel reached it — the
local flag and server state briefly disagreed. The ~2-minute gap
afterward is consistent with `response_in_progress` staying stuck `True`
from that point on, since nothing in the loop ever reset it except a
`response.done` event that, per the race above, may never have arrived
for that specific response.

**The "raspy, buggy" audio during the assistant's turn has a clean,
independently-confirmed root cause, found by reading the code, not
guessed:** `handle_tool_call` called `call_tool(name, **arguments)`
*synchronously* — real vault/SQLite I/O, including a first-ever
~2-second vault-index build (measured directly in this project's own
`test_retrieval_real_vault.py` timings) — directly inside the same
`async for event in connection:` loop that also feeds `Speaker.write()`
and reads the microphone. Tool calls happen almost every turn (rule 5
grounds before quizzing) and land right before the assistant starts
talking — exactly when audio delivery is most timing-sensitive. A
synchronous call of that duration stalls the entire event loop, including
whatever's mid-flight to the speaker, for its full length. This is the
single most likely explanation for choppy assistant audio specifically
correlated with "when it's its turn to speak," confirmed structurally
(the loop genuinely has no concurrency there today) even without a raw
audio capture to inspect.

**The audio-cutoff-at-close bug is also structural, not speculative:**
`response.done` means the server finished *generating and sending* audio
— it says nothing about whether `paplay` has finished *playing* what's
already been written to its stdin. The closing sequence broke out of the
loop and killed the speaker immediately on `response.done`, so whatever
was still buffered in `paplay` at that instant was cut off mid-playback,
even though the full text had already arrived via a separate transcript-
delta event stream (which is why the printed/logged transcript looked
complete while the audio wasn't).

**Decision — four targeted fixes:**

1. **`asyncio.to_thread` around `call_tool`** in `handle_tool_call`
   (`realtime/loop.py`). The single highest-confidence fix here: moves
   synchronous tool I/O off the event loop entirely, so it can no longer
   starve mic reads or speaker writes regardless of how long a given tool
   call takes.
2. **`Speaker.wait_until_drained()`** (`realtime/audio.py`): tracks bytes
   written and when the current playback run started, estimates
   outstanding buffered audio as `(bytes_written / bytes_per_second) -
   elapsed_wall_clock`, and sleeps that long before the closing sequence
   tears the speaker down. Deliberately *not* used for barge-in
   (`Speaker.restart()`) — barge-in's whole point is immediate cutoff.
   The arithmetic is split into a pure `_remaining_playback_seconds`
   function specifically so it's unit-testable without real subprocess
   timing.
3. **`silence_duration_ms: 800`** on `server_vad`, raised from the SDK's
   500ms default — directly targets the observed fragmentation, giving a
   longer thinking-pause room to not read as "done talking."
4. **Defensive `response_in_progress` reset** on an `error` event whose
   `code == "response_cancel_not_active"`: since the race means the
   response may already be done server-side without ever delivering its
   own `response.done` locally, forcing the flag back in sync is the
   self-healing move — the alternative (trusting the flag forever) is what
   plausibly produced the multi-minute stuck window.

**Explicitly not done, and why:** no change to the barge-in mechanism
itself (immediate `speaker.restart()` on speech-detected is correct
behavior, not the bug); no attempt to fully explain the ~2-minute gap
beyond the mechanism above, since reconstructing exact client/server
timing from a text log alone isn't possible — the fix targets the
concrete, reproducible race, not a guessed timeline. The `far_field`
noise-reduction/language-hint/warmup-delay fixes from #58 are unchanged
and still believed correct; nothing here contradicts them.

**Status:** Decided and built (2026-08-18). `handle_tool_call`'s
threading is directly tested by proving a concurrently scheduled task
keeps running while a fake slow synchronous tool call is in flight (a
real bug in that test's own fake-function signature was caught and fixed
during writing it — it needs to accept `name` positionally, matching
`call_tool`'s real signature, or the exception path fires before the
sleep and the test passes for the wrong reason). `_remaining_playback_
seconds` is directly unit-tested (positive backlog, caught-up, never-
negative, zero-bytes cases). `silence_duration_ms` is asserted in
`_session_config`'s output. The `response_cancel_not_active` reset and
`wait_until_drained`'s wiring into the closing sequence are not
automated-tested — consistent with this project's existing boundary that
the real event/audio orchestration in `realtime/loop.py` needs real
hardware to exercise (`test_realtime_loop.py`'s own stated scope).
`uv run pytest`: 247 passed (241 before, 6 new). **Not yet verified
live** — added to `backlog.md`'s pending real-session validation list,
alongside #58's still-open item (both need the same next real session to
check).

---

## 60. Console interleaving and stale-response bleed-through, from a third real voice session

**Context:** User asked to review the log of a third real voice session
(RAG/agents-llm domain, `logs/9c3985fd-....log`) and separately reported
that `learning-os-voice`'s console output was hard to read: `"You said:
..."` appeared to land in the middle of the assistant's still-printing
speech. Checking the log file itself first ruled out one explanation:
`"You said: ..."` never appears in the log file at all — it's a
console-only `print()`, never `log.write()`'d (`realtime/loop.py`'s
`conversation.item.input_audio_transcription.completed` handler). The log
file itself is one complete, timestamped line per turn, correctly
ordered.

So the reported mixing is a real console-rendering bug, and the RAG
session log gave the actual mechanism: `response.output_audio_transcript.
delta` is printed with `end=""` (no newline) as it streams in, building
the assistant's line up incrementally. If a barge-in cancellation races a
response that's already finishing server-side — the exact
`response_cancel_not_active` error #59 already found and saw recur in
this same session — stray `response.output_audio_transcript.delta` /
`response.output_audio.delta` events for the now-cancelled response can
still arrive afterward, with nothing to distinguish them from a live
one. Before this entry, the loop had no notion of "which response is
this event actually for" at all: it printed/spoke/logged whatever
arrived, whenever it arrived. A stray trailing delta printing without a
leading newline is exactly what lands mid-line and reads as the user's
transcript and the assistant's getting mixed together — and the same
stale audio, if written to a freshly `restart()`-ed speaker, is also a
second, independent contributor to #59's "raspy, buggy" audio complaint,
not just the blocked-event-loop cause already fixed there.

**Decision:**

1. **Track `current_response_id`**, set from `event.response.id` on
   `response.created`. Both delta handlers (`response.output_audio_
   transcript.delta`, `response.output_audio.delta`) and `response.done`
   now check `event.response_id`/`event.response.id` against it and
   `continue` (skip) on a mismatch — a stray event from an
   already-cancelled response no longer prints, plays, or gets logged as
   if it belonged to whatever comes next.
2. **Barge-in explicitly invalidates state, not just cancels.** On
   `speech_started` with a response in progress: after
   `response.cancel()`/`speaker.restart()`, also set
   `current_response_id = None` (so any further stray deltas fail the
   match above), clear `assistant_transcript` (so a later stray
   `response.done` — itself now filtered out by the id check, but kept as
   defense in depth — can't glue an abandoned partial sentence onto a
   later one), and reset `response_in_progress = False` directly, rather
   than waiting on a `response.done` that this same race has already
   shown can misbehave.
3. **`assistant_line_open` tracks whether the console cursor is mid-line**
   from an in-progress delta print. `"You said: ..."` and the
   `speech_started` `"[listening...]"` print now check it first and emit
   a newline before printing if so — the direct fix for the reported
   readability problem, independent of the staleness fix above (both
   contribute to the same visible symptom, from different mechanisms).

**Status:** Decided and built (2026-08-18). Not unit-tested: this logic
lives inside `run_voice_session`'s live event-processing loop, which
needs a real bidirectional event stream to exercise meaningfully and
falls inside the same stated boundary `test_realtime_loop.py` already
draws around real audio/event orchestration (`FakeConnection` there only
records outgoing calls, it doesn't support iterating incoming events).
`uv run pytest`: 247 passed, unchanged (no new tests — a real gap, not
silently accepted: worth revisiting if this class of bug recurs, by
building a proper fake async-iterable connection rather than continuing
to rely on real sessions to catch regressions here). **Not yet verified
live** — added to `backlog.md` alongside #58/#59, all three now needing
the same next real session to check together.

---

## 61. Opus-reviewed hardening pass on the whole real-time voice system

**Context:** After #58/#59/#60 (three real bug reports in three real
sessions, all in `realtime/loop.py`/`audio.py`), the user asked for a
deep review of the entire real-time voice system rather than continuing
to fix one report at a time. Reviewed by Claude Opus 5 as an independent
read-only agent, given the three prior entries as context and told to
verify their fixes were actually complete, not just present. It found 16
numbered issues, several proving that #59/#60's own fixes were
incomplete or, in one case, treating a self-inflicted symptom. Full
review transcript isn't preserved verbatim here; this entry records what
was decided and built from it, keyed to the reviewer's own numbering for
traceability.

**Decisions, in the order they mattered:**

1. **Deleted the barge-in `response.cancel()` call entirely** — the
   reviewer's finding #5, and the actual root cause of the error class
   #59 and #60 spent two entries building defenses around.
   `ServerVad.interrupt_response` defaults to `true`: the server already
   auto-cancels the in-flight response the instant it sees
   `input_audio_buffer.speech_started`. The client's own explicit cancel
   was racing the server's own cancel, which is exactly what produced
   every real `response_cancel_not_active` error seen in three separate
   session logs. Local cleanup (killing playback, invalidating
   `current_response_id`/the partial transcript) is still entirely the
   client's job and is unchanged; only the redundant network call is
   gone.
2. **Fixed `wait_until_drained`'s math for real** (finding #1) — #59's
   fix tracked bytes-written and playback-start time per *speaker
   lifetime*, not per response, so in any session with real idle gaps
   (the learner talking, thinking pauses) the elapsed-time term dwarfed
   the audio-time term and the estimate went permanently negative — a
   silent no-op on every closing recap after a normal multi-minute
   conversation, not just occasionally. Replaced with a virtual playback
   deadline (`_advance_deadline`, `realtime/audio.py`): each write
   advances a deadline from `max(deadline, now)`, so an idle gap can't
   manufacture false backlog, and a real backlog is still tracked
   correctly. Paired with finding #9 below, which also made `wait_until_
   drained` correct with respect to a queue that hasn't been fully
   written yet.
3. **`current_response_id` invalidation could make Enter stop ending the
   session** (finding #2) — the id filter #60 added meant a barge-in
   during the closing recap could `continue` past the very `response.
   done` the `break` was waiting on, since barge-in already nulls
   `current_response_id`. Fixed by treating a barge-in that happens while
   `closing_requested` as "the learner is done listening," breaking
   immediately rather than waiting for a response that may now never
   match.
4. **One `response.create()` per turn, not per tool call** (findings #3
   and #8). Real logs already showed a single response requesting two
   tool calls (`search_notes` then `get_note` in the same turn); calling
   `response.create()` after each one individually could double-create or
   starve a response depending on server timing, and each call was also
   `await`ed inline, blocking dispatch of every other event (including
   audio delivery and barge-in) for the tool's full duration. Tool calls
   are now dispatched as concurrent tasks the instant `response.
   function_call_arguments.done` arrives, tracked per response id; `
   response.done` awaits whichever of that response's tasks are still
   running, submits every output, and creates exactly one follow-up
   response if there were any.
5. **Ctrl+C could hang for minutes** (finding #4) — the "press Enter to
   finish" reader used `asyncio.to_thread(sys.stdin.readline)`; a thread
   blocked in a real `readline()` syscall cannot be cancelled by cancelling
   the *task* wrapping it, only by the process actually exiting, so
   `end_task.cancel()` did nothing and teardown could stall on Python's
   own executor-shutdown timeout. Replaced with `loop.connect_read_pipe` +
   `asyncio.StreamReader`, which responds to cancellation immediately.
6. **Resource acquisition moved inside the `try`/`finally`** (finding
   #7) — `load_echo_cancel_module`/`Speaker.start()`/task creation
   previously ran *before* the `try` started, so a failure partway through
   (e.g. `paplay` missing) leaked the just-loaded PipeWire module
   permanently, since the fixed source/sink names would then collide with
   the next run. Now guarded with `module_id`/`speaker`/`mic_task`/
   `end_task` sentinels the `finally` checks before cleaning up, plus a
   new idempotent `reap_stale_echo_cancel_modules()` called at the start
   of every session as a safety net for whatever a previous hard-killed
   run already leaked.
7. **Barge-in truncates the server-side item** (finding #6) — previously
   only local playback was cut; the server's conversation history kept
   the *entire* generated utterance, so the model could later refer to
   content the learner never actually heard, and the mismatch also
   reached #44's grading transcript. Now tracks bytes/time per audio item
   and sends `conversation.item.truncate` with an honest `audio_end_ms`
   estimate on barge-in.
8. **`Speaker.write()` decoupled from the dispatch loop** (finding #9) —
   `stdin.drain()`'s backpressure was awaited inline, so a slow-draining
   `paplay` blocked processing of every other event (barge-in detection
   included) for as long as the backlog took to clear — the same failure
   shape as the tool-call blocking in point 4, by a different mechanism.
   `Speaker` now queues writes and drains them from a dedicated writer
   task; `write()` itself just enqueues and returns.
9. **Transcription failures and unknown events are no longer silently
   dropped** (finding #10, part) — added a handler for `conversation.
   item.input_audio_transcription.failed` (previously invisible: the
   learner's turn would just vanish from both the console and the log,
   which #44's grader then scores as a gap with no explanation), and a
   catch-all `else` that logs any other event type at least once instead
   of ignoring it.
10. **Transcription model, keywords, and remaining tunables moved to
    `Settings`** (finding #10, part) — swapped the hardcoded `whisper-1`
    default (the model most associated with the near-silence
    hallucination pattern #58's bad transcript matched) for `settings.
    openai_realtime_transcription_model`, defaulting to `gpt-4o-mini-
    transcribe`; added `keywords: plan.concepts` so the transcription
    model gets the session's own domain vocabulary as a hint. Also moved
    `silence_duration_ms` and the `noise_reduction` type into `Settings`
    so either can be A/B'd against real sessions without a code change.
11. **Dead mic/end-request tasks no longer fail silently** (finding
    #11) — `_task_failure_logger` attaches to both via `add_done_
    callback`; a task we cancelled ourselves at teardown stays silent, an
    exception or an unexpected early finish (parec dying, `request_
    closing` raising) now prints and logs instead of leaving the learner
    talking to a mic that quietly stopped listening.
12. **Server-initiated disconnects no longer end the session in silence
    or a raw traceback** (finding #12) — wraps the dispatch loop's `
    WebSocketConnectionClosedError` and distinguishes a clean close that
    happened without `closing_requested` (logged explicitly, rather than
    looking identical to a normal ending).
13. **#60's console-newline fix, completed** (finding #13) — `_fresh_
    line()` is now called before every print that isn't itself a delta
    (`[thinking...]`, `API error:`, the closing summary), not just the two
    #60 originally guarded; a factored-out helper instead of the
    duplicated inline checks that made the gap easy to miss the first
    time.
14. **A dead `paplay` no longer crashes the session** (finding #15) —
    the writer task now catches `BrokenPipeError`/`ConnectionResetError`
    on write, logs, and stops feeding that (dead) process instead of
    propagating the exception into the dispatch loop.
15. **Partial assistant turns are no longer lost on an abrupt exit**
    (finding #16, part) — `finally` now flushes whatever's left in
    `assistant_transcript` (tagged `ASSISTANT (incomplete):`) before
    teardown, so a Ctrl+C or connection error mid-response still leaves a
    real trace in both the log and #44's grading input.
16. **`finish_session` no longer opens a second `SessionLog` handle on
    the same file** (finding #16, part) — gained an underscore-prefixed
    `_log` parameter (excluded from the tool schema, like `_chat_fn`);
    both loops now pass their own already-open log through instead of
    `finish_session` silently opening its own second handle on the same
    path. `get_event_loop()` calls in `audio.py` switched to the
    non-deprecated `get_running_loop()` (finding #16, part). `parec`/
    `paplay` stderr is now captured and logged instead of interleaving
    raw subprocess output into the transcript on the terminal (finding
    #16, part).

**Grading prompt mitigation, not a structural fix (finding #14):** a real
log showed a `USER:` line appearing chronologically after the `ASSISTANT:`
reply it was actually answering, because input transcription completes
asynchronously and can lag behind the model's own (much faster) response
generation. A full fix would mean reordering the log by conversation item
rather than by arrival time — out of scope here. Instead,
`grading_prompt.py` now explicitly tells the grader this can happen and
to judge a `USER:` line by what it actually answers, not strictly its
position in the file.

**Explicit non-goals, named so they don't get silently assumed later:**
- **Reconnect-on-disconnect.** The reviewer noted the SDK's own
  reconnect path (`on_reconnecting`) hands back a brand-new Realtime
  session with no memory of the old one's config — reconnecting safely
  would mean re-sending `session.update` and possibly losing in-flight
  audio regardless. Ending the session cleanly on a disconnect (point 12)
  is the whole fix for now; automatic reconnection is real, separate
  scope.
- **A smarter speaker-warmup signal.** `SPEAKER_WARMUP_SECONDS` (#58)
  stays a fixed guess, not a real readiness probe (e.g. writing silence
  and waiting for the first successful drain) — the reviewer's suggested
  alternative, not built here for lack of a way to verify it live.
- **Echo-cancel sample rate.** The reviewer flagged, as explicitly
  speculative, that running `module-echo-cancel` at 24kHz against
  PipeWire's more common 48kHz default might mean the AEC is internally
  resampling — plausible, unconfirmed, needs a real `pactl list sources`
  check against actual hardware, not a code change made blind.
- **Full chronological reordering of the log** (finding #14's complete
  form) — the prompt-level mitigation above is the shipped fix; a real
  reorder-by-conversation-item is bigger scope, deferred.

**Status:** Decided and built (2026-08-18). New async-iterable
`FakeRealtimeConnection` test harness added (`test_realtime_loop_
dispatch.py`) specifically to close the testing gap #60 flagged — the
first time this project's tests exercise `run_voice_session`'s actual
event-dispatch logic rather than only its helper functions. Covers:
multiple tool calls in one response produce exactly one follow-up (not
one-per-call); a stray delta/audio/done event for an already-cancelled
response never reaches the speaker, the transcript, or the log;
`response.cancel` is never called on barge-in; barge-in sends a real
`conversation.item.truncate`; an unhandled event type is logged, not
dropped. `uv run pytest`: 258 passed (247 before, 11 new, across `
audio.py`'s deadline math, the new dispatch-loop harness, `_session_
config`'s new fields, and the grading-prompt note). **Not yet verified
live** — this is the fourth entry in a row that can only be fully
confirmed by an actual voice session; #58, #59, #60, and #61 all now
need the same next real session, tracked together in `backlog.md`.

---

## 62. Typed relations in the vault as a retrieval signal, replacing raw backlink counting

**Context:** `most_important()` (#37) ranks notes by raw backlink
in-degree, and that entry logged the tradeoff it couldn't resolve: raw
in-degree conflates "foundational" with "generic and overused," with
PageRank-style recursive weighting named as the eventual fix. The deeper
problem is that a `[[wikilink]]` is untyped — `TCP → UDP` (a contrast) and
`TCP → Handshake` (a prerequisite) are the same edge to any counter, so no
amount of re-weighting an untyped graph can separate them. PageRank would
have made the existing signal smoother, not more correct.

Separately, the vault had no way to express order (a pipeline), and
nothing distinguished an index note's out-links from a real dependency.

**Decision:** The vault now carries an explicit relation vocabulary in
frontmatter, specified in its own `Knowledge graph relations.md` (the
authority; this entry summarises only what matters to this project):

- **Node types** — `moc`, `hub`, `concept`, `process`, `reference`. A
  daily note has no frontmatter, and that absence is the marker.
- **Relation types** — 25 names in seven families, grouped by the question
  the edge answers: *what is it* (`kind-of`, `part-of`, `instance-of`,
  `also-known-as`), *what follows* (`requires`, `generalizes`,
  `derived-from`, `equivalent-to`), *why it happens* (`causes`, `enables`,
  `prevents`), *what it's for* (`solves`, `implements`, `measured-by`),
  *how we know* (`supports`, `refutes`, `assumes`), *what it contrasts
  with* (`contrasts-with`, `analogous-to`, `trades-off-against`,
  `often-confused-with`), and *when* (`supersedes`, `precedes`,
  `next`/`prev`).

The vocabulary is not invented here. It converges with the families in
Khoo & Na's ARIST survey (2006), the UMLS Semantic Network's five
groupings, WordNet, RST, and SKOS — the overlap between independently
built systems is the argument that these relations are basic rather than
arbitrary. Winston, Chaffin & Herrmann (1987) is the source of a rule this
backend must honour: `part-of` is six distinct relations and **does not
chain**.

For this project, three properties matter more than the names:

1. **`requires` is transitive, and forms a DAG** — verified, no cycles at
   102 notes. Following it transitively gives a genuine foundational
   ranking, and a topological sort gives a legal study order (never
   introduce `TCP` before `Handshake`). This is the replacement for raw
   in-degree, and it is better-founded than PageRank because the edge is
   *declared* a prerequisite rather than inferred from link volume.
2. **`contrasts-with` and `part-of` are NOT transitive.** A graph library
   will happily chain them and produce confident claims nobody asserted.
   Any traversal must be relation-aware.
3. **Node type gates the count.** Out-links from a `moc`/`hub` are index
   entries, not dependencies, and must be discounted when scoring.

Measured on a 112-note typed subset (two Linux chapters, the
filesystem/storage cluster, networking, and part of the ML cluster; 160
edges plus 17 string annotations, all seven validation rules passing):

- **The two rankings overlap on only 4 of the top 10.** Raw counting's
  top three are `filesystem` (37 backlinks), `HTTP` (29), and `Linux
  Directory Hierarchy` (28); by transitive `requires` they are `storage
  device` (12), `filesystem` (9), and `UID and GID` (5).
- **Over-ranked by raw counting:** `HTTP` (29 backlinks, 0 notes require
  it), `Linux Directory Hierarchy` (28/0 — a `hub`, i.e. an index),
  `TCP-IP` (20/0 — also a hub), `UDP` (14/0), `DNS` (13/0), `Btrfs`
  (12/0). These are mentioned everywhere and are prerequisites for
  nothing; they are exactly the failure mode #37 described.
- **Under-ranked by raw counting:** `UID and GID` — 5 backlinks, but 5
  notes transitively depend on it. `storage device` ranks 8th by
  backlinks and 1st by prerequisite depth.

**Status:** Proposed (2026-09-11). The vault-side vocabulary is decided
and applied; nothing is built in this backend yet, and the decision to
*consume* it is what remains open. Two honest limits before that
happens. **Coverage is 112 of 1,828 notes (6%)** — any consumer needs
an untyped fallback for the rest, and `most_important()` must not silently
return a ranking computed over a tenth of the vault. **Most of the
vocabulary is still unused**, including the whole evidential family
(`supports`, `refutes`, `assumes`); their value is a claim from prior art,
not from this vault.

Amended 2026-09-11: `analogous-to` was initially recorded here as blocked
on splitting cross-domain notes like `Entropy` per field. That was wrong.
The relation is now defined as requiring **no common parent concept** —
if you can name what both sides are instances of, it is `kind-of` and the
resemblance is *derivable* from two edges rather than asserted. Under that
definition `Entropy` is one concept with one formula, not two analogous
ones, and a search of the vault's cross-domain notes found no valid
instance at all. **A consumer should therefore treat `analogous-to` as
rare by design**, and should derive sibling-analogy from shared `kind-of`
targets rather than waiting for explicit edges that will mostly never be
written.
Scoped as backlog items under retrieval / knowledge graph; this entry
flips to Decided when a real consumer is built and the ranking is
confirmed better on a live session, not just in the measurement above.

---

## 63. Compact, durable learning memory: versioned schema, atomic sessions, human reviews

**Context:** The database is the component this system's knowledge of the
learner depends on, and the audit found it was the least hardened one:
`finish_session` wrote each evidence row in its own transaction (a crash
mid-session left half a session graded, with no durable mark to detect
or retry it); sessions themselves lived only in an in-memory dict, so a
restart erased plan, transcript reference, and grading state; no CHECK,
UNIQUE, index, or schema version existed; every connection used
SQLite defaults (no WAL, no busy_timeout) while text, voice, MCP,
importer, and backup can all share the file; `learning-os-backup`
re-exported mistakes but never evidence; and a correction of a wrong LLM
grade meant hand-editing the database. User constraints for the fix:
no full transcripts in the database (growth must track useful evidence,
not conversation volume); mistake descriptions stay short; human
correction via CLI, result-only.

**Decision:** structured observations, never conversations.

- **Growth rule.** One session writes 1 session-ledger row + 1 evidence
  row per planned concept + 0 or more mistake rows for live corrections
  + 0 or more review rows. A two-hour session costs the same as a
  five-minute one with the same plan. Transcripts stay in
  `logs/<session_id>.log`, outside the database, as ephemeral
  diagnostics.
- **Versioned, additive migration** (`store.SCHEMA_VERSION`, `PRAGMA
  user_version`). Fresh databases get full CHECKs (non-empty text,
  confidence/quality in 0–1, corrected in 0/1, outcome whitelist);
  pre-existing tables keep their definitions and rely on pydantic
  validation enforced on every write path -- verified live data already
  satisfies all of it (no empty strings, no out-of-range values, no
  duplicate session-concept triples), so the UNIQUE index applies
  cleanly to the real database.
- **Atomic, idempotent session write** (`save_session_evidence`): all
  evidence inserts plus their `corrected` flips commit in one `BEGIN
  IMMEDIATE` transaction; `UNIQUE(session_id, domain, concept)`
  case-insensitive with first-write-wins (`INSERT OR IGNORE`), so a
  re-grade or a retried `finish_session` inserts nothing and flips
  nothing new. Returns inserted/corrected counts.
- **Compact session ledger** (`sessions` table: id, domain, objective,
  concepts, started/finished timestamps, grading_status, grader_version
  `session_grading/v1`). Written best-effort on create/finish (stderr
  on failure, never breaking a session) -- observability, not scoring
  input; scoring never reads it.
- **Immutable evidence + append-only human reviews**
  (`evidence_reviews`). The graded row is never edited; the latest
  review per (session_id, domain, concept) wins for scoring with full
  weight (1.0 -- a correction carries reviewer certainty by
  construction), the full history stays for audit. Result-only:
  attribution is not reviewable. `insert_review` fails fast on unknown
  rows and on stale `previous_outcome`, so a correction made from an
  outdated listing cannot silently apply. A corrected-to-correct
  outcome flips matching mistakes, mirroring `record_evidence`.
- **Short mistake summaries** (`MAX_EXPLANATION_CHARS = 280`,
  truncated on write, old rows grandfathered) -- enough to personalize
  ("you confused X with Y"), never a transcript fragment.
- **Concurrency.** WAL + 5s busy_timeout on every connection; JSON
  exports write to a temp sibling + `os.replace`, so neither a crash
  nor concurrent writers leave half-written files.
- **CLI, not tools.** `learning-os-observations list/review/history`
  is deliberately *not* in `tools_interface`/MCP: correcting grades is
  a learner-facing maintenance operation, not something the tutor
  model should invoke mid-conversation. `learning-os-backup` now
  refreshes all three exports (mistakes, evidence, reviews).
- **Test isolation fix (found while building).** `create_session`
  previously touched no durable state, so most session tests never set
  `DB_PATH` -- the new ledger row made 13 of them write into the live
  `mistakes.db` during the verification run. Fixed with a conftest
  autouse fixture redirecting `DB_PATH` to tmp (explicit per-test
  settings override it); the 13 junk ledger rows were deleted after
  verifying no evidence referenced them (live counts intact: 20
  mistakes, 38 evidence).

**Status:** Decided (2026-09-12) -- built, `uv run pytest` 277 passed
(258 before, 19 new: migration/validation/atomicity/idempotency,
reviews overlay + staleness + ambiguity, truncation, ledger lifecycle,
CLI list/review/history, backup refreshing all three exports).
Verified against a copy of the live database (20 mistakes, 38 evidence:
migration applies, no duplicate triples, all rows readable). Live
behavior still unconfirmed by design: the next real session exercises
the ledger + atomic write path for the first time.

---

## 64. Mandatory writes are backend-owned, not model-triggered — resolving #22's voice persistence gap

**Context:** #22 documented, with unusually direct evidence, that
`save_mistake` never fires in a Realtime voice session: 0 writes across 4
real sessions, verified by SQLite row count, against both
`gpt-realtime-mini` and full `gpt-realtime`, under two prompt versions
including an explicitly "mandatory, not optional" rewrite — while the
identical tool, schema, registry and instructions fire reliably through
Chat Completions in the text loop. It was left as a known limitation, with
the honest consequence that voice is "a real teaching loop, not yet a real
memory loop."

Put to OpenAI's API guidance directly, with that evidence. What came back:

- The behaviour is **plausible but not documented** as a Realtime
  guarantee or limitation. Realtime tool calls are model-*selected*
  actions; the docs do not treat side-effect tools as automatically
  executed. Official guidance explicitly says to verify tool calls and
  application state independently — a natural spoken response does not
  prove a tool ran. A tool whose result is irrelevant to the answer is
  inherently vulnerable under `tool_choice: auto`, which matches #22's
  hypothesis that audio-generating models deprioritise writes they don't
  need in order to speak.
- **Realtime 2 is not the fix.** It adds reasoning and
  `parallel_tool_calls`, but the documentation makes no promise about
  more reliable execution of side-effect-only tools. Worth testing on its
  own merits; not a solution to this.
- Realtime **does** support `tool_choice` as `auto`, `required`, or a
  named function, settable on `response.create`.

**Decision:**

1. **Persist from the backend, inside the turn.** The hook already exists:
   `realtime/loop.py` calls `record_turn(plan.session_id, "user",
   event.transcript)` on `conversation.item.input_audio_transcription.
   completed`. The authoritative transcript and session id are both in
   hand at that point. Detect and write there. This is a hook, not a
   rearchitecture.
2. **The write must be idempotent** — a turn can be reprocessed and an
   event redelivered, and a non-idempotent write duplicates rows in
   `mistakes.db`. (The vault's `idempotence` note covers the property.)
3. **A text model may extract or classify *what* the mistake was; it must
   never decide *whether* to persist.** That decision is code. This is the
   one correction to the approach first considered here — post-session
   transcript extraction — which left a model in the persistence decision
   and added latency for nothing.
4. **Rejected: forced `tool_choice` for this tool.** It works, it is
   supported, and it is worth knowing about — but it creates a model
   response/tool-call turn, which in live speech means an interruption or
   dead air, and it puts the model back into a path that does not need it.
   Reserve forced `tool_choice` for tools whose result the conversation
   actually consumes. If it is ever used, verify the exact function-tool
   event shape against the current GA schema rather than against a
   sketch — the guidance hedged on precisely that point.

**Corollary to #1, worth stating explicitly:** #1 draws the line at "the
model handles conversation and tool selection." Voice is the first place
that line came under real pressure, and it sits one notch too generously.
**A write that must happen cannot depend on the model electing to call
it.** Tool selection is fine for optional and interactive tools; mandatory
persistence belongs to the backend. This is not a Realtime limitation — it
is a property of delegating control to a model, made visible by voice only
because there the model has a competing pressure (maintaining spoken
flow). The same exposure exists anywhere else a must-happen write is
reachable only through model-chosen tool calls.

**Status:** Decided (2026-09-11) — **not yet built.** Supersedes #22's
"document as unresolved" resolution. Closing this is what makes voice
sessions a real memory loop; until it is built, #22's practical
consequence still describes production behaviour.

---

## 65. The typed-relation reader, and what measuring it actually showed

**Context:** #62 proposed consuming the vault's typed relation layer but
built nothing, and left the real question open: does prerequisite depth
rank better than raw backlink counting on *this* vault? That is a question
about real notes, so it needed a reader and a measurement, not another
design pass.

**Decision:** `retrieval/relations.py` reads the typed layer;
`retrieval/graph_cli.py` (`uv run learning-os-graph`) measures it. Kept
separate from `VaultIndex` on purpose — that answers questions about text
and untyped links, this one about declared relations, and neither should
grow into the other. Exposed through `retrieval/service.py` as
`get_relation_graph()` and `foundational_concepts()`; no tool contract
changed, so nothing the model can call moved.

Three properties drive the implementation:

- `requires` is transitive, so `closure()` closes it and `foundational()`
  counts transitive dependants. `study_order()` is Kahn over that DAG.
- Most relations are **not** transitive. `closure()` refuses to chain
  those and returns the direct targets, because one hop is what the author
  asserted. A test pins the Winston et al. case directly: finger part-of
  hand, hand part-of musician, finger not part-of musician.
- `moc`/`hub` out-links are an index, so `discounted_backlinks()` drops
  them — the whole-vault fallback for the 94% of notes still untyped.

Every ranking returns a `Coverage` alongside it. A bare list would read as
if it ranked the vault.

**What the measurement showed, restricted to the 112 typed notes so the
comparison is like-for-like:**

- **Overlap in the top 10 is 3/10.** Raw counting's top three are
  `filesystem` (37 backlinks), `HTTP` (29) and `Linux Directory Hierarchy`
  (28); by transitive `requires` they are `storage device` (12),
  `filesystem` (9) and `UID and GID` (5).
- Five notes in the raw top 10 have **zero** transitive dependants,
  including both hubs. `storage device` ranks 8th by backlinks and 1st by
  prerequisite depth.
- `requires` is a DAG on real data (119 nodes once untyped prerequisite
  targets are included), so a legal study order is computable today.

**Three corrections the measurement forced, worth recording because each
was a wrong claim before it was a fixed bug:**

1. **The vault has 1,828 notes, not ~1,000.** Both this project's
   `retrieval.md` and the vault's own `CLAUDE.md` said ~1,000. Coverage is
   therefore **6%**, not the ~11% #62 originally claimed. #62 is corrected
   in place.
2. **The first comparison was rigged in the typed layer's favour.** It
   ranked raw backlinks over all 1,828 notes against `requires` over 112,
   so a note scored 0 for never having been typed and that counted as
   disagreement — reporting 1/10 overlap where the honest figure is 3/10.
   The CLI now restricts both sides to typed notes and reports untyped
   absences separately, as context rather than evidence.
3. **`study_order()` silently dropped untyped prerequisites**, producing
   an order that violated a prerequisite the author had written (`bin
   directory` before `single user mode`). Fixed to include any note a
   typed note requires; a regression test covers it.

**Superseded in part by #70 (2026-12-17):** `vocabulary_violations()` and `learning-os-graph check` are removed; the vault robots' checker audits relations. The reader itself stays.

**Superseded in part by #72 (2026-12-17):** `study_order()`, `has_cycle()` and `learning-os-graph order` are removed; study order is read from the vault's syllabi.

**Status:** Decided and built (2026-09-11). 27 new tests, all built on
hand-written fixtures rather than the live vault so they stay true as it
changes; `uv run pytest`: 304 passed. **Not yet consumed by anything** —
`most_important()` is untouched and no tool exposes this, which is
deliberate: #62's backlog items (relation-aware `related()`, hub
discounting in importance scoring, question shape from relation type)
should land on evidence from using this reader, not on the strength of a
3/10 overlap on 6% of the vault. Whether the ranking is *better* is still
a judgement call the measurement enables rather than settles.

---

## 66. Gating the schema migration and indexing the hot paths

**Context:** A review of #63's database work found two defects and one
non-defect. The implementation is sound in design — immutable evidence with
an append-only review overlay, an atomic idempotent session write, an
optimistic staleness check on corrections — so this entry is narrow.

**Defect 1: `_migrate()` ran on every connection.** `_connect()` called it
unconditionally, so every `query_*` executed five DDL statements plus a
`PRAGMA user_version` write. Measured on a 200-row table: **2.12 ms per
read**, against 0.088 ms for the same query on a reused connection. Worse
than the cost, `PRAGMA user_version = N` is a *write* to the database
header, so every read needed write access — confirmed by a read-only
connection failing with "attempt to write a readonly database". That
partly defeated the WAL mode added in #63 specifically so the planner, MCP
server and backup could read while another process writes.

**Defect 2: the hot query shapes were full scans.** The UNIQUE index from
#63 leads with `session_id`, so it cannot serve what scoring actually asks
for — `(domain, concept)` with no session at all. `EXPLAIN QUERY PLAN`
before this entry:

| Query | Plan |
|---|---|
| evidence by domain+concept (scoring) | `SCAN evidence` |
| mistakes by domain+concept | `SCAN mistakes` |
| latest review for one key | `SCAN evidence_reviews` + temp B-tree |
| evidence by session | `SEARCH` (the UNIQUE index worked here) |

**Not a defect, deliberately left alone:** the archive hooks rewrite the
whole JSON export on every write, and `write_export`'s own docstring
already says why — the file stays consistent with the database by
construction, it is a git-tracked diffable audit trail, and "if the store
ever grows to where that hurts, that is the moment to revisit, not now."
That is a considered tradeoff with a stated trigger, and the trigger is
not met. Overriding it on scale grounds that do not yet apply would be
worse than leaving it.

**Decision:**

1. `_connect()` compares `PRAGMA user_version` against `SCHEMA_VERSION` and
   migrates only on a mismatch. `journal_mode=WAL` moved into `_migrate()`,
   since it is a persistent property of the file and setting it is itself a
   write; `busy_timeout` stays per-connection, where it costs nothing.
2. `SCHEMA_VERSION` bumped to 2 — and it is now actually *compared* rather
   than merely stamped, which is what makes an existing database pick up
   the new indexes on its next connection.
3. Four lookup indexes, each `COLLATE NOCASE` on the text columns to match
   how every comparison in the module is written (without it the planner
   will not use them for a `= ? COLLATE NOCASE` predicate):
   `idx_evidence_domain_concept`, `idx_mistakes_domain_concept`,
   `idx_mistakes_domain_recent` and `idx_reviews_key_latest`.

`idx_mistakes_domain_recent` is `(domain, timestamp DESC)` rather than
`timestamp` alone: the real recency shape is always filtered by domain
first, so leading with timestamp would still scan. And no
`concept`-without-`domain` index was added — a check of every call site
found no caller that asks that way, so it would be an index nothing uses.

**Result:** reads drop to 1.52 ms (from 2.12), a read-only connection now
works, and all four real query shapes use an index. The remaining 1.5 ms is
the database file open itself, inherent to open-per-query; connection reuse
would be the next step and is not taken here — it is a lifecycle and
thread-safety change, not a tuning one, and nothing today needs it.

**Status:** Decided and built (2026-09-11). Seven new tests: a read-only
connection succeeding, the migration running exactly once across six
connections, an outdated database picking up a dropped index, and a
parametrized guard asserting none of the four hot shapes falls back to
`SCAN`. `uv run pytest`: 311 passed.

---

## 67. Duplicate concepts: one is a loader bug, the rest are authoring debt

**Context:** Typing 473 notes across seven agents (see `milestones.md`)
turned the vault into its own duplicate detector — agents kept reporting
the same concept written twice under two titles. A scan found twelve
normalized-title collisions, and one of them is not a tidiness problem at
all.

`validation data` existed as two files: a 716-byte real note at the vault
root and a 191-byte scratch note under
`Artificial Intelligence/Machine Learning/`. `loader.py`'s `load_vault`
keys every note by `note.title.lower()`, so **two files sharing one title
collapse into one entry and whichever is walked last silently wins**. The
evidence was already visible and unnoticed: `find` counted 1,884 markdown
files while `learning-os-graph coverage` reported 1,883 notes. The tutor
could have been grounding on either file, non-deterministically, depending
on filesystem walk order.

This is a class the existing checks cannot catch. `vocabulary_violations()`
reads the loaded graph, and by then the collision has already happened.
Rule 2 of the vault's own validation list (every relation target resolves)
passes happily — the target *does* resolve, just possibly to the wrong
file. The classical-ml agent hit the same blind spot from the other
direction, writing `bootstrap sampling kind-of [[resampling]]` where
`resampling` resolves to a signal-processing note about sample rates.
Resolving is not meaning the same thing.

**Decision:**

1. **`find_collisions(vault_path)` in `retrieval/loader.py`**, next to the
   bug rather than in `relations.py`. It reads the filesystem via
   `iter_markdown_files`, not `load_vault`, because the severe tier is
   invisible once the vault is a dict keyed by title.
2. **Three tiers, by how much they can be trusted.** `exact` (same title
   ignoring case) is always a real bug and is the only tier that exits
   non-zero. `punctuation` (same once case/spacing/punctuation are removed)
   is high-precision. `suffix` (also strips a trailing plural/gerund) is
   labelled review-only because it has false positives by construction —
   `HTTP`/`HTTPS`, `FTP`/`FTPS`, `FLOP`/`FLOPS` all land there. A file is
   reported once, in the most severe tier it qualifies for.
3. **`+` and `#` survive punctuation-stripping.** They are the entire
   difference between `C`/`C++`/`C#` and `HFS`/`HFS+`. Stripping them
   manufactured a false collision in the one tier meant to be trusted —
   found by running the check against the real vault, not by reasoning.
4. **`uv run learning-os-graph duplicates`** exposes it, alongside the
   existing `coverage`/`rank`/`order`/`check`. Exit code is 0 for
   review-only findings so the command is usable in a pre-commit hook
   without failing on judgement calls.
5. **`load_vault` keeps overwriting silently, deliberately.** It gained a
   comment explaining why rather than a raise: one bad pair must not make
   the whole vault unreadable, and the reporting belongs in a check the
   author runs, not in every read path.

**Vault cleanup applied at the same time** (separate commit in the vault
repo, not this one): the `validation data` collision resolved by folding
the scratch note's three-way mnemonic into the real note and deleting it;
six merges where link-count decided the surviving title —
`package manager` ← `Package Management` (the absorbed note's own body
defined "a **package manager**"), `Text Preprocessing` ← `Text
pre-processing`, `home directory` ← `Home directory (~)` (14 bytes),
`Script` ← `scripting` (zero inbound links), `LOOCV` ← `leave-one-out`,
and `GNU-Linux` deleted (31 bytes, its content already prose in
`Linux.md`). Absorbed titles were preserved as `aliases:` where the old
name is still worth resolving. All inbound wikilinks were retargeted
first, verified case-insensitively, and `learning-os-graph check` confirms
no dangling relation was introduced.

**Still open, deliberately not decided here:** `Linux.md` carries
`also-known-as: "[[Linux Kernel]]"`, written during the typing pass. That
asserts the OS and the kernel are the same thing, which is the exact
distinction the GNU/Linux argument exists over and which `Linux.md`'s own
prose draws. Either the notes merge or the alias is wrong; it is a content
call for the vault's author, not a tooling one.

**Superseded in part by #70 (2026-12-17):** `find_collisions()` and `learning-os-graph duplicates` are removed (the robots' `DUP-NAME` covers them), `load_vault` now logs a shared title and picks a fixed winner instead of overwriting silently, and relation authoring is the robots' connector's job.

**Status:** Decided and built (2026-09-12). `uv run pytest`: 321 passed
(311 before, 10 new — exact collisions across directories and by case
only, the loader demonstrably swallowing one, punctuation-tier precision
against real acronym pairs, `+`/`#` significance, single-reporting across
tiers, severity ordering, and dotted directories like `.trash` skipped).
Against the real vault: zero `exact`, zero `punctuation`, six `suffix`
findings, all reviewed as genuine distinct concepts.

---

## 68. Note technicity labels (1-5) with record-only response grading

**Context:** The vault's notes carry no signal for how technically deep
they are — a plain-language overview and an expert-level formalism look
identical to the planner and the grader. The user asked for a
`technicity:` frontmatter field on notes (1-5) plus grading the
technicity of their own responses in practice sessions on the same
scale. Open questions: what scale, whether the grade affects
mastery/scheduling, and whether the planner should use it.

**Decision:**

1. **Scale is 1-5 integer, same rubric both sides.** 1 is everyday
   language with no jargon, 2 names basic terms without explaining
   them, 3 uses correct working vocabulary with the core mechanism
   stated, 4 is precise terminology with mechanism and boundary
   conditions, 5 is expert depth (formalisms, edge cases, tradeoffs).
   The same wording lives in the grading prompt and defines the note
   label, so expected vs. observed are comparable offline. User-confirmed
   choices: 5 numeric levels (not 3), record-only grading (not folded
   into quality), planner untouched.
2. **`parse_technicity()` in `retrieval/loader.py`, next to the other
   frontmatter reading.** Returns 1-5 or `None` — missing,
   non-numeric, non-integral, or out-of-range labels are untyped, never
   defaulted. Same honesty rule as the typed-relation layer
   (`retrieval.md`): coverage starts near zero (no vault note carries
   the key yet), so every consumer must treat `None` as "unknown" and
   state the population it measured.
3. **Record-only in the grading pass, by construction.** `ConceptGrade`
   gains optional `response_technicity` (1-5, `None` when unreached or
   unjudgeable); the prompt judges *expression depth only, never
   correctness* — a fluent-but-wrong answer may score high, a
   correct-but-plain one scores low. The value is written to the
   session log (`GRADE: X -> correct [technicity 4/5] (...)`) and
   nowhere else: no `Evidence` column, no schema migration, no mastery
   or scheduling read. Promoting it to a scheduling signal needs real
   paired data first (expected vs. observed across sessions), which does
   not exist yet.
4. **`GRADER_VERSION` bumped to `session_grading/v2`.** Per #63 the
   ledger stamp exists exactly so a prompt change distinguishes old
   grades from new ones without re-reading transcripts.
5. **Pedagogy gate (`pedagogy.md`).** Recording only is the
   evidence-respecting choice: grading expression depth separately from
   correctness avoids reintroducing the illusion-of-competence failure
   mode (fluent jargon mistaken for understanding) into the scheduler.
   The day technicity influences scheduling, it needs the same
   recall-vs-fluency check #44's backfill ran — citing the real
   exchange, not a fluent-sounding transcript.

**Status:** Decided and built (2026-09-25). `uv run pytest`: 327 passed
(321 before, 6 new — helper accepts/rejects, prompt carries the rubric,
log line with and without the new field, Evidence rows unchanged).
Pending: vault authoring (no note carries `technicity:` yet), and live
validation that the grader's 1-5 judgments track the rubric on a real
session — the log lines make that sampleable. Deliberately not decided:
planner use, scheduling use, and whether notes need a second opinion
(classifier-inferred technicity) before coverage is useful.

**Superseded by #75 (2026-12-18):** both halves were dropped (no note
ever carried the label, no answer grade was ever recorded); the idea is
parked in `backlog.md` → "Parked on purpose".

## 69. The vault's knowledge tree decides domains; the classifier stops writing

**Context:** The vault has grown its own structure since #51: maps form one
tree rooted at `KNOWLEDGE` (each map names its parent with `part-of:`),
notes inherit a field tag from their home map, and the values its
maintenance robots enforce live in `<vault>/.claude/vault.toml`. Its
`map_check.py` now also inherits `domain:` through the tree, one level
finer than field tags, and writes the result to `.claude/health/maps.json`
(`expected_domain`) every day: **628 notes get an inherited domain, 51
disagree with their own `domain:` (`domain_drift`), 21 have homes that
disagree (`domain_questions`)**. The disagreements are known tree problems
(Math Foundations filed under AI, OS under Linux, networking under
cybersecurity), not a flaw in inheritance.

That left two systems labelling a note's area. This project decided
domain on its own (`infer_domain`), and its classifier wrote `domain:`
into notes (#51's choice). It also kept a hand copy of the relation
vocabulary in `relations.py`, which had already drifted: it didn't know
`reviewed:`, a key the vault puts on every rebuilt map, so `check`
reported it as an unknown relation nine times.

**Decision:** read the vault's rules and tree instead of copying them.
1. **`retrieval/vault_rules.py`** reads `vault.toml` (`[notes]` types,
   relations, `string_ok`, symmetric, non-relation keys; `[vault]
   state_dir`) into a `Vocabulary`. Every value falls back to the built-in
   constant when the file or key is missing, so fixtures and other vaults
   behave as before. `non_relation_keys` is the union of the vault's list
   and the built-in one: a vault that forgets `domain` must not turn every
   `domain:` into an unknown relation. `RelationGraph.from_notes()` takes
   the vocabulary; `get_relation_graph()` and `learning-os-graph` pass the
   vault's.
2. **`retrieval/tree.py`** reads `maps.json` → `expected_domain` (cached
   like `get_vault_index`), looking a note up by vault-relative path, then
   by title for a note that moved folders. A title shared by two notes is
   left out rather than guessed. No file means no tree domain.
3. **`infer_domain` order:** the note's own `domain:` → **tree domain
   (new)** → language title pattern → tags → folder → `general`. Own
   domain stays first because `mistakes.db` history is keyed on the domain
   string: moving a note with history would orphan it.
4. **The classifier is report-only, superseding #51's write-into-vault
   choice** (user decision). `apply_classifications()` and the frontmatter
   writer are removed; `--apply` prints a retirement message and exits 2.
   The report now names up to three maps that carry each suggested domain
   (largest first), so the answer is "file this note under one of these
   maps" and the tree does the rest.

**Measured on the real vault (2,079 notes):** 70 notes change domain, **0
of them with their own `domain:`** (history safe). 58 were falling to
`general` (513 → 455), mostly into `linux` (29), `cybersecurity` (13),
`agents-llm` and `networking` (6 each); 12 were tag-derived, 5 of them
`cybersecurity` → `agents-llm`. `learning-os-graph check`: unknown
relations 17 → 6 (`reviewed`, `title`, `created` gone; `related` ×4,
`used-by`, `id` remain and are real authoring errors); asymmetric pairs
unchanged at 12.

**Superseded in part by #70 (2026-12-17):** item 4's report-only classifier is deleted. Items 1–2 stand.

**Superseded in part by #71 (2026-12-17):** item 3's order is flipped; the tree domain now comes before the note's own `domain:`.

**Status:** Decided and built (2026-12-04) on branch `vault-tree-domains`, merged into `master` 2026-12-17.
`uv run pytest`: 339 passed (327 before; 15 new, 3 removed with the write
path). Still open: flipping the order to tree-first once `domain_drift` is
near zero (`backlog.md`), and fixing the tree problems behind the 51 in
the vault, which is the vault's map reviewer's job, not this project's.


---

## 70. The vault robots own the vault's structure; this repo only reads it

**Context:** The vault now maintains itself. Eight scheduled robots
(Claude Code routines running the vault's skills in
`<vault>/.agents/skills/`, described in its `ROBOTS.md`) work daily on the
vault's `vault-health` branch: a syllabus builder, a gap finder, an index
organizer, an evaluator that decides, a connector that writes typed
relations per settled subject, a checker, a fixer and a reporter. On
2026-12-17, 10 of 11 subjects in their stage tracker were `settled`.

Before the robots existed, this repo did some of that work itself: its
classifier wrote 1,116 `domain:` labels (#51–#56), `learning-os-graph
check` and `duplicates` audited relations and titles (#65, #67), and a
bulk pass by parallel agents typed 473 notes (#67). So two systems now
did the same jobs, and this repo's versions were the weaker ones: the
robots' checker (`vault-audit/scripts/vault_check.py`) has every relation
rule `check` had plus `REL-STRING`, `REL-SEQUENCE` and `REL-SELF`; its
`DUP-NAME` covers case, plural, punctuation and near-miss spellings; and
the robots have an evaluator and a fixer that act on what is found, where
this repo only printed a list.

**Decision:** the split is by what each project is for (user decision,
2026-12-17; where the two overlap, the robots' implementation wins).

- **The robots own the vault's shape:** notes, maps, homes, labels, typed
  relations, duplicates, syllabi. This repo does not write to the vault
  and does not audit it.
- **This repo owns what the user knows:** tutoring sessions, mistakes,
  graded evidence, mastery, review scheduling. It reads the vault (notes,
  `vault.toml`, `maps.json`, `stages.json`) and keeps a reader only where
  its own features need one.

Removed here, deleted outright rather than left as retirement stubs (user
choice; `git log` and this log keep the record):

1. **The domain classifier** (`classification/`, `learning-os-classify-
   domains`), plus `embed_texts` and the `openai_embedding_model` setting,
   which only it used. #69 had already made it report-only; its last
   output, "file this note under one of these maps", is the index
   organizer's job, and notes now inherit domain from their home map.
2. **`learning-os-graph check`** and `RelationGraph.vocabulary_
   violations()`. The reader still records `unknown_relations` and
   `dangling` targets so it never reads them as edges.
3. **`learning-os-graph duplicates`** and `find_collisions()` with its
   three tiers.
4. **Relation authoring.** No more bulk typing passes from this repo; the
   connector writes relations per settled subject, with evidence, and the
   evaluator spot-checks them.

**Kept, as a guard for this repo's reader, not a vault audit:**
`load_vault` keys notes by lowercased title, and used to let whichever
same-titled file the walk reached last win, silently and in filesystem
order. It now logs the pair and keeps the file with the smaller path, so
the note the tutor grounds on no longer depends on walk order. Merging the
pair stays the evaluator's job (`DUP-NAME`). Only exact (case-insensitive)
matches share a key, so near-misses are not the loader's business.

**Coupling to protect:** the evaluator's hard rule "never edit a leaf
note's `domain:`: the Learning OS's history is keyed on it" must stay on
the vault side for as long as `infer_domain` puts a note's own `domain:`
first (#69).

**Superseded in part by #71 (2026-12-17):** `infer_domain` is tree-first now, so this coupling no longer protects anything here, and the rule itself was replaced in the vault (vault commit `efdbf99`): a leaf's `domain:` now follows its home map.

**Not decided here** (`backlog.md`, robot overlap plan, Priority 2 and
3): flipping `infer_domain` to tree-first, reading study order from the
syllabi instead of `learning-os-graph order`, dropping `coverage`, the
language-curriculum source, and who owns `technicity:`. #67's open
content question (`Linux.md`'s `also-known-as: "[[Linux Kernel]]"`) now
belongs to the robots, not this repo; how to hand it over is the user's
call.

*`technicity:` has since been settled by #75 (2026-12-18): dropped, not
given to a robot.*

**Status:** Decided and built (2026-12-17) on branch `robot-overlap-p1`.
`uv run pytest`: 320 passed (339 before; 13 classifier tests removed, the
10 collision-tier tests replaced by 6 loader-guard tests, 2
`vocabulary_violations` tests removed). The real vault loads with no
shared-title warnings. Supersedes #51's classifier (and with it #52–#56's
tooling), #65's `check`, #67's `duplicates` command and relation-authoring
pass, and #69's report-only classifier.


---

## 71. Domains come from the vault's tree first

**Context:** #69 put a note's own `domain:` before the domain it inherits
from the vault's tree, because `mistakes.db` history is keyed on the
domain string and moving a note would cut its history off. The flip to
tree-first was meant to wait until the vault's `domain_drift` (notes whose
own `domain:` disagrees with the tree) was near zero.

Measured on 2026-12-17 by running this repo's `infer_domain` both ways on
exports of the vault's branches and a read-only copy of `mistakes.db` (20
mistakes, 38 evidence rows, 43 domain/concept keys, 37 of them matching a
note title):

| | `vault-health` (maps.json 2026-12-17 21:10 UTC) | `main` (what the app reads; maps.json 2026-12-04) |
|---|---|---|
| `domain_drift` | 52 | 43 |
| notes that change domain | 56 of 2,067 | 74 of 2,091 |
| history keys cut off | 0 | 1: `math-foundations / Gradient descent` (1 mistake) → `classical-ml` |

Most moves on `vault-health` are the tree problems already known: 24
`operating-systems → linux`, 12 `math-foundations → classical-ml`, 5
`networking → cybersecurity`. Separately, 15 history keys already don't
match their concept note's domain today, because a session files every
concept under its anchor note's domain; the flip changes none of them.

**Decision:** flip now, without waiting for `domain_drift` ≈ 0 (user
decision, 2026-12-17). The app hasn't been used for real yet (13 test
sessions), so there is almost no history to protect, and the robots keep
fixing the tree, so following it converges on the right answer while
waiting on drift does not. `infer_domain` order is now: tree domain → the
note's own `domain:` → language title pattern → tags → folder → `general`.
The steps after the tree are a last resort for notes it doesn't reach.

Accepted consequence: once the vault's `main` is what the app reads,
`Gradient descent`'s one mistake stays filed under `math-foundations`
while the note resolves to `classical-ml`, until the robots move it back
or it is re-recorded. More generally, when the robots move a note to
another map, its earlier history stays under the old domain; nothing
migrates it.

This also ends the coupling #70 recorded: the vault's evaluator rule
"never edit a leaf note's `domain:`" no longer protects anything here.
At the user's explicit request (a one-off exception to #70's "this repo
doesn't edit the vault"), the rule was changed in the vault itself
(vault commit `efdbf99` on its `main`, three skill files): the tree
decides; when a leaf's `domain:` disagrees with its home map, the
evaluator decides which side is wrong, and sets the leaf to the map's
domain only when the home is right. Otherwise it re-homes the note or
fixes the map, as before, since most of today's drift is tree errors.

**Status:** Decided and built (2026-12-17) on branch `robot-overlap-p2`.
Supersedes #69 item 3's order. `uv run pytest`: 321 passed (320 before;
the own-domain-wins test is inverted and one test added for a note the
tree doesn't reach).


---

## 72. Study order comes from the vault's syllabi

**Context:** #62 and #65 made study order something this repo computed: a
topological sort over typed `requires` edges (`study_order()`, checked by
`has_cycle()`, printed by `learning-os-graph order`). Nothing consumed it.
Since then the vault's syllabus builder (the robots' `curriculum-builder`
skill, #70) writes one syllabus per subject into
`<vault>/.claude/syllabi/<node>.md`: topics in the order an authority
teaches them (CS2023, CompTIA objectives, AIMA, CEFR…), each matched to
the vault notes that cover it. Its spec says "order is meaning", and the
robots' connector already reads `requires` candidates from that order. So
the authoritative order exists, and covers far more of the vault than
`requires` ever did.

Read on 2026-12-17 from `vault-health`: 10 syllabi besides the root, 1,968
topics, 1,066 of them matched to a note, 1,241 distinct notes named (of
2,067); 5 match paths point at notes that don't exist (the robots' to
fix); none are provisional.

**Decision** (user decision, 2026-12-17, after reading the format):

1. **`retrieval/syllabi.py`** reads the syllabi, following the builder's
   documented format (`curriculum-builder/references/syllabus.md`):
   YAML header (`node`, `tier`, `provisional`, `reviewed`); `## ` lines
   are sections; `- Topic · matches: …` lines are topics, numbered in file
   order. Matches are only the backticked paths right after `matches:`,
   so a trailing `(untagged: …)` hint is not a match, while a parenthesis
   inside a file name (`Signal (Unix).md`) is kept. The root page
   (`tier: root`) lists fields rather than an order and is skipped. The
   directory comes from `vault.toml`'s `[syllabus].dir` (default
   `.claude/syllabi`); no directory means an empty index, never an error.
   `placements(note)` gives a note's position in each syllabus that names
   it (by path, then by title when the title is unambiguous, like
   `tree.py`); a note matched twice in one syllabus keeps its first place.
   `order(node)` and `coverage()` round it out.
2. **`learning-os-graph order`, `study_order()` and `has_cycle()` are
   deleted** (user choice): their only caller was `order`, and #70's rule
   is to keep a reader only where a feature needs one. `closure()`,
   `foundational()` and the `rank` measurement stay.
3. **No consumer yet.** Making the session planner use syllabus position
   is a pedagogy decision, left open in `backlog.md` ("Study order from the
   syllabi").

**Limit:** the syllabi are on the vault's `vault-health` branch only. The
app reads the vault checkout, which is on `main`, so today the reader
finds nothing there; the real-vault test skips until that changes.

**Status:** Decided and built (2026-12-17) on branch `robot-overlap-p2`.
Supersedes #65's `study_order()`/`has_cycle()` and its `order` command.
`uv run pytest`: 326 passed, 1 skipped (321 before; 10 syllabus tests, 1
`vault.toml` test and 1 skipping real-vault test added, 5 study-order and
cycle tests removed).


---

## 73. Drop `learning-os-graph coverage`; keep the coverage every ranking reports

**Context:** `learning-os-graph coverage` printed how much of the vault
carries typed relations, by node type and by relation (#65). Since #70 the
robots' connector types relations subject by subject and its stage tracker
(`.claude/health/stages.json`) records which subjects are finished, so
"how far has typing got" is the robots' question and answer. What this
repo still needs is narrower: `AGENTS.md` requires any relation-aware
answer to state the population it was computed over.

**Decision:** delete the `coverage` command (user decision, 2026-12-17).
Keep `RelationGraph.coverage()` and the `Coverage` object that
`foundational()` returns with every ranking, and `rank`, which prints it.
Don't add a `stages.json` reader: nothing in this repo needs per-subject
stages yet. `architecture.md` had said this repo reads `stages.json`; it
never did, and is corrected.

For the record, the last numbers before the command went, through `rank`
on `vault-health` (2026-12-17): **1,439 of 2,067 notes typed (70%), 1,311
edges**. The 6% (112 notes) that #62, #65, `retrieval.md` and the backlog
quote is from 2026-09-11 and is far out of date; those entries are left
as the history they are.

**Status:** Decided and built (2026-12-17) on branch `robot-overlap-p2`.
`learning-os-graph` now has one command, `rank`. `uv run pytest`: 326
passed, 1 skipped (no test covered the command).

## 75. Drop technicity, on notes and on answers; park the idea

(#74 is the language-curriculum decision, on branch
`language-curriculum-from-vault` and not yet on `master`; this entry is
numbered after it so the two don't collide when both merge.)

**Context:** #68 (2026-09-25) added a 1-5 `technicity:` frontmatter label
for vault notes and a record-only `response_technicity` grade for the
learner's answers on the same scale, so the two could be compared
offline. Since #70 the vault's structure belongs to its robots, and the
robot overlap plan (`backlog.md`, Priority 3) asked who owns the label.
What was actually there on 2026-12-17:

- **The note label had no owner and no reader.** No robot writes it, and
  0 of 2,095 notes on the vault's `main` (0 on `vault-health`) carry it.
  `parse_technicity()` was called only by its tests; nothing in
  `backend/src` read a note's technicity.
- **The answer grade had never been recorded.** All 13 session logs date
  from 2026-08-17 and 08-24, before #68 shipped, so not one
  `[technicity N/5]` line exists. Nothing read it either: it went to the
  log only.

Giving the label to a robot was weighed: the connector is the best fit
(it reads every note in full, once per subject, on Opus), but it would
need a skills change (its rules allow relation keys only), a one-off
backfill of the ~750 concept/process notes in subjects it has already
connected, and some way to re-label a note when the user rewrites it; and
this repo would still have to build the consumer, which `pedagogy.md`
would gate. Against the value, the weaknesses found while reviewing it
with the user:

- A note's label describes **how the note is written**, not how hard the
  topic is (`Linux.md` reads as a 2; kernels are not a level-2 subject).
- One number flattens **mixed notes** (`Gradient descent.md` opens at ~2
  and its Steps section, with $\delta = (\hat{y}-y)f'(h)$, is a 5).
- **Voice biases the answer grade down**: formulas are hard to say, so the
  main interface would score the same understanding lower than text.
- The grader judges expression only, so the grade is exactly the
  **fluency signal** `pedagogy.md` warns is a poor proxy for learning
  ("illusion of competence"); and whether an LLM's 3 vs. 4 follows the
  rubric was never validated (#68's own open item).

**Decision:** drop both halves (user decision, 2026-12-18; the user chose
this over keeping the answer grade alone). Removed from this repo:
`parse_technicity()` and its constants (`retrieval/loader.py`),
`"technicity"` in `NON_RELATION_KEYS` (`retrieval/relations.py`; a note
that ever carries the key is now listed under `unknown_relations`, never
read as an edge), `ConceptGrade.response_technicity`, its paragraph in the
grading prompt, and the `[technicity N/5]` log suffix. `GRADER_VERSION`
goes to `session_grading/v3`, per #63, since the prompt changed.

The idea itself is **kept on record, deliberately parked rather than
forgotten**: `backlog.md` → "Parked on purpose" says what it was, why it
was dropped, and what reviving it would need. The most promising part,
should it come back, is the *gap* between a note's level and what the
learner can produce about it (a generation-effect signal), not either
number alone.

Vault side: `.claude/vault.toml` still lists `"technicity"` in
`non_relation_keys`. Harmless; removing it is the user's call in a
`vault-skills` PR (#70: this repo doesn't edit the vault).

**Status:** Decided and built (2026-12-18) on branch `drop-technicity`.
Supersedes #68. `uv run pytest`: 321 passed, 1 skipped (326 before; the 5
technicity tests removed, the plain-grade log test kept and renamed).

---

## 76. Agent-first: the agent is the tutor, this repo is its memory

**Context:** The project started as "connect an LLM's API and give it as
much information as possible, so it can keep track of everything I
study". The backend therefore called an LLM itself: its own chat and
voice loops, the end-of-session grading pass (#44), the career tools
(#24's Milestone 7) and the evidence backfill. Agent harnesses (Claude
Code, Codex, Hermes and others) changed the picture: they already run the
model, read files, call tools over MCP, and follow skills. In the user's
words (2026-12-18): "the missing piece that I was not considering was an
agent... the agent will be the bridge between the LLM and the repo." The
first step was never voice; it is a tool that reliably tracks what the
user knows, usable from any agent.

An audit of `master` showed the gap: an agent could call all 18 tools
over `learning-os-mcp`, but `finish_session` graded from a transcript file
only this repo's own loops write, so a session an agent ran was graded
over an empty conversation. Only `save_mistake` recorded anything.

**Decision** (user decision, 2026-12-18):

1. **The backend never calls an LLM.** It plans, reads, records and
   computes; judgment that needs a model (grading a session, writing CV
   prose, comparing a job description) is the agent's. The agent hands
   the result back through a tool.
2. **Grading moves to the agent.** `finish_session(session_id, grades)`
   takes the agent's grades (one per planned concept, with the rationale
   #44 requires) and records them as evidence. Without grades the session
   is closed as `ungraded`, not graded over nothing.
3. **Career tools return data, not prose.** `get_cv_strengths` returns the
   demonstrated strengths, most foundational first; the agent writes the
   CV lines and compares job descriptions against `get_learning_profile`.
   `learning-os-career`, a CLI that only wrapped LLM calls, is removed.
4. **Clients that run a model live apart from the backend**, in
   `learning_os/clients/` (#77), and a test checks that no backend module
   imports them or the OpenAI SDK.

**Status:** Decided and built (2026-12-18) on branch `agent-first`. 15
tools registered. Supersedes the backend-side grading call
in #44 (the rubric and the evidence it produces are unchanged; who runs
it moves) and the career module's LLM calls. #64's fix (persist voice
mistakes inside the turn) still stands, but it now belongs to the voice
client, since a text model may help it classify a mistake.

---

## 77. Voice is one client among several

**Context:** Decision #4 built the voice MVP first and treated MCP as "a
later-stage addition... valuable for secondary non-voice clients". The
docs, the roadmap and the package layout followed: voice was the product,
everything else served it. The user (2026-12-18): "My original mistake
was to try to jump a few steps and immediately try to implement a voice
feature when I haven't even considered the functionality of the first
steps... the repo should not be centered around it."

**Decision** (user decision, 2026-12-18): the backend's tools, exposed
over MCP, are the product. Every way of talking to the user is a client
of them, with no special standing:

- agent harnesses (Claude Code, Codex, Hermes) through `learning-os-mcp`
  and the tutor skill (#78): the primary way in;
- this repo's own text chat (`learning-os-chat`) and voice
  (`learning-os-voice`) loops, which now live in `learning_os/clients/`
  (`clients/chat.py`, `clients/voice/`) together with the only code that
  calls a model (`clients/llm_client.py`, `clients/grading.py`).

They all use the same tools and the same tutoring rules; none has logic
the others lack.

**Status:** Decided and built (2026-12-18) on branch `agent-first`.
Supersedes #4: MCP is the main interface, not a secondary one. Milestones
8–11 stay as built history.

---

## 78. The tutoring rules are an agent skill

**Context:** The pedagogy rules (rules 1–11, tuned over many real sessions:
#25, #26, #28–#30, #35, #41) and the grading rubric (#44) lived in Python string
templates (`conversation/prompt.py`, `sessions/grading_prompt.py`). Only
this repo's own loops ever saw them; an agent calling the tools over MCP
got bare tool names and one-line descriptions, nothing about how to
tutor or when to save a mistake. The vault's robots already work from
skills (`.agents/skills/` in the vault).

**Decision** (user decision, 2026-12-18): the rules are a skill,
`skills/learning-os-tutor/`, in the format agent harnesses load:
`SKILL.md` (when to use it, the session workflow, the boundaries) and
`references/` (`tutoring.md`: the rules; `grading.md`: the rubric;
`career.md`: CV and job-fit guidance). The skill is the only copy: the
chat and voice clients build their system prompts and grading pass from
these same files, so every client tutors the same way.

**Status:** Decided and built (2026-12-18) on branch `agent-first`. The
rules were lightly reworded to suit any harness (no "spoken-style text
session"; rule 3 says "the session plan's domain"); not yet confirmed in a
real session.

---

## 79. Remove the tools that don't work

**Context:** `get_learning_statistics` (a stub never given a milestone)
and `retrieve_vocabulary` (a stub left from Milestone 10) both raised
`NotImplementedError`, yet were registered, so every agent saw them as
available tools.

**Decision** (user decision, 2026-12-18): remove both, with their stubs
and docs. A tool is registered only once it works.

**Status:** Decided and built (2026-12-18) on branch `agent-first`.

---

## 80. Agents may read the vault's files; the record's keys come from the backend

**Context:** The MCP tools `search_notes`, `get_note` and `related_notes`
read the vault, and an agent in a terminal (Claude Code, OpenCode) can
read the same files itself, so the two overlap. The tools can't simply go:
the backend needs the same reading for planning, mastery and review, and
some clients have no file access (the voice client, Claude Desktop, a
future phone client). The real risk of the overlap is not wasted effort
but a split record: a mistake saved under a name the agent picked from a
file (`networking/tcp-notes.md`) is never looked up by the planner, which
files everything under the backend's note titles and domains (#70, #71).
The user asked whether the agent could use both searches; doing both on
every session start was weighed and rejected as redundant
(`create_session` already searches), costly in context, and able to
disagree on which note to use.

**Decision** (user decision, 2026-12-18), written into the tutor skill
(`SKILL.md` → "Finding notes", rules 3, 5 and 10 in `tutoring.md`):

- The backend names things: every concept recorded (`save_mistake`,
  grades) is a title the backend returned, and the domain is the session
  plan's.
- Start with the tool; search the files only as a fallback when the plan
  looks wrong or a search finds nothing, then restart on the exact title.
- Read files freely for content during the session.
- When the files have a note the tools missed, tell the learner: each such
  miss is a search bug for the backend to fix.

No code changes: `get_note` doesn't need to return a domain, since rule 3
already takes the domain from the plan.

**Status:** Decided and written into the skill (2026-12-18). Not yet seen
in a real agent session.

---

## 81. Error patterns get their own record, next to mistakes

**Context:** The user's practice labs keep error *patterns*, not single
mistakes: Language-Lab's `languages/<lang>/MISTAKES.md` and the Linux lab's
(`pavsmg/linux-practice-lab`) `MISTAKES.md` and `PYTHON_MISTAKES.md`, each
entry `**pattern** (seen Nx) — description. Status: Active/Watching/
Resolved`, maintained in place. Many cut across topics ("assuming flag
meaning transfers across commands", "invented phrasal verbs by blending
real ones"), some are not knowledge gaps at all (the lab diagnosed
"relative vs absolute paths" as a habit under load: 4/4 on a drill, still
slipping mid-command), and each has a history and a life cycle. This repo
had nowhere to put them: `learning-os-language-import` flattened each
English pattern into one fake `mistakes` row with the pattern as its
`concept`, losing count and status and polluting mastery, review and the
planner with "concepts" that are no vault note; the Linux lab wasn't
imported at all.

**Decision** (user decisions, 2026-12-18):

1. **Patterns live in this repo**, in `mistakes.db` next to mistakes: they
   describe the learner, not the material (#70). The labs' `MISTAKES.md`
   files are imported once and become history; from now on agents record
   patterns through the tools.
2. **Two tables.** `patterns`: area (the skill: `english`, `linux`,
   `python`, ...; not the lab's name), name, kind, status, diagnosis,
   related concepts (optional note titles), source. `pattern_occurrences`:
   each time it shows up, with example, correction, source, and optionally
   the session and the mistake it belongs to. Times seen and last seen are
   computed from occurrences, never hand-edited.
3. **Four kinds**, by why the mistake keeps happening, because each calls
   for a different response: `knowledge` (doesn't know the rule: explain
   and retest), `habit` (knows it, slips under load: build a check into
   the routine, watch it under load; don't re-teach), `transfer` (carries
   a rule over from elsewhere, another command or language: contrast the
   two contexts), `fluency` (nothing wrong, just effortful: practice
   volume, never counted against mastery). The kind may be empty until
   the evidence shows it, and may change as the diagnosis does.
4. **Status** is Active / Watching / Resolved, set by the agent with the
   labs' rule (Resolved after 2 clean sessions in a row). A new occurrence
   of a Resolved pattern makes it Active again (and, since #89, of a
   Watching one). *Superseded by #90:* the status now comes from a memory
   model over slips and deliberate clean checks, not set by the agent.
5. **Linked to mistakes through the occurrence:** `save_mistake(...,
   pattern=...)` saves the mistake and records an occurrence pointing at
   it, so the `mistakes` table keeps its schema.
6. **Tools:** `list_patterns(area, status)`, `record_pattern(...)` (creates
   or adds an occurrence), `update_pattern(...)` (status, kind, diagnosis),
   and `save_mistake`'s optional `pattern`. Patterns never feed mastery
   scores; the tutor skill uses them to watch for and respond to slips.
7. **The old English rows go:** the fake concept rows the language import
   wrote into `mistakes` are deleted once their patterns are imported (no
   backup, user decision).

The Linux lab tests Linux, shell and programming skills by raw practice;
the user plans to rename it (e.g. `hands-on-cs-lab`). Pattern areas name
the skill, so the rename changes only the occurrences' source text.

**Status:** Decided and built (2026-12-18, branch `error-patterns`):
schema v3, the three tools, `save_mistake(pattern=)`, the patterns export,
rule 12 and "Error patterns" in the skill. Imported into the live store:
6 English patterns (Language-Lab), 8 `linux` and 3 `python` (the Linux
lab, read from GitHub); the 8 old English fake-concept rows were deleted.
Kinds were left empty on import, for agents to set as evidence shows. Not
yet seen in a real agent session.

---

## 82. Search treats a plural as its singular

**Context:** Choosing related notes for the error patterns (#81) showed
`search_notes("python module")` missing the note *Python Modules*: the
tokenizer (`[a-z0-9]+`, lowercased, #36) matches words exactly, so
"module" and "modules" are unrelated words, in both directions. The same
gap put *Absolute and relative paths* 4th for "relative path" and
*Activation Energy* above *Activation function* for "activation
functions". It matters beyond search: `create_session(topic)` anchors on
the top result, so a session on "python module" planned around the wrong
note. (A second suspected miss, "adjective adverb" not finding *Object
Complements*, was not one: that note is an empty stub.)

**Decision** (user decision, 2026-12-18): every token, in notes and in
queries alike, is reduced to its singular by a small rule in
`retrieval/index.py` (`_singular`): `-ies` → `-y`; `-sses`, `-shes`,
`-ches`, `-xes`, `-zes` drop the `es`; otherwise a final `s` drops.
Tokens of 3 letters or fewer, digits, and words ending in `ss`, `us`,
`is` or `os` (`class`, `status`, `analysis`) are left alone. Applied on
both sides, so even a wrong cut ("series" → "sery") still matches itself.
Only `search_notes` uses this tokenizer; `get_note`'s exact title lookup
and the exact-title bonus are unchanged.

**Rejected: full stemming** (Porter/Snowball). It catches more
("running" → "run") but merges unrelated words ("relative" → "rel"),
needs a dependency, and is English-only while the vault has Spanish
notes. **Still out of reach:** different words with the same meaning
("adjective adverb" for *Object Complements*); only semantic search
could do that (backlog, "Embedding search", which also notes its tension
with #76).

**Status:** Decided and built (2026-12-18, branch `search-plurals`).
Measured on the real vault, top 3 of 22 queries: the first result
improved for 9 (python module, relative path, command flag, object
complement, kernel modules, activation functions, docker containers,
pipe, neural network), was unchanged for the rest (tcp, class, analysis,
bus, status, series, linux, redirection, ...), and got worse for none;
some 2nd/3rd places shuffled.

---

## 83. Milestone 12 is superseded: the provider is the harness's choice

**Context:** Milestone 12 ("Additional AI providers", `roadmap.md` step
12) was to evaluate a second realtime voice provider and confirm that
switching providers needs no change to durable data or the `tools.md`
contract: the proof of the provider-resilience rule (#2, #5). It was
written when this repo *was* the LLM app, and had been blocked since
2026-08-11 on a second provider's API key. Under the agent-first design
(#76, #77) the user pointed out it no longer fits: the model is chosen
in the harness (Claude Code, OpenCode, Hermes), which is harness
configuration, outside this project's scope.

**Decision** (user decision, 2026-12-18): Milestone 12 is closed as
superseded, not done and not blocked.

- Its real question is answered by construction: the backend never calls
  a model (#76, enforced by `tests/test_agent_boundary.py`), and the
  tools and the database hold nothing provider-specific. Every harness
  connected over MCP already runs its own model against the same tools
  and data, which is the swap the milestone wanted to demonstrate.
- What's left is narrower: the text and voice clients in
  `learning_os/clients/` still call OpenAI directly (Chat Completions,
  Realtime). Moving them to another provider would be code in this repo,
  but it's an optional feature for two secondary clients (#77), parked in
  `backlog.md` ("Another provider for the text and voice clients"), not a
  milestone.

**Status:** Decided (2026-12-18). #2 stays as a constraint on new code
(provider details isolated in `clients/`); #5 stays the voice client's
provider.

---

## 84. Search folds accents instead of splitting on them; embeddings stay deferred

**Context:** The user asked for local embedding search working in Spanish
and English, suspecting `search_notes` was tuned for English. Measuring
the vault (2,097 notes: about 1,600 mostly English, 15 mostly Spanish,
the rest too short to tell) and the search turned up a plain bug: the
tokenizer kept only `a-z`, so an accented word split at the accent
("dirección" → `direcci` + `n`), and the lone `n` matched noise.
"dirección", "canción" and "función de activación" all returned
*N-grams*; "energía" returned *Reformatting a data drive*. Embeddings
were scoped (a multilingual model on ONNX Runtime, about 200 MB on a
nearly full disk, a #76 question about a model in the backend) and then
dropped by the user for now: BM25 with plurals (#82) covers queries that
use a note's words, and agents cover the rest by translating a Spanish
question before searching and by reading files (#80).

**Decision** (user decisions, 2026-12-18):

- Text is folded before tokenizing (`_fold` in `retrieval/index.py`):
  lowercased, Unicode NFKD, combining marks removed ("Dirección" →
  "direccion", "ñ" → "n"), in notes and queries alike, and in the exact
  title bonus. An accented query finds an unaccented note and the
  reverse. `get_note`'s exact title lookup is unchanged.
- Embedding search stays in the backlog ("Embedding search"), with the
  facts found here: the model it would take, the disk it needs, and
  #76's question still open.

**Status:** Decided and built (2026-12-18, branch `search-accents`).
Real vault, 15 queries: the four accent-broken ones no longer return
*N-grams* noise ("dirección" → a note that says "dirección"; "energía"
→ *diabetes*, which does; "canción", in no note, → nothing); the
English and unaccented Spanish queries are unchanged. Still out of
reach, by design: a Spanish question about an English note ("función de
activación" for *Activation function*).

---

## 85. Mistake explanations: 400 characters, and the agent is told

**Context:** #63 set the user's rule that mistake descriptions stay short
(never a transcript fragment) and implemented it as
`MAX_EXPLANATION_CHARS = 280`, a number chosen while building, not by the
user. The first real agent session (2026-12-19) showed the cost: the
agent wrote good explanations of about 400 characters (what the learner
wrote, why it's wrong, the right command), and the backend cut them
silently mid-word ("…only appears on th"). Nothing told the agent the
limit: not the tool description, not the skill. The rule was set when
this repo's own model wrote explanations from prompts written here; now
an agent writes them.

**Decision** (user decision, 2026-12-19): keep the rule, raise the number,
and tell the agent.

- The limit is 400 characters, for mistake explanations and pattern
  occurrences' examples and corrections alike.
- It is stated in the tool schema: the `explanation`, `example` and
  `correction` parameters carry a description with the limit, so every
  harness shows it. Not as a hard `maxLength`: the MCP server validates
  arguments against the schema, so that would reject long text instead
  of storing it (the stricter option, not chosen).
- Text over the limit is still cut, as a backstop, at the last word
  boundary that fits, with an ellipsis (`shorten` in
  `mistakes/service.py`); never mid-word.
- The skill's step 3 says the same in one line.

Old rows are not rewritten.

**Status:** Decided and built (2026-12-19, branch `explanation-limit`).

---

## 86. Search rewards matching more of the query; pattern occurrences keep their session

**Context:** Two problems from the first real agent session (2026-12-19).
(1) Asked "quiz me in redirecions in Linux", the agent called
`create_session("redirections in Linux")` and got a plan anchored on the
general *Linux* note; it noticed, closed that plan and re-planned on the
exact title, but the backend should have got it right. The scores showed
why: *Linux* matched only "linux", but its one-word title earned so much
from BM25's length normalization (34.3) that it beat *Input Output
Redirection and Pipes*, which matched every word (33.3). "Linux
redirection" and "pipes in bash" failed the same way. (2) The mistake
the agent linked to the redirection pattern produced an occurrence with
no `session_id`, because `save_mistake` had no way to take one, so the
"resolved after 2 clean sessions" rule (#81) couldn't count sessions.

**Decision** (user decisions, 2026-12-19):

1. **Coverage factor in `search_notes`:** each note's score is scaled by
   `(1 - w) + w * coverage`, with `w = 0.5` (`COVERAGE_WEIGHT`) and
   coverage the share of the query's content words found anywhere in the
   note (title, body, tags). A short English and Spanish stopword list
   (`in`, `the`, `de`, `en`, ...) is left out of coverage, not out of
   scoring. Chosen over a weaker title-length normalization (title `b`
   0.5), which scored the same on the test set but changes every title
   score; the coverage factor only acts when a query has several words.
2. **`save_mistake` takes an optional `session_id`**, passed to the
   pattern occurrence it creates; the skill tells the agent to pass the
   plan's `session_id` to `save_mistake` and `record_pattern`. The
   `mistakes` table is unchanged (no session column).

**Status:** Decided and built (2026-12-19, branch `explanation-limit`).
Measured on the real vault with 32 queries, each with the note(s) it
should find first: 29 → 31 correct ("redirections in Linux" and "Linux
redirection" fixed; "processes in linux", "python module", "tcp",
"dirección" and the rest unchanged). Still wrong: "pipes in bash" →
*Bash Scripting*. Over 250 other queries (150 exact titles, 100 random
word pairs), the first result changed for 4, each to a note matching both
words; every exact title still finds itself. `create_session("quiz me on
redirections in Linux")` now anchors on the redirection note.


## 87. The MCP server can also serve HTTP, behind a token, for claude.ai and other machines

**Context:** The user wants to study from the Claude phone app and from
claude.ai in a browser, with the same tools, mistakes database and vault.
claude.ai only reaches *remote* MCP servers (custom connectors), calling
them from Anthropic's cloud over public HTTPS; a stdio server on the
laptop is invisible to it. The user has an always-on home server (reached
over SSH) and a Pro plan, which allows custom connectors. A server on the
network can be called by anyone who finds its URL, and the tools write
durable learning data, so it needs authentication. claude.ai's connector
dialog takes OAuth, or fixed request headers; the request headers are a
beta that only some organizations have, so a personal account may not see
them.

**Decision** (user decision, 2026-12-19: build the transport first, on its
own branch):

1. **`learning-os-mcp --http`** serves the same `build_server()` registry
   over streamable HTTP (`mcp_server/http.py`); plain `learning-os-mcp`
   stays stdio. No tool or data change: transport only, like stdio.
2. **A required secret token**, `MCP_TOKEN` (32+ characters; the server
   refuses to start without it), accepted two ways: an
   `Authorization: Bearer` header, or as the first URL segment
   (`https://host/<token>/mcp`), for clients that can't send headers.
   Compared in constant time. The access log is off, because in the path
   form the URL is the secret. OAuth was not chosen: it means running an
   authorization server for one user, and a long random token in an HTTPS
   URL is the same strength for this use.
3. **Stateless HTTP**, so restarting the server doesn't strand a client's
   MCP session; nothing in the tools is per-connection (study sessions are
   in the ledger, #56).
4. **Bound to `127.0.0.1:8765` by default** (`MCP_HOST`, `MCP_PORT`), for a
   tunnel on the same machine to forward to. The SDK's DNS-rebinding
   check stays on, widened to the tunnel's host names (`MCP_PUBLIC_HOSTS`).
5. **One database:** the HTTP server runs where `mistakes.db` lives, and
   every client (phone, browser, the laptop's harnesses) uses that one
   server, so the record is never split across copies. Hosting it on the
   home server, the vault clone there and the tunnel are deployment, done
   next, not code.

**Status:** Decided and built (2026-12-19, branch `remote-mcp`). Tested
offline through the real HTTP app (token refused/accepted in both forms,
tools listed and called, host check), and live on a local port with the
SDK's own streamable-HTTP client (18 tools, a search, 401 without the
token, token absent from the log). Not yet tried from claude.ai: that
needs the deployment.

## 88. The home-server deployment: Docker, Tailscale Funnel, and a vault index that follows the vault

**Context:** #87 made the server reachable over HTTP; this is where it
runs. The user's home server (Ubuntu 26.04, a 2-core Celeron, 3 GB RAM)
already runs Docker CE for other services, including personal data
(Immich), and the user asked for the learning-os services to be isolated
so that someone getting in through the MCP endpoint can't reach the rest
of the machine. claude.ai calls connectors from Anthropic's cloud, so the
server needs a public HTTPS address. Building it showed one more gap: the
vault index, knowledge tree and syllabus index are cached for the life of
the process, keyed only by the vault path. A harness's stdio server lives
for one session, so that never mattered; the HTTP server lives for weeks
while its vault clone is pulled, and would keep serving the vault as it
was at startup.

**Decision** (user decisions, 2026-12-19: Docker for isolation, Tailscale
over Cloudflare):

1. **Three containers in one Compose project** (`deploy/compose.yml`):
   `tailscale` (Funnel, the only way in), `mcp` (the server) and
   `vault-sync` (clones the vault and fast-forwards it every 15 minutes).
   All read-only filesystems, all capabilities dropped, no privilege
   escalation, memory and process limits; `mcp` and `vault-sync` as a
   non-root user. `mcp` sits on an internal network with **no internet
   access**: the backend calls no model (#76), so it needs none, and a
   compromised server can't download tools or send data out. The vault is
   mounted read-only in `mcp`; the GitHub deploy key (read-only on GitHub,
   host keys pinned) lives only in `vault-sync`. No port is opened on the
   host.
2. **Tailscale Funnel**, not Cloudflare Tunnel: no domain to buy, and
   TLS ends on the server rather than at a provider that could read the
   token and the notes. Userspace networking, so the container needs no
   tun device or NET_ADMIN.
3. **The image runs the offline suite** (`deploy/Dockerfile`, a `test`
   stage the runtime stage depends on), so a failing test stops a deploy.
4. **The vault caches follow the vault's git commit**
   (`retrieval/freshness.py`): `get_vault_index`, `get_knowledge_tree`
   and `get_syllabus_index` are keyed by the vault path *and* its HEAD
   commit, read from `.git` without a git binary, and keep one entry. A
   vault that isn't a git checkout behaves as before.
5. **The database moves to the server once** (a SQLite backup copy, then
   the laptop's file is renamed), and the laptop's Claude Code connects to
   the server over HTTP. Its JSON exports and rotating backup stay in the
   server's data volume rather than being committed; copying them out is
   a documented command.

**Status:** Decided and built (2026-12-19, branch `docker-deploy`); steps
in `docs/deploy.md`. The vault-cache change is tested (373 passed, 1
skipped). The images and the compose file were *not* built or run here
(Docker on the laptop needs sudo); `docker compose config` validates the
file. To be confirmed on the server: the build, the Tailscale container
under these restrictions, and a session from claude.ai. Language-Lab
isn't deployed yet.

## 89. A recurrence sends a watching pattern back to active

**Context:** #81 made a new occurrence reactivate only a *Resolved*
pattern. The first English session from claude.ai (2026-12-19) recorded a
new occurrence of "heavier hesitation when explaining complex or abstract
ideas", which was *Watching*, and it stayed Watching. But Watching means
"looks fixed, keep an eye on it": a recurrence is the evidence that it
isn't fixed, and leaving it on watch would let the "resolved after 2 clean
sessions" rule count from a session in which it recurred.

**Decision** (user decision, 2026-12-20): a new occurrence makes a Watching
or a Resolved pattern Active (`store.insert_occurrence`), whether it comes
from `record_pattern` or from `save_mistake(pattern=...)`. Imports are
unaffected: the importer records occurrences first and sets the file's
status last, so an imported Watching pattern stays Watching (tested).
The pattern recorded on 2026-12-19 is not changed retroactively; the tutor
can set it with `update_pattern` if wanted.

**Status:** Decided and built (2026-12-20, branch `pattern-recurrence`).
Still holds under #90 for patterns with no clean check yet; once a
pattern has one, any slip makes it active through the memory model.

## 90. A pattern's status comes from a memory model, not a count of clean sessions

**Context:** #81 took the labs' rule, "Resolved after 2 clean sessions in
a row", set by hand by the agent. The user rejected it (2026-12-20) as
arbitrary: twice isn't enough for patterns, which are mostly about exact
recall (vocabulary, commands), and it ignored forgetting. Checking the
code confirmed worse: "clean" meant only that the slip wasn't recorded,
with nothing showing the session could have caused it; two sessions in
one afternoon counted as two in a row; a resolved pattern was never
looked at again unless it happened to recur; and clean sessions weren't
stored at all. The research (`pedagogy.md`, "When is a pattern fixed?")
backs no fixed count: retention keeps improving with more spaced
relearning sessions and its authors say "how much is enough" is open; a
clean recall right after practice is weak evidence and one after a long
gap strong (Bjork); the best gap grows with the retention horizon
(Cepeda et al. 2008); relearning after a lapse is fast; items that keep
failing need a different approach (Anki's leeches).

**Decision** (user decision, 2026-12-20, after asking for the research):

1. **Deliberate clean checks are recorded**, in a new table
   `pattern_checks` (schema v4), through a new tool `check_pattern(area,
   name, note, session_id)`. A check is a task the tutor set up where the
   slip could happen, answered from scratch (not recognised). A slip on a
   check is an ordinary occurrence. A session where the pattern just
   didn't come up records nothing.
2. **The pattern's memory model is FSRS** (`fsrs` on PyPI, the official
   Python implementation, pure Python), with its default parameters,
   which were fitted on large collections of Anki reviews: occurrences are
   "Again", clean checks "Good", replayed in order on read
   (`mistakes/pattern_memory.py`), never stored. Day-scale only: no
   learning steps, no fuzz, 90% desired retention. It gives
   `stability_days`, `difficulty` (learned per pattern from its
   history), `next_check` and `due`. A clean check counts for more after
   a long gap and for almost nothing the same afternoon (offline check:
   1.89 → 1.90 days); a slip cuts stability without zeroing it; intervals
   have no ceiling, so a resolved pattern still comes back. With one slip
   and checks on time, resolving takes about 5 clean checks over about 10
   weeks; a pattern that slipped more takes longer.
3. **Status is computed** once a pattern has a clean check: `active` if
   the last event was a slip, `resolved` at stability of 90 days or more,
   `watching` in between. Before the first clean check the stored status
   stands (the labs' import, or active after a slip, #89), and the
   pattern is due a day after its last slip, so imported watching or
   resolved patterns get verified. `update_pattern` no longer takes
   `status`; only the importer sets it.
4. **`needs_new_approach`** when a pattern slipped 4 or more times after
   a clean check and isn't resolved (Anki's leech default is 8, common
   advice 4 to 8; patterns get at most one check a session). The skill
   tells the tutor to change approach then, not repeat it.
5. **The numbers that are this project's own** (90 days for resolved, 4
   lapses) only name states for display; they don't decide when checks
   happen. FSRS's own parameters do.
6. **Two or three checks a session**, most overdue first
   (`list_patterns(area, due_only=True)` sorts by `next_check`): every
   existing pattern starts due, since none has a check, and checking all
   of them at once would take over the session.
7. Also: `check_pattern` joins `TUTORING_TOOLS`, so the text and voice
   clients' tutor can follow rule 12 too; the patterns export carries the
   checks.

**Not done:** fitting FSRS's parameters to the learner's own checks (the
optimizer needs PyTorch, too heavy for the server image, and there are
no checks yet; backlog). Concepts keep their own hand-picked scheduler
(#44) for now; moving them to FSRS is the next PR, by the user's choice.

**Status:** Decided and built (2026-12-20, branch `pattern-recurrence`,
with #89). Not yet seen in a real session: whether agents set up real
checks, rather than recording "clean" for patterns that never came up,
needs a look at the first sessions' `pattern_checks` rows.

## 91. Concepts are scheduled by FSRS too

**Context:** #44 scheduled concepts with FSRS's forgetting-curve shape
but this project's own growth rates (×2.5 for a correct answer with
application, ×1.8 correct, ×1.15 partial, ×0.65 at worst for a mistake,
difficulty steps of 0.05 to 0.15) and a 30-day cap on intervals. Its
reason for not using FSRS's parameters was sound for *per-user fitting*
(about five graded observations a session, against the hundreds fitting
needs), but it threw away FSRS's *default* parameters too, which are
fitted on large collections of Anki reviews, not on the learner. After
#90 put patterns on FSRS, the user asked (2026-12-20) for concepts to
follow in a separate PR, which this is. The user's original worry: that
the forgetting curve wasn't taken into account and old progress would
look current.

**Decision:**

1. **The concept scheduler is FSRS** (`mistakes/memory.py`, shared with
   patterns: `fsrs` with its default parameters, day-scale, no fuzz, 90%
   desired retention). Every scoring-eligible observation, from either
   table, is one review, replayed in time order on read.
2. **Outcomes map to ratings** in #44's order: `incorrect` (and every
   mistake) → Again, `partial` → Hard, `correct` → Good,
   `correct_with_application` → Easy. `not_reached` still isn't evidence.
3. **Weight:** FSRS has no notion of the grader's certainty, so an
   observation weighted under 0.5 (confidence for a mistake, quality for
   evidence) counts as Hard whichever way it points: a shaky signal can't
   push the schedule far. The same 0.5 as `SHAKY_SETTLED_THRESHOLD`; a
   stated choice, not fitted.
4. **No cap:** intervals grow as FSRS says (its own maximum is 100
   years). A concept recalled on time keeps earning longer gaps.
5. **The profile shows forgetting.** `MasteryEstimate` gains
   `stability_days`, `recall_now` (FSRS's predicted chance of recalling
   it today, which falls with time) and `next_review`.
   `conceptual_understanding` keeps its meaning, what the evidence
   showed, and every consumer of it (planner classes, CV strengths) is
   unchanged; `recall_now` is the number that answers "have I forgotten
   it?".
6. `recommend_review`'s overdue ratio keeps its shape: days since the last
   observation over the interval FSRS set after it.

Checked against the laptop's August data: four months on, every concept's
predicted recall is between 0.33 and 0.54, so all of them are due, the
oldest and weakest first; under #44 a concept answered correctly once
still showed understanding 1.0 and no sign of time passing.

**Not done:** fitting FSRS to the learner's own history (backlog, as for
patterns); whether CV strengths should require a minimum `recall_now`
(decided since: yes, #94).

**Status:** Decided and built (2026-12-20, branch `concepts-fsrs`, on top
of `pattern-recurrence`). Not yet checked against real recall: whether
`recall_now` predicts what the learner actually remembers.

## 92. Topics have a life cycle: fields, topics, items, stages

**Context:** The vault holds notes, but a note says only that something
was written once, not that it was studied or is remembered. The system
already scores a concept with no evidence as untracked (`null`, #43, #45),
but that is all it can say: "in the vault, never tested" and "never heard
of it" look the same, a topic that came up in questions but has no note
has no identity anywhere, and the planner collapses its per-concept
classes (untracked / shaky / settled) into one `target_difficulty` for the
whole session, so the tutor never gets a per-topic plan. The user wants
every topic to go through one life cycle, whether it starts in the vault,
in a question or in a Study Desk draft, and the tutor to treat a
never-studied topic differently from a tracked one. Designed with the user
over several messages (2026-12-20); this entry records it before any code.

**Decision** (user decisions, 2026-12-20):

1. **Three levels.**
   - **Field**: the vault's domains and maps (`maps.json`'s
     `expected_domain` and the map notes; read-only, the robots own them,
     #70). Each field has a **tier**: `priority`, `normal` (the default for
     a field never set) or `ignore`. A new tool sets it (e.g.
     `set_priority(field, tier)`, "make vim a priority", "ignore
     politics"); tiers are stored in `mistakes.db`, not the vault. A tier
     covers every topic under the field.
   - **Topic**: a vault note title; or, for something that came up in
     questions with no note, a name kept in a new table, linked to the note
     by title once one exists (e.g. after `/study-notes`).
   - **Item**: one exact fact under a topic, as cue → answer (Vim: "delete
     from the cursor to the end of the line" → `D`; a `tar` flag; a word's
     meaning). Each item has its own FSRS card (#90, #91), how often it was
     asked and its slips. Tiny questions are item events: a first exposure
     if the item is new, a lapse if it had been learned. **The agent creates
     an item only after asking the user**, and checks the topic's existing
     items for a duplicate first ("vim D", "D key in vim" and "delete to
     end of line" are one item). A slip on an item can also be an
     occurrence of a pattern; patterns stay the cross-cutting *why*
     (#81, #90), items the *what to remember*.
2. **Stage, per topic**, computed on read from its evidence, never stored
   or set by hand: `new` (never tested), `learning` (first gradings,
   short stability), `review` (holds over longer gaps), `relearning` (a
   miss after being in review). These are FSRS's own card states, on the
   concept model of #91. There is no terminal "mastered": anything can
   lapse (a label for very long stability can come later, as "resolved"
   did for patterns).
3. **Origin, per topic** (one or several): `vault`, `asked`,
   `study-desk`. Origin changes the material and the priority, not the
   tracking: a vault topic never studied and a topic first met in a
   question both start `new`.
4. **Signals that a topic needs study:**
   - questions: "what is X?", "how does X work?", "what's the difference
     between X and Y?", each recorded (a short form of the question, not the
     conversation);
   - Study Desk drafts and unticked items in `Study Desk/_Study log.md`,
     read from the vault (read-only). Answering a draft's prompts is
     self-study the system can't verify, so the topic stays `new` until
     tested;
   - slips and times asked, which raise a topic's or item's priority.
5. **Off-interest questions** (an `ignore` field, or no field) are
   recorded quietly and kept out of the queue; when they recur, the agent
   suggests adding the field. Recording costs little and catches
   interests the user didn't know about.
6. **The queue:** the tier decides what enters; FSRS due-ness orders what
   is in it (most overdue first); times asked, slips and Study Desk raise
   priority. New material is limited per session so reviews aren't
   crowded out: starting values **2 new topics and 5 new items** per
   session, hand-picked (not fitted) and changeable through the same
   priorities tool.
7. **The tutor teaches by stage, per topic.** The session plan gives each
   concept its stage, replacing the single session-level difficulty:
   - `new`: one quick guess first (attempting an answer before being taught
     helps even when wrong, the pretesting effect; one question, not a
     grind), then teach (from the note if there is one, with an example),
     then immediate recall and one application. A correct answer right
     after being taught only starts `learning`: retrieval strength is high
     then and proves little (Bjork, #90). The next-day check is the first
     real evidence;
   - `learning`: recall first, basics, short gaps;
   - `review`: skip definitions, go to application and transfer (rule 11);
   - `relearning`: a quick refresh on what slipped; relearning is faster
     than first learning.
8. **Web checks, selectively.** The agent checks the web (the backend never
   calls a model or the web, #76) only when: there is no note; the note
   looks thin or doubtful, or disagrees with what the agent knows; the fact
   varies by version or changes over time (command flags across tools and
   distros, software versions, anything recent); or the learner doubts the
   answer or the agent isn't sure. Not for clear, established basics a good
   note covers. The user's own notes can be wrong too: where a note and the
   sources differ, the tutor says so and suggests fixing the note with
   `/study-notes`, and never edits the vault. A topic with no note gets the
   same suggestion. Clients that can't search (the voice client) say so.
9. **Honest limits:** the system sees what is asked, practised and
   missed, not real use ("the keybindings I use most" needs a source such
   as the practice labs' history); item duplicates and the names of asked
   topics depend on the agent's matching; questions only reach the
   backend where the connector is on.

**Build order** (each step with its skill rules and tests):
1. Stages and origins for topics (on #91's concept FSRS model); the plan
   gives a stage per concept; the skill's per-stage tutoring.
2. Items: table, FSRS card per item, the ask-first creation tool with the
   duplicate check, item events from questions and slips.
3. Fields and tiers: the priorities tool, the queue, per-session limits,
   quiet recording of off-interest questions; the skill's selective
   web-check rule.
4. Study Desk as a source.

Not in scope: drills (a quick run over due items only); the user may
connect this to Anki instead, later.

**Status:** Decided (2026-12-20, the user's design). **Step 1 built**
(branch `topic-lifecycle`): stages on FSRS (`mistakes/memory.py`'s
`stage`, mature at 21 days of stability as in Anki), origins `vault` and
`asked`, the `questions` table (schema v5) with `record_question`,
`get_topic` and `list_topics`, a stage per concept in the session plan
and in the profile, and skill rules 13 (questions), 14 (teach by stage)
and 15 (selective web checks, moved up from step 3 because topics with no
note now arrive in step 1). Questions don't yet change a topic's schedule
or priority; that comes with the queue (step 3). **Step 2 built** (same
branch): `items` and `item_reviews` (schema v6), tools `add_item` (needs
`confirmed_by_learner=true`; refuses a near-duplicate, same answer or a
cue inside the other or cues sharing half their non-filler words, unless
`distinct_from_similar`), `review_item` (asked / missed → Again, hard,
recalled → Good; a miss can record a pattern occurrence) and `list_items`
(stage, lapses, `due`, `needs_new_approach` at 4 lapses as for patterns),
topics counting their items, skill rule 16. The similarity line (half the
words) is a stated starting point, not fitted. **Step 3 built** (same
branch): `priorities` and `study_settings` (schema v7); tools
`set_priority`, `set_session_limits`, `list_priorities`, `study_queue`.
Two changes from the design, both found while building: (a) a tier can
also be set on **one topic**, the finest level (topic, then map, then
domain), because the vault's `VIM` note sits in no domain or map, so
"make vim a priority" was impossible with fields alone; (b) the limits
have their own tool rather than sharing `set_priority`, to keep each tool
single-purpose (`AGENTS.md`). The queue: due topics, new asked-about
topics up to the limit, due items (at most 10), priority before normal;
ignored and unfiled topics stay out, and those asked about 3 or more times
come back as `suggestions` (3 is hand-picked). The planner: an automatic
session starts from the first priority topic with a note when any
priority is set, ignored fields leave the domain rotation, and a plan
keeps at most the new-topics limit of never-tested concepts (anchor
exempt); `add_item` refuses past the new-items limit in one session. The
skill: rule 13 records off-interest questions without mentioning them.
**Step 4 built** (same branch), completing the build order: topics from
the vault's `Study Desk/` (its notes, and the unticked "Created/Updated
[[X]]" items of `_Study log.md`, read-only), origin `study-desk`, `new`
until tested, queued as new topics after the ones asked about: drafts
before additions to existing notes, oldest log entry first. One addition:
a Study Desk topic with no field of its own counts as `normal`, not
`unfiled`, because the learner chose to capture it (an explicit ignore
still wins); and the Study Desk folder is not a field (the planner's
folder guess would have made it a domain). Checked on the real vault: 54
Study Desk topics, each draft's field from its tag. All four steps built;
not yet seen in a real session.
Depends on #91 (branch `concepts-fsrs`).

---

## 93. Language practice has two modes: speaking and grammar dissection

**Context:** The user starts language practice in two different ways, and
the system treats both the same. (1) **Speaking practice:** "let's
practise Japanese now, let's discuss X", often by voice; its point is to
catch the errors they make while speaking and the words they lack. (2)
**Grammar dissection:** typed, almost never by voice; they paste a phrase
(a song verse, a line from a manga or an anime, a textbook sentence) and
ask for its grammar, then follow up. Today "practise a language" triggers
the tutor skill and plans a session from Language-Lab's curriculum (#31);
errors become patterns under the language. Grammar questions are recorded
nowhere: rule 13 explicitly skips "a word in language practice", which
was wrong.

Evidence: six Gemini chats the user exported on 2026-12-24 (five
Japanese, one Mandarin; 21 prompts). Asked in English and in Spanish, they
fall into clear kinds: dissect a found sentence ("Ashi ga nagakute sa",
「もし この まま 学校 を やめたら」, a song verse by verse); contrast two
forms (kureru vs morau, で vs に, node vs kara, shinsha vs atarashii
kuruma); a word or how to say something (通学, みんな, 場合, "¿cómo
expresar girar?"); ask for examples ("all simple sentences with 場合",
"旅行, JLPT N5/N4 sentences only"); follow-ups that show how deep a gap
is ("build nagakute from the basic form", "the formal of kaita?",
"explain again, I don't get it", "can we do the same for commuting to
work?", an attempt at transfer); and "remind me the difference between
kureru and morau", something learned and forgotten. The user will move
this usage to Claude with the connector, so the chats are evidence for the
design, not data to import. Designed with the user, 2026-12-24.

**Decision:**

1. **Two modes, chosen by how the learner starts.** "Let's practise
   [language]", "let's discuss [topic] in [language]" → **speaking**.
   "Explain / dissect this sentence", "what's the difference between X
   and Y", "what does X mean here", "remind me…" → **grammar**. The tutor
   answers in the language the learner asked in (English or Spanish).

2. **Both modes start from the learner's patterns.** At the start, the
   tutor loads that language's patterns, due ones first
   (`list_patterns(language, due_only=true)`), and the language's due
   items. Being aware of them is not enough: the tutor makes the learner
   face them.

3. **Speaking mode.**
   - Steer the conversation so the weak forms are needed: keep the
     learner's topic, bend the questions (a past-tense pattern → ask about
     last weekend; で vs に → ask where things happened).
   - **Correct as it happens** (user's choice). A new error: a brief
     recast (the sentence said correctly) and carry on. A slip on a known
     pattern: prompt a self-correction instead ("again, with the right
     particle?"); in classroom studies prompts led to more learner repair
     than recasts (Lyster & Ranta 1997), and a known error is where the
     learner has the knowledge to repair.
   - Record: a slip on a known pattern → `record_pattern`; producing the
     form correctly where the conversation required it → `check_pattern`
     (2–3 per session, #90); a recurring new error → a new pattern.
   - Collect the words the learner reached for and didn't have ("how do
     you say…?", a switch to English or Spanish, a long pause in voice).
   - At the end: the errors with their corrections, the missing words, and
     one question about which words to track as items (within the
     per-session limit, #92).

4. **Grammar mode.**
   - Each grammar point becomes a **topic** under the language
     (`record_question`, e.g. "Japanese: もし…たら", "Japanese: で vs に"),
     with the sentence as the question. The rule-13 exclusion of language
     practice goes.
   - Words become **items** (only after asking, with the duplicate check,
     #92), the sentence where the learner met the word kept as context.
   - "Remind me…" and "explain again, I don't get it" mean the topic was
     known and forgotten, or not understood: a miss, not just a question.
     A contrast that keeps coming back (で vs に) is a pattern of kind
     `transfer`.
   - If the sentence touches one of the learner's patterns, say so ("the
     で/に point you've slipped on before").
   - End, optionally, with one production prompt: the learner's own
     sentence using the point ("make one with もし…たら"); correct use
     counts as a check of a related pattern. Explanation alone is the
     lecture-and-affirm the project avoids; one production turns it into
     retrieval without forcing a drill.

5. **The direction of a word follows where it was met.** Recognising a
   word (通学 → "commuting to school") and producing it ("commuting to
   school" → つうがく) are separate memories, and production lags
   recognition. An item stays one cue → one answer → one FSRS card, and
   gains a `direction`:
   - a word lacked while **speaking** → `production` (cue: the meaning or
     situation; answer: the word, with its reading);
   - a word met while **dissecting** → `recognition` (cue: the word, with
     its sentence as context; answer: the meaning);
   - when a recognition item reaches the `review` stage, the tutor offers
     to add the production direction: the harder card once the easier one
     holds, rather than doubling every review from the start (Anki's
     forward and reverse cards, added later instead of together).

6. **Patterns that keep relapsing** (`needs_new_approach`, #90): in either
   mode, switch to a short explanation with contrasted examples instead of
   more of the same conversation.

7. **Languages.** Add `chinese` (Mandarin) to the languages the system
   recognises; the vault already has its roadmap. Language-Lab stays out
   of this change (user, 2026-12-24): no import of its known words,
   mistakes or roadmaps onto the server for now, and its Anki plugin is
   not part of this (see the parked drills idea under #92).

**What this needs, roughly:** items gain `direction` and `context`
(schema change, existing items read as `production`, since all so far
came from recall); the skill gets a language-practice section and rules
for both modes, and rule 13 changes; `chinese` joins `LANGUAGES`. No new
tool is expected: the modes are tutor behaviour over the existing tools.

**Limits:** the backend can't tell which mode a conversation is in; the
agent decides from how it started. Whether Claude's own voice mode calls
MCP tools mid-conversation is unverified, so speaking practice by voice
may record nothing there (the repo's voice client does call tools, but
still can't persist mistakes, #22/#64). Recasts are easy to miss in
conversation, which is one reason the end-of-session list exists.

**Status:** Decided and built (2026-12-24), branch `language-modes`,
stacked on `topic-lifecycle`. Builds on #90 (patterns), #91 and #92
(topics, items, limits). Built: schema v8 (items `direction`, `context`);
`add_item(direction, context)`, duplicates checked within one direction;
`list_items` gives `offer_production`; `chinese` in `LANGUAGES` (the
vault's Chinese notes now infer the `chinese` domain); skill rule 17 and a
"Language practice" section, rule 13 rewritten. One addition found while
building: "remind me…" needed a way to count as a miss, since topics
outside a session had none, so `record_question` gained `forgotten`,
which writes an `incorrect` evidence row (source `learner_forgot`, keyed
by the session or, outside one, by the moment). "Explain again, I don't
get it" stays a plain question: not understanding is not forgetting. No
new tool. Not yet seen in a real session.

---

## 94. CV strengths must still be remembered

**Context:** `get_cv_strengths` listed concepts with understanding ≥ 0.7,
read from what the learner once showed. Since #91 each concept also has
FSRS's predicted recall today (`recall_now`), and #91 left open whether a
CV strength should require it. On the laptop's August data every concept
understood then now predicts recall between 0.33 and 0.54: under the old
rule they would all still be claimed, four months on. Separately, the
filter `mistake_count > 0` dated from before graded evidence (#44): a
concept the learner had only ever answered right was never a strength.

**Decision:** a CV strength must be something the learner still
remembers (user, 2026-12-24). `get_cv_strengths` keeps a concept only
when its understanding is ≥ 0.7 **and** its `recall_now` is ≥ 0.7
(`RECALL_FLOOR`, hand-picked: the same line as understanding; reviews come
due at 0.9, so a strength stays claimable for a while past its review
date, not months after). Each strength carries `recall_now` and
`next_review`. A faded strength drops off and comes back once shown
again. Any tracked observation qualifies, mistakes or graded answers
(`observation_count > 0` replaces `mistake_count > 0`). Job fit, in the
skill's `career.md`, uses the same line, and lists relevant concepts
understood once but faded as "known, needs a refresh".

**Status:** Decided and built (2026-12-24), branch `cv-recall`.

---

## 95. A pattern's kind is confirmed by the learner, at the end of a session

**Context:** A pattern's kind (knowledge / habit / transfer / fluency,
#81) decides how the tutor works on it: re-teach the rule, practise
under load, contrast with Spanish, or just more practice. The tutor picks
it from one exchange, and can't see why the learner slipped. In the
English session on claude.ai (2026-12-19) it guessed two kinds wrong:
"comparative structure errors" was recorded as `knowledge`, but the
learner knows "more" needs "than" (a `habit`); "stacked prepositions"
("improve my technique from at home") was the learner correcting
themselves mid-sentence, not an error at all. The learner only found out
by reading the data while this repo was being developed, and asked for
it to be part of using the system instead: the tutor should ask.

**Decision:**
1. Patterns gain `kind_confirmed` (schema v9; every existing kind is
   unconfirmed). `update_pattern(kind_confirmed=true)` records the
   learner's answer; setting a new `kind` without it makes it a guess
   again.
2. Skill, rule 12: at the end of a session or practice, for patterns
   that came up with an unconfirmed kind (at most three, this session's
   slips first), ask one short question that tells the kinds apart ("do
   you know 'more' needs 'than', or is it new?", "is that from
   Spanish?"), and record the answer with a diagnosis starting "Learner
   confirmed:". Not answering is fine; ask another time, never twice a
   session. The question is part of the session's close (SKILL.md step
   5) and of speaking practice's end (rule 17).
3. Skill, rule 12: a self-correction mid-sentence is not a slip: neither
   corrected nor recorded; frequent ones that cost fluency can be a
   `fluency` pattern; when unsure, ask at the end.

Why the learner: the kinds differ by what's in the learner's head
(knows the rule or not, thinking in Spanish or not), which their output
alone doesn't show; one question settles what several sessions of
guessing wouldn't.

**Status:** Decided and built (2026-12-24), branch `cv-recall` (same PR
as #94). The two patterns above are corrected on the server by hand once
this is deployed (user's answers, 2026-12-24).

---

## 96. The Linux practice lab becomes `cs-hands-on`, a workspace that tracks nothing

**Context:** `pavsmg/linux-practice-lab` was where this project started:
a Claude Code sandbox with its own `MISTAKES.md`, `PYTHON_MISTAKES.md`,
practice logs, a `ROADMAP.md` with retention checks, and an `Inbox.md`
promoted to the vault. Unused since 2026-08-01. Its patterns were
imported here on 2026-12-18 (#81), but its `CLAUDE.md` still told an
agent to track mistakes in its own files, with the old "2 clean sessions"
rule (#90 replaced it), and pointed at an old vault path: a session there
would have recorded in two places under two sets of rules. The one thing
it does that this repo can't is give practice commands a safe place to
run.

**Decision** (user, 2026-12-24): rename it `pavsmg/cs-hands-on` and keep
only that job: a disposable, git-ignored `sandbox/` and kept exercises in
`topics/<domain>/`. Its new `AGENTS.md` (imported by `CLAUDE.md`) says
tutoring goes through the `learning-os-tutor` skill and records nothing
in files. The old tracking files and `CLAUDE.md` move to `archive/` as
history. The July retention results from its practice log were added on
the server as graded evidence (5 rows, quality 0.7 as reconstructed,
source `linux-practice-lab`); its three Inbox entries became vault notes
through `/study-notes`.

**Status:** Done (2026-12-24): `cs-hands-on` commit `40395d3`, vault
commit `6d7153f`.
