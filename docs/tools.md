# Tool / Function Interface

The model talks to the backend through small, single-purpose functions
rather than a few large ones. Each function does exactly one thing — avoid
"god functions" that bundle multiple responsibilities, since that's exactly
what would make swapping providers (`architecture.md`) hard later.

All of the functions below are registered in
`tools_interface/__init__.py` (15 today). That registry is the single
contract; MCP (`mcp_server/server.py`, for agents), the text client
(`clients/chat.py`) and the voice client (`clients/voice/loop.py`) are
transports over it, not separate interfaces. A tool is registered only once
it works (`decisions.md` #79).

None of these functions calls a model (`decisions.md` #76). Where a job
needs judgment, the caller does it and hands the result in: the tutor's
grades go to `finish_session`, and CV wording is written from
`get_cv_strengths`. How to tutor, grade and word things is the tutor skill
(`skills/learning-os-tutor/`).

## Who sees which tools

- **Agents over MCP** see all 29. The tutor skill tells them which to use
  when: the whole session lifecycle (`create_session` → `save_mistake` →
  `finish_session`) is theirs to drive.
- **The text and voice clients' tutoring model** sees only the 14 names in
  `TUTORING_TOOLS` (`clients/tutor_prompt.py`): `search_notes`,
  `get_note`, `related_notes`, `save_mistake`, `get_recent_mistakes`,
  `list_patterns`, `record_pattern`, `check_pattern`, `record_question`,
  `add_item`, `review_item`, `list_items`,
  `get_language_profile`, `get_curriculum`. The client code drives the
  session lifecycle itself (planning, grading, closing), so its model
  never needs those. Text and voice share one list on purpose, so the two
  can't drift into different tutors.

Adding a function to the registry therefore exposes it to agents
immediately, but to the clients' tutoring model only if you also add it
to `TUTORING_TOOLS`.

## Knowledge (`retrieval.md`)

- `search_notes`
- `get_note`
- `related_notes`

## Progression (`domain-model.md`)

- `get_learning_profile` — per concept: `conceptual_understanding`, the
  counts, and its FSRS memory model (`decisions.md` #91): `stability_days`,
  `recall_now` (predicted chance of recalling it today) and `next_review`.
- `estimate_mastery` — conceptual understanding of one concept, derived from
  both recorded mistakes and end-of-session graded evidence
  (`decisions.md` #44). Returns `null` for a concept with no recorded
  history: "no evidence yet," which is not the same as understood, and is
  deliberately not reported as a score (`decisions.md` #45).
- `recommend_review` — concepts ranked by how overdue they are on their
  FSRS schedule (#91).

## Error memory (`domain-model.md`)

- `search_mistakes`
- `save_mistake` — records a live, in-conversation correction (rule 2/3).
  Not the evidence-capture mechanism for successes: those are graded once
  at session end (`decisions.md` #44), not via a per-turn tool, so the
  model is never asked to call a "success" counterpart to this.
  Optional `pattern` (and `pattern_area`, default the domain): the
  mistake is also recorded as an occurrence of that error pattern
  (`decisions.md` #81), carrying the optional `session_id` (#86).
- `get_recent_mistakes`

## Error patterns (`domain-model.md`, `decisions.md` #81)

Recurring slips, not single mistakes; never scored into mastery.

- `list_patterns(area=None, status=None, due_only=False)` — patterns with
  kind, status, diagnosis, times seen, last seen and recent examples, most
  recent first, plus each one's memory model (`decisions.md` #90):
  `clean_checks`, `last_checked`, `lapses`, `stability_days`,
  `difficulty`, `next_check`, `due`, `needs_new_approach`. `due_only`
  keeps the ones to check now, most overdue first.
- `record_pattern(area, name, example, correction=None, kind=None,
  related_concepts=None, session_id=None)` — one occurrence (a slip),
  creating the pattern if it's new. `kind` only fills an empty kind. The
  pattern becomes active and its next check comes close. A slip on a
  deliberate check is recorded here too.
- `check_pattern(area, name, note=None, session_id=None)` — a deliberate
  check that came out clean: the tutor set up a task where the slip could
  happen and it didn't. A session where the pattern just didn't come up
  is not a check. Unknown pattern → error.
- `update_pattern(area, name, kind=None, diagnosis=None,
  related_concepts=None, kind_confirmed=None)` — sets kind or diagnosis
  and merges in related note titles; unknown pattern → error.
  `kind_confirmed=true` records that the learner confirmed the kind
  (#95); a new `kind` without it resets it to false (a guess again).
  Patterns report `kind_confirmed`. The status is not set by hand: it
  follows from the slips and clean checks (#90).

## Topics (`domain-model.md`, `decisions.md` #92)

A topic is a vault note title, or a name from the learner's questions
when there's no note. Its stage (`new` / `learning` / `review` /
`relearning`) comes from the concept's FSRS history; its origins are
`vault` (a note exists), `asked` and `study-desk` (a draft in the vault's
`Study Desk/`, or an unticked item in its `_Study log.md`; step 4), with
`study_desk` saying `draft` or `updated`.

- `record_question(topic, question, domain=None, session_id=None,
  forgotten=False)` — a question that shows the learner doesn't know a
  topic yet ("what is X?"). `topic` is normalised to the note's spelling
  when a note exists; a language's grammar point is named like
  "Japanese: で vs に". `forgotten` (#93): the learner says they knew it
  and lost it ("remind me…"); also writes an `incorrect` evidence row
  (source `learner_forgot`, quality 1.0), so the topic's schedule takes
  it as a failed recall. Returns the topic.
- `get_topic(title)` — one topic: stage, origins, times asked, recent
  questions, and the concept's memory model if it was ever tested. Any
  title works; one nobody asked about or tested is `new`.
- `list_topics(stage=None, origin=None)` — topics tested, asked about or
  with items, most recently active first. Vault notes never tested nor
  asked about aren't listed. Each topic counts its `items` and
  `items_due`.

Items (#92 step 2) are exact facts under a topic, cue → answer, each with
its own FSRS card:

- `add_item(topic, cue, answer, confirmed_by_learner, first_outcome="asked",
  distinct_from_similar=False, domain=None, session_id=None,
  direction="production", context=None)` — only after the learner said
  yes (`confirmed_by_learner=false` → error). Refuses a near-duplicate of
  one of the topic's items asked the same way (same answer, one cue
  inside the other, or cues sharing half their words), naming it, unless
  `distinct_from_similar`. `direction` (#93): `production` (cue the
  meaning, answer the form; a word lacked while speaking) or
  `recognition` (cue the form, answer the meaning; a word met in a
  sentence); `context`: that sentence. A word's two directions are two
  items. `list_items` reports `direction`, `context` and
  `offer_production` (a recognition item in review with no production
  item for the same form).
- `review_item(topic, cue, outcome, note=None, session_id=None,
  pattern=None, pattern_area=None)` — `asked` / `missed` (FSRS Again),
  `hard` (Hard), `recalled` (Good). A miss can also record a pattern
  occurrence. Unknown item → error listing the topic's items.
- `list_items(topic=None, due_only=False)` — items with stage, times
  asked, lapses, recall_now, next_review, `due`, `needs_new_approach`;
  `due_only` sorts the most overdue first.

Priorities (#92 step 3). A tier (`priority` / `normal` / `ignore`) can be
set on a vault domain, a vault map or one topic; the finer wins (topic,
then map, then domain), and at one level priority beats ignore. A topic
with no field and no tier is `unfiled`. Topics report `fields` and
`tier`.

- `set_priority(field, tier)` — unknown field → error naming the closest
  domains and maps. `normal` removes the tier.
- `set_session_limits(new_topics_per_session=None,
  new_items_per_session=None)` — 0 to 50; defaults 2 and 5. The planner
  keeps at most the new-topics limit of never-tested concepts in a plan
  (the anchor always stays); `add_item` refuses past the new-items limit
  within one `session_id`.
- `list_priorities()` — tiers, limits, the vault's domains and maps.
- `study_queue()` — due topics (most overdue first), new topics asked
  about or on the Study Desk (up to the limit: most asked first, then
  Study Desk drafts before additions to existing notes, oldest log entry
  first), due items (at most 10),
  priority before normal, ignored and unfiled left out; `suggestions`:
  ignored or unfiled topics asked about 3 or more times.

`create_session()` with no topic starts from the queue's first priority
topic with a note when any field is a priority, and leaves ignored fields
out of its domain rotation.

## Sessions (`learning-engine.md`)

- `create_session` — the plan includes `stages`, each concept's stage
  (#92), for the tutor to teach by.
- `finish_session(session_id, grades=None)` — closes the session and
  records the tutor's grades as evidence (`decisions.md` #44, #76): one
  grade per planned concept (outcome, quality, a rationale citing the
  exchange), judged with the tutor skill's rubric. A planned concept with no grade is recorded `not_reached`.
  Without grades the session closes ungraded and can be graded by a later
  call; once graded, later calls record nothing. Works from the session
  ledger if the process that planned the session has restarted.
- `summarize_session`

## Language module (delegates to `Language-Lab`, integrated in Milestone 10
— see `decisions.md` #7, #23)

- `get_language_profile`
- `get_curriculum`


## Career (`domain-model.md`'s learner profile, read-only)

- `get_cv_strengths` — the concepts the learner has shown solid
  understanding of (≥ 0.7) and still remembers (#94: FSRS's predicted
  recall today ≥ 0.7), with their evidence, `recall_now`, `next_review`
  and vault importance, most foundational first; empty when there's
  nothing to claim yet. A concept understood once and faded since drops
  off until it's shown again. The agent
  writes the CV lines from these, and judges job fit by comparing a job
  description with `get_learning_profile` (tutor skill,
  `references/career.md`). Replaced `summarize_skills_for_cv` and
  `analyze_job_fit`, which asked a model to write (#76).
