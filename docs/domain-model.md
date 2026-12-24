# Domain Model

The core entities the backend tracks, independent of any specific
provider or UI. These are what `tools.md`'s functions read and write, and
what `architecture.md`'s provider-resilience principle is protecting.

## Mistake entry

Not just knowledge coverage — a detailed history of actual mistakes:
forgotten concepts, bad explanations, recurring confusions, vocabulary
errors, grammar errors, bad habits, wrong assumptions, whatever's relevant
to the domain. Before a new session, the assistant consults this memory to
decide what needs review, what needs consolidating, and what can be
treated as solid — the same role `MISTAKES.md` plays for one language in
`Language-Lab`, generalized across every tracked domain.

Fields:

- concept
- explanation
- category
- severity
- timestamp
- corrected (bool)
- confidence
- links to related notes (vault wikilinks)

Enough structure that a future session can query it precisely rather than
skim a free-text log.

## Evidence (decisions.md #44)

The two-sided counterpart to a mistake entry: a mistake row is written
when something goes wrong, an evidence row is written for the graded
outcome of every planned concept at the end of a session — success
included, not just failure. Written once per session by an LLM-judged
pass over that session's transcript (`sessions/grading.py`), not per
turn — the same tool-calling burden rule 3 already fights for isn't
doubled by also asking for a per-turn "success" call.

Fields:

- domain
- concept
- timestamp
- outcome — one of `not_reached` / `incorrect` / `partial` / `correct` /
  `correct_with_application` (the last requires a rule-11 novel-scenario
  transfer question actually cleared, not just a correct definition)
- quality — how strongly the transcript evidence supports this specific
  grade (0–1), distinct from `outcome`'s discrete performance level
- source — which pass produced this row (`"session_grading"` today)
- session_id

`not_reached` is a real, written outcome for a planned concept the
session never actually quizzed — recorded so it isn't silently dropped,
but never scored: mere discussion isn't evidence of understanding, only
an actual recall/production check is (`pedagogy.md`'s illusion-of-
competence concern, extended to this table). Existing `mistakes` rows are
read alongside `evidence` rows as negative evidence, not migrated into
this table — both stay the source of truth for conceptual understanding
together.

## Evidence reviews (decisions.md #63)

A human correction of one evidence row's outcome. The graded row itself
is immutable — never edited or deleted. Reviews form their own
append-only history (`evidence_reviews`) and the latest review per
(session_id, domain, concept) wins for scoring, with full weight: a
correction carries reviewer certainty by construction. Result-only by
design — the grader's concept/domain attribution is not reviewable, and
the original grade stays on record for audit. A stale correction (made
from an outdated listing) is rejected rather than applied.

## Session ledger (decisions.md #63)

Compact per-session metadata — id, domain, objective, concepts,
started/finished timestamps, grading status, grader version. Never a
transcript: those stay in `logs/<session_id>.log` as ephemeral
diagnostics, outside the database. Growth rule: one session costs one
ledger row plus one evidence row per planned concept, regardless of how
long the conversation ran. The ledger is observability, not scoring
input — scoring reads only mistakes, evidence, and reviews.

Mistake explanations are capped at 400 characters (`MAX_EXPLANATION_CHARS`,
#85; 280 before) —
a one-line misconception summary for personalizing future questions, not
a transcript fragment. The limit is stated to the agent in the tool
schema; longer text is cut on write at a word boundary, with an ellipsis,
never mid-word. Older rows are never rewritten by migration. The same
limit applies to a pattern occurrence's example and correction.

## Error patterns (decisions.md #81)

A recurring slip, distinct from a mistake on one concept: it can cut
across topics ("assuming flag meaning transfers across commands") or not
be a knowledge gap at all. Three tables:

- `patterns`: `area` (the skill: `english`, `linux`, `python`, or a vault
  domain; not the lab's name), `name` (unique per area, case-insensitive),
  `kind` (`knowledge` / `habit` / `transfer` / `fluency`, or null until
  clear), `kind_confirmed` (schema v9, #95: the learner confirmed the
  kind; false for a guess), `status` (`active` / `watching` / `resolved`), `diagnosis`
  (free text), `related_concepts` (optional note titles), `source`,
  created/updated timestamps.
- `pattern_occurrences`: each time it showed up: timestamp, `example`,
  `correction`, `source`, optional `session_id`, and optional
  `mistake_id` pointing at the `mistakes` row it is (via
  `save_mistake(pattern=...)`). This is the link to mistakes; the
  `mistakes` table is unchanged.
- `pattern_checks` (`decisions.md` #90): each deliberate check that came
  out clean: timestamp, `note` (what was asked), `source`, optional
  `session_id`. A check where the slip happened is an occurrence.

Times seen, last seen and recent examples are computed from occurrences,
never stored. So is the pattern's memory model (#90): its occurrences
(FSRS "Again") and clean checks ("Good") are replayed through FSRS with
its default parameters, giving `stability_days`, `difficulty` (1 to 10),
`next_check` and `due`; `lapses` counts slips after the first clean
check, and 4 or more set `needs_new_approach` unless it's resolved. The
status comes from the same model once there's a clean check: `active` if
the last event was a slip, `resolved` once stability reaches 90 days,
`watching` in between. Before the first clean check the stored `status`
stands: the importer's, or `active` after a new occurrence (#89); only
the importer sets it now. Kind and diagnosis are the tutor's
(`update_pattern`). Patterns never feed mastery, review scheduling or
the planner. They have their own export, `mistakes_patterns_export.json`
(patterns without the computed fields, every occurrence and every clean
check). Imported from the labs'
`MISTAKES.md` files once (`learning-os-language-import`,
`learning-os-pattern-import`): "seen Nx" became N occurrences stamped with
the import time, since the files keep no dates.

## Topics and questions (decisions.md #92)

A **topic** is a vault note title, or, for something that came up in the
learner's questions with no note, the name the agent gave it. Topics are
computed, not stored: what's stored is the evidence (mistakes, graded
evidence) and one new table,

- `questions`: `topic` (normalised to the note's title when one exists),
  `question` (short, never the conversation), optional `domain`,
  `source`, optional `session_id`, timestamp. Exported to
  `mistakes_questions_export.json`.

A topic's **stage** comes from its FSRS history (`mistakes/memory.py`),
grouped by concept name across domains: `new` (never tested), `learning`
(never yet mature), `review` (stability of 21 days or more, Anki's
"mature" line), `relearning` (was mature, isn't now). Its **origins** are
`vault` (a note exists) and `asked` (a question was recorded);
`study-desk` (step 4: a note in the vault's `Study Desk/` folder, or an
unticked "Created/Updated [[X]]" item in `Study Desk/_Study log.md`, both
read-only; a Study Desk topic with no field of its own counts as
`normal`, since the learner chose to capture it). A vault note never tested is `new`
exactly like a topic first met in a question. `MasteryEstimate` carries
the stage too, and the session plan gives one per concept.

**Items** (step 2) are exact facts under a topic, cue → answer (Vim:
"delete from the cursor to the end of the line" → `D`):

- `items`: `topic`, `cue` (unique per topic, case-insensitive), `answer`,
  optional `domain`, `source`, `created_at`, and (schema v8, #93)
  `direction` (`production`, the default and every earlier item's, or
  `recognition`) and `context` (the sentence a word was met in);
- `item_reviews`: each time one came up: timestamp, `outcome` (`asked`,
  `missed`, `hard`, `recalled`), `note`, `source`, optional `session_id`.

Each item's FSRS card is replayed from its reviews on read (`asked` and
`missed` are Again, `hard` Hard, `recalled` Good), giving the same stage,
recall_now and next review as a topic; `lapses` counts asks and misses
after it was once recalled, and 4 set `needs_new_approach` unless it's in
review. Both tables are exported to `mistakes_items_export.json`.

**Priorities** (step 3): `priorities` (`field` → `tier`, `priority` or
`ignore`; normal is the absence of a row) and `study_settings` (the
per-session limits, `new_topics_per_session` and
`new_items_per_session`, defaults 2 and 5), exported to
`mistakes_settings_export.json`. A field is a vault domain (the planner's
`infer_domain`), a vault map (the note's home in `maps.json`) or one
topic. A topic's fields are its note's domain and home map plus the
domains its evidence, questions and items were recorded under.

## Learner profile / mastery

On a request like "quiz me on algorithms," the assistant retrieves the
relevant atomic notes (see `retrieval.md`), understands the relationships
between them, builds a natural conversation from that material, asks
questions, asks for explanations in the learner's own words, detects gaps
as they show up, and adapts the rest of the conversation accordingly —
rather than following a fixed script.

This generalizes what a language-specific `ROADMAP.md` note already does
for one domain (grammar/vocab topics with status) to every domain in the
vault, including ones with no existing roadmap structure at all (math,
physics, sport). A learner profile is the per-domain, per-concept mastery
estimate this retrieval-and-tutoring loop reads and updates.

What "mastery" honestly measures here is conceptual understanding, not
overall competence: whether the learner can produce a concept's definition,
mechanism, or distinction from a related idea on demand — not whether they
can apply it under real, unscripted conditions (solve a novel problem,
execute a skill, use a language spontaneously). See `pedagogy.md`'s
"Realistic goals" for why conversational testing can support the former
reliably but not the latter.

The currently-implemented `MasteryEstimate` (`mistakes/models.py`) is
`conceptual_understanding: float`, `mistake_count: int` (mistakes-table
rows only, its original meaning), and `observation_count: int` (the
two-sided total across both tables, decisions.md #44) per (domain,
concept), plus its FSRS memory model (decisions.md #91), computed on read
from the same observations: `stability_days`, `recall_now` (the
predicted chance of recalling it today, which falls with time) and
`next_review`. Understanding says what the evidence showed; `recall_now`
says how much of it should still be there. It still doesn't distinguish conceptual from applied
competence within that single scalar — `correct_with_application`
evidence moves the score by contributing a stronger observation, not by
tracking applied competence as a separate field — a real, still-open gap
this schema hasn't closed.

## Session

See `learning-engine.md` for the full session lifecycle. At the domain
model level, a session is the unit that ties everything together: it
consumes learner-profile and mistake data going in, and produces updates to
both plus a summary going out.
