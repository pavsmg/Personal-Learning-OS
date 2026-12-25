# Post-MVP Backlog

`roadmap.md`'s 12-step build is done (Milestone 12 superseded,
`decisions.md` #83). Everything here is work that doesn't
fit either of the project's other trackers: things already implemented
and tested but whose real claim is about live model behavior, not yet
confirmed against an actual conversation; and enhancement ideas that
aren't scoped or decided yet. `decisions.md` still holds the "why" for
anything that graduates out of here into real work — this doc just keeps
the "what's still owed" list from disappearing into session-start
guesswork.

## How to use this doc

- **Living doc, like `milestones.md`.** Edit in place — add, remove,
  reorder. Don't preserve stale entries for history's sake; `git log` and
  `decisions.md` already keep that record.
- **Pending real-session validation** items get removed from here the
  moment they're confirmed — the corresponding `decisions.md` entry's
  Status flips from Proposed to Decided at the same time, so that log
  stays the single source of truth for *why* something is trusted.
- **Improvement ideas** are discussion-stage: not yet scoped, not yet
  decided. When one actually gets built, it graduates — remove it from
  here, give it a real `decisions.md` entry the way every other
  architectural choice gets one.
- **Parked on purpose** (last section) is also an exception: ideas
  that were built or seriously weighed and then deliberately removed.
  Each says why it went and what it would take to come back, so it isn't
  re-proposed from scratch or forgotten. Its "why" lives in
  `decisions.md`; the code, in `git log`.
- **The robot overlap plan** (next section) is the exception: it isn't
  discussion-stage, it's the ordered to-do list the user chose to work
  from next (2026-12-17). Work it top to bottom.

## Robot overlap plan: next work (2026-12-17)

**Why this section exists.** The vault now has its own maintenance
workflow: eight scheduled robots (Claude Code routines) running the
vault's skills in `~/Documents/Obsidian-Digital-Brain/.agents/skills/`,
described in the vault's `ROBOTS.md`. They run daily on the vault's
`vault-health` branch, and are robust and in daily use. On 2026-12-17, 10
of 11 subjects in the robots' stage tracker were `settled` (physics was
`compared`).

The split between the two projects:

- **The robots own the vault's shape:** notes, maps, homes, labels,
  typed relations, duplicates, syllabi.
- **This repo owns what the user actually knows:** tutoring sessions,
  mistakes, graded evidence, mastery, review scheduling.

Where the two overlap, **the robots' implementation wins** (user decision,
2026-12-17). Every overlap found is on this repo's side: vault-maintenance
work it did itself before the robots existed. When an item gets built, it
gets a real `decisions.md` entry and its box here is ticked.

### Priority 1: remove what clearly overlaps

- [x] **Merge branch `vault-tree-domains` (`decisions.md` #69) first.** It
  makes this repo *read* the robots' rules (`retrieval/vault_rules.py`
  reads `.claude/vault.toml`) and tree (`retrieval/tree.py` reads
  `.claude/health/maps.json`) instead of copying them. Tests: 339 passed
  on 2026-12-17. Done 2026-12-17: `master` fast-forwarded to it locally
  (not pushed).
- [x] **Retire the domain classifier** (`backend/src/learning_os/classification/`,
  command `learning-os-classify-domains`). #51–#56 used it to write 1,116
  `domain:` labels into notes; #69 already made it report-only. Its last
  output ("file this note under one of these maps") is the robots' job:
  notes inherit domain from their home map, the Index organizer
  (`vault-tidy maps`) proposes homes, the Evaluator decides, the Fixer
  applies, and the Gap finder flags weak homes (`arbitrary_home`). This
  also closes the two classifier ideas further down ("Multiple domains per
  note", "Taxonomy-aware classification"). Done (#70): package, command,
  `embed_texts` and the embedding-model setting deleted; both ideas
  removed below.
- [x] **Retire `learning-os-graph check`.** The robots' checker
  (`vault-audit/scripts/vault_check.py`, daily at 06:00) already finds
  `REL-UNKNOWN`, `REL-DANGLING`, `REL-ASYMMETRIC`, plus `REL-STRING`,
  `REL-SEQUENCE` and `REL-SELF`, which this repo's version lacks. The
  Fixer acts on its findings. Done (#70), with
  `vocabulary_violations()`.
- [x] **Retire `learning-os-graph duplicates`** (#67). Covered by the
  checker's `DUP-NAME` (case, plural, punctuation and near-miss
  spellings); the Evaluator does the merges and renames. **Keep** the
  title-collision guard in `load_vault`: it protects this repo's loader
  from bad data, which is not the same as auditing the vault. Done (#70):
  command and `find_collisions()` deleted. There was no real guard to
  keep (`load_vault` silently let the last-walked file win), so one was
  built: it now logs a shared title and keeps the file with the smaller
  path.
- [x] **Stop writing typed relations from this repo** (the #67 bulk pass,
  473 notes by parallel agents). The Connector (`vault-connector`, nightly
  at 01:00) does this per settled subject, with evidence, spot-checked by
  the Evaluator. Clear relation-authoring items out of this doc; hand
  #67's open content question (`Linux.md`'s `also-known-as: "[[Linux
  Kernel]]"`) to the robots instead. Done (#70): no relation-authoring
  items were left open in this doc beyond this one. The `Linux.md`
  handoff is the user's call (this repo doesn't edit the vault); still
  open on the vault side.
- [x] **Record the boundary as a decision** (#70: "the vault
  robots own the vault's structure; this repo only reads it"), and update
  `CLAUDE.md`, `AGENTS.md`, `README.md`, `architecture.md` and this doc to
  match. Done; `retrieval.md` and `technologies.md` updated too.
- [x] **Open question for the removals:** delete the code outright, or
  leave a retirement message on the commands (the way the classifier's
  `--apply` exits 2 today)? Answered 2026-12-17: delete outright.

### Priority 2: use the robots' output instead of building our own

- [x] **Flip `infer_domain` to tree-first** (the item of that name at the
  end of this doc, #69). The tree gives a domain to 962 notes on
  `vault-health` (679 on `main`). Today the note's own `domain:` comes
  first because `mistakes.db` history is keyed on the domain string. That
  item waits for `domain_drift` ≈ 0; it was **52** on `vault-health` on
  2026-12-17 (43 on `main`). Needs care, not speed: getting this wrong
  cuts existing history off from its concepts. The tag, folder and
  title-pattern guesses after the tree step become a last resort.
  Done (#71, 2026-12-17), without waiting for drift ≈ 0 (user decision:
  no real use yet, and the robots keep fixing the tree). Measured first:
  on `vault-health` 56 notes change domain and 0 history keys are cut
  off; on `main` 74 change and 1 is (`Gradient descent`, 1 mistake).
- [x] **Study order from the syllabi, not from our own graph.** Drop
  `learning-os-graph order`, and rework the item "Topological study order
  from `requires`" further down to read order from the syllabi. The
  Syllabus builder writes a learning order per subject from authoritative
  sources into `.claude/syllabi/<node>.md`. Done (#72): `order`,
  `study_order()` and `has_cycle()` deleted; `retrieval/syllabi.py` reads
  the syllabi (10 on `vault-health`, 1,968 topics, 1,241 notes); the item
  below is now "Study order from the syllabi".
- [x] **Drop `learning-os-graph coverage`.** The robots' stage tracker
  (`.claude/health/stages.json`, read through `stages.py`) shows which
  subjects the Connector has finished. Keep only the reader this repo
  needs to say which notes a relation-aware answer covers (`AGENTS.md`
  rule). Done (#73): the command is deleted; `RelationGraph.coverage()`
  and the `Coverage` every ranking returns stay. No `stages.json` reader
  was added, since nothing here needs one yet.

### Priority 3: decisions for the user

- [ ] **Language curriculum: two sources of truth.** `get_curriculum`
  reads Language-Lab's roadmap (`language/loader.py`, under
  `language_lab_path/languages/<lang>`), while the Syllabus builder writes
  `GERMAN ROADMAP.md` and the other language roadmaps into the vault from
  CEFR sources. Pick one. Touches `decisions.md` #7 (Language-Lab stays a
  separate project).
- [x] **`technicity:` has no owner.** This repo parsed it (#68) and
  `vault.toml` allows it, but no robot wrote it and **0 notes** carried it.
  Done (#75): dropped, on notes and on answers alike, not given to a
  robot. The idea is parked below ("Parked on purpose").
- [x] **Two kinds of "what to study next".** The robots' daily summary's
  "Next to study, from the gap lists" means notes *missing from the
  vault*; this repo's planner means concepts *the user is weak on*. Keep
  both, but name them so they don't get confused.
  Done 2026-12-18: the robots say "notes to write" / "missing
  prerequisites" (vault PR #7); this repo says "due for review" and "not
  practised yet". The names are in `architecture.md`.

### Later: connections, not removals

- [ ] **Quiz on Study Desk notes.** The vault's `study-notes` skill adds
  "Your turn" prompts to new notes, but nothing records the user's
  answers. The tutor could quiz on these and record the result as
  evidence: testing what the user knows is this repo's job.

### Keep as is (not overlap)

- Everything about testing knowledge: text and voice tutoring, mistake
  memory, graded evidence, mastery, review scheduling, end-of-session
  grading, Career/CV coaching, the Language-Lab import, the MCP server.
- Reading the vault: BM25 search, backlink-based importance,
  `vault_rules.py`, `tree.py`.
- ~~**A coupling to protect:** the Evaluator's hard rule "never edit a
  leaf note's `domain:`"~~. Gone with #71: `infer_domain` is tree-first,
  so that rule no longer protects this repo's history. Changed in the
  vault at the user's request (vault commit `efdbf99`, #71): the
  evaluator may now set a leaf's `domain:` to its home map's when the home
  is right.

### Other work still waiting (from the 2026-12-17 catch-up)

- [ ] **Build `decisions.md` #64:** voice sessions still save no
  mistakes. The decided fix is for the backend to detect and save them
  from the transcript during the turn.
- [ ] **Run real text and voice sessions.** Only 13 sessions exist (all
  2026-08-17 and 08-24; 20 mistakes, 38 evidence rows). The "Pending
  real-session validation" items below wait on them.
- [x] ~~Milestone 12 stays blocked until a second provider's API key
  exists.~~ Superseded (#83); see "Parked on purpose".
- [ ] **Try #93 (language practice) in real sessions** (built, branch
  `language-modes`): does "let's practise Japanese" steer towards due
  patterns and correct as it goes, does a grammar question get recorded
  as a topic with words offered as recognition items, and does Claude's
  voice mode call the tools at all?
- [ ] **Try #92 (topic life cycle) in real sessions** (all four steps
  built, branch `topic-lifecycle`): do agents record questions and ask
  before adding items, do stages change how they teach, and does the
  queue pick what the learner wants?
- [ ] **Fit FSRS to the learner's own history** (#90, #91): once a few
  hundred pattern checks and graded observations exist, run FSRS's optimizer
  (`fsrs[optimizer]`, needs PyTorch: run it on the laptop, not in the
  server image) and use the fitted parameters. Before that, compare
  predicted recall at each check with what happened.

## Pending real-session validation

Grouped by rule, since more than one decision sometimes touches the same
rule:

- **Rule 1** — `decisions.md` #29. Stop reformulating "how would you
  explain X" after a clear "I don't know"; explain directly instead.
  Check: a real "I don't know" on unfamiliar material gets a direct
  explanation + example on the next turn, not another rephrased question.
- **Rule 5** — `decisions.md` #28, #30. Grounding source is
  domain-appropriate (vault tools vs. Language-Lab tools); word-level
  vocabulary needs no grounding lookup at all. Check: a fresh,
  never-tracked vocabulary question gets explained directly — no
  `get_note`/`search_notes` attempt, no disclosed gap.
- **Rule 10** — `decisions.md` #25 (core disclosure mechanism already
  confirmed live), refined by #28 (scope narrowed to exclude
  Language-Lab-sourced concepts). Check: the model doesn't call `get_note`
  on a curriculum/mistake label expecting a vault match, and doesn't
  disclose a vault gap for a concept it has real tracked data on.
- **Rule 11** — `decisions.md` #26. Applicative follow-up after a correct
  explanation. Not exercised at all yet — no real session so far has
  reached a correct explanation to follow up on. Check: after the learner
  gives a correct definition, the model poses a novel-scenario application
  question before moving to the next concept.
- **Rule 5 (mid-conversation grounding)** — `decisions.md` #35. Grounding
  applies to any concept about to be quizzed on, not just the planned
  list. Check: bring up a related-but-unplanned concept mid-session and
  confirm (via `--debug`/the session log) the model actually calls
  `search_notes`/`get_note`/`related_notes` for it before quizzing,
  instead of treating "not on the original list" as an exemption.
- **CV summary vault-importance weighting** — `decisions.md` #40. The
  data plumbing (sort by importance, `vault_importance` field in the
  prompt) is verified against real data; whether the LLM's summary
  actually leads with foundational concepts is unconfirmed. Check: once
  2+ real strengths exist with differing importance, call
  `summarize_skills_for_cv()` for real and confirm the more foundational
  one is emphasized/leads, not just listed in the same order as always.

- **Voice open/close parity** — `decisions.md` #48. Voice now opens the
  session itself (`response.create` after `session.update`) and gets a
  spoken wrap-up when you press Enter. Offline tests cover the protocol
  messages; live behaviour is unconfirmed. Check: start `learning-os-voice`
  and say nothing — the tutor should greet and ask its first question
  unprompted; then press Enter and confirm a spoken recap arrives before
  the summary line.
- **Two-sided evidence grading over a real voice session** — `decisions.md`
  #44. The grading pass reads `logs/<session_id>.log`, the format voice
  already writes, so it's structurally able to grade a voice session the
  same as a text one (closing #22) — but that's untested against a real
  voice conversation, only against real text sessions and offline fakes.
  Check: run a real `learning-os-voice` session, let it end, and confirm
  `evidence` rows and `GRADE:` log lines appear for it exactly like a text
  session's.
- **Voice audio/transcription fixes across #58, #59, #60, and #61** —
  four real sessions and an Opus-led review surfaced problems in
  sequence: mis-transcription and startup stutter (#58); a blocked event
  loop, audio cut off at close, VAD fragmentation, a barge-in cancel race
  (#59); console interleaving and stale-response bleed-through (#60); and
  a full hardening pass (#61) that found #59's audio-drain math was
  actually still broken, #60's response-id filter could make Enter stop
  ending the session, tool calls could still block dispatch, Ctrl+C could
  hang for minutes, the echo-cancel module could leak on startup failure,
  barge-in never truncated the server-side item, and more (16 findings
  total, see `decisions.md` #61 for the full list). All fixed at the code
  level, including a new async-iterable `FakeRealtimeConnection` test
  harness (`test_realtime_loop_dispatch.py`) that finally exercises the
  live event-dispatch logic directly rather than only helper functions.
  **None of it verified against a real voice session yet** — four
  decisions deep on this system without a single live confirmation.
  Check, in one real `learning-os-voice` session on the same
  speakers/open-mic setup: (a) the transcript reads as real words, not
  fragments or hallucinated phrases, and keywords/model swap seem to
  help; (b) the assistant's audio doesn't sound raspy during its own
  turns; (c) the closing recap's audio isn't cut off; (d) no
  `response_cancel_not_active` error appears at all now (not just
  self-heals); (e) the console output stays readable throughout, not just
  around barge-in; (f) Ctrl+C exits immediately, not after a long hang;
  (g) barge-in mid-sentence doesn't have the tutor later refer to
  something you never heard it say.

## Improvement ideas — session planner

Opened 2026-08-12. Most of these have since been built and are kept as
`[x]` records with their `decisions.md` entry; the `[ ]` ones are the
genuinely open, not-yet-scoped items. The domain-classifier records below
(phases 2 and 3, the clustering passes, the rescope) describe tooling
`decisions.md` #70 deleted; the labels they wrote stay in the vault, and
the vault's robots now decide domains.

**Denominator warning:** the vault-coverage percentages in the
domain-classification items below were computed against a note count of
1,560. `decisions.md` #65 later measured the vault at **1,828** notes, so
those percentages read high. The absolute counts are still right; don't
recompute a rate from them without re-measuring.

- [x] ~~Feed real mastery data into difficulty/duration~~ — done,
  `decisions.md` #43. Evidence classes (`untracked`/`shaky`/`settled`,
  split at 0.5 on `conceptual_understanding`) replace the averaged scalar;
  `target_difficulty` aggregates a session's concepts to
  `foundational`/`consolidating`/`extending`; duration is sized per-class
  (shaky costs more minutes than settled) and stays out of the prompt.
  Wired into `SYSTEM_PROMPT_TEMPLATE` via a new `Starting point:` line, so
  the values actually get read, not just computed. Thresholds and the
  none/all/mixed aggregation are v1 constants checked against real data
  (10 tracked pairs today) but not tuned — flagged in the decision entry
  as the first thing worth revisiting once real session volume gives more
  than one or two tracked concepts per domain.

- [x] ~~Phase 1: folder fallback~~ — done, `decisions.md` #49.
  `_infer_domain` now falls back to the vault's top-level folder name
  before giving up to `"general"`. Honestly scoped: verified against the
  real vault to change **zero** real notes today (every note in a topic
  folder already has a tag), and doesn't touch `TCP.md` itself (root
  note, no folder). A safety net for future folder-organized notes, not a
  fix for the present gap. The real target — 790 real root-level notes
  with neither domain frontmatter nor a tag, `TCP.md` among them — is
  phases 2 and 4 below.
- [x] ~~Phase 2: embeddings-based domain classifier~~ — done,
  `decisions.md` #51. Writes `domain:` straight into vault frontmatter
  (the user's explicit choice, against my recommendation of a
  backend-owned cache) — the first place this project mutates the vault
  instead of only reading it. Applied for real: 49 notes classified
  clean into 19 real domains. Real gotcha found and fixed before touching
  any file: the naive first pass used `infer_domain`'s existing tag
  fallback for classes and picked up organizational meta-tags, not just
  subject domains — `transconcept` (25 notes: `Object`, `Callback`,
  `Event`...) nearly became a "domain" and pulled `JavaScript`/`WebSocket`
  into it. Fixed with `MIN_CLASS_SIZE = 5` (kills one-off tag noise
  automatically) and an explicit, user-confirmed `EXCLUDED_CLASS_DOMAINS`
  set (`{"transconcept"}` today) for the well-populated-but-not-a-domain
  case a count filter can't catch. `TCP.md` itself is still unclassified,
  honestly — no `networking` class exists anywhere in the vault's real
  domain signal for it to match against, a data gap, not a threshold one.
- [x] ~~Discover new domains by clustering, seed `networking`~~ — done,
  `decisions.md` #52. `TCP.md`'s cluster had no domain because
  `networking` didn't exist as a domain anywhere in the vault, not
  because of a threshold or matching problem — so a one-off clustering
  pass (same embedding math as #51, grouping instead of matching) went
  looking for real, coherent topics among the 741 still-unlabeled notes.
  Found 9 clean clusters (≥5 notes each); user approved 8 as new domains
  (`networking`, `linux`, `javascript`, `algorithms`, `databases`,
  `computer-architecture`, `data-structures`, `bash-scripting`) and
  explicitly excluded one non-technical cluster (`masculinity-and-society`
  content) from the tutoring domain system. 70 notes seeded, then #51's
  classifier re-run against the new classes matched 32 more on its own.
  **`TCP.md` now reads `domain: networking`, confirmed directly** — the
  case that started #49 is closed. Deferred, not decided: whether a note
  can carry more than one domain — real schema change
  (`MistakeEntry`/`SessionPlan`/`recommend_domain` are all single-`str`
  today), not yet needed since none of the 9 candidate clusters actually
  overlapped with each other.
- [x] ~~Phase 3: neighbor-vote inference (`related_notes`)~~ — done,
  `decisions.md` #53, all four of #49's phases now built. Checked first
  whether it still added anything beyond #52's clustering: yes, 292 of
  the 639 remaining notes had a clear plurality domain among their real
  graph neighbors. `min_votes` tuned against real evidence, not guessed —
  `>= 2` produced 123 matches but included two real mislabels
  (`Windows`/`MS-DOS` → `linux`, from being *contrasted with* Linux, not
  part of it); `>= 3` (the shipped default) dropped to 64 and removed
  both on manual review. Two honest borderline cases applied as-is by
  user choice: `macOS`/`Android` → `linux` at full confidence — not
  noise, but a sign the `linux` domain #52 seeded reads more like
  "Unix/OS-family fundamentals" than strictly Linux. Applied for real:
  64 more notes (`UDP`, `JWT`, `init`, `ARP`, `HTTP requests`...).
  Unlabeled count: 639 → 575.
- [x] ~~Lower `min_votes` to 2 with real manual review~~ — done,
  `decisions.md` #54. Re-running at `min_votes=2` gave 107 candidates;
  read the actual note content (not just titles) for every structurally
  risky one and found 18 real errors (~17%) — `Windows`/`MS-DOS`/
  `Wininit.exe`/Mingw (contrasted-with-Linux, the same pattern #53 found),
  `GUI`→bash-scripting and `client-server model`→databases (wrong domain
  outright), `ultra-learning`→classical-ml (name collision with ML's
  "meta-learning," it's actually a study-technique note), `deep
  learning`→agents-llm (should be `deep-learning`, which exists, lost by
  one vote), and several too-generic notes (`Python objects`/`PYTHON
  ROADMAP`/`Python interpreter`/`programming language`/`interface`/
  `server`/`software application`/`USB flash drive`/`PCI devices`/`stock
  firmware`). The Python-related misses trace back to a real
  naming-scope issue: `agents-llm` absorbed general Python-tooling notes
  during #52's seeding, so it's broader in practice than its name
  suggests — flagged, not fixed. Applied the other 89.
  `DEFAULT_MIN_VOTES` stays 3; `--min-votes 2` is now documented as "use
  with a real manual review," not a safe default. Vault total: **1074 of
  1560 notes (68.8%) now carry a real domain**, up from 985 (63.1%).
- [x] ~~Second clustering pass over neighbor-vote's "stuck" notes~~ —
  done, `decisions.md` #55. Of 486 remaining unlabeled notes, 164 have
  real graph neighbors but none of them carry a domain either — the
  original `TCP` shape. Re-ran #52's clustering scoped to just those 164;
  found 17 real clusters (3+ members) out of 98 total. Presented each
  cluster's actual titles to the user per decision, not auto-approved by
  size: `python` (new, 5 notes — otherwise would've drifted into
  `agents-llm` later, same naming-scope problem #54 just flagged),
  `frontend` (new, 8 notes — React/Vite/CSS, kept separate from the
  existing `javascript` domain by user choice), `software-engineering`
  (new, 9 notes across 3 small meta clusters — Microservices/SDK/IDE/
  Software Quality), `personal-development` (new, 11 notes — the first
  non-technical domain in the system; two smaller non-technical clusters,
  dance and personal finance, 3 notes each, were explicitly left out).
  Two more clusters folded into existing domains without a separate
  question (unambiguous fit): Flynn Taxonomy/Mutex-semaphore-race-
  condition → `computer-architecture` (+6), X Window/compositor/Hyprland
  → `linux` (+3). Left alone: a 4-note cluster too ambiguous to name
  ("PLAN", "ENLARGEMENT"...) — not read, not guessed at; Unicode/encoding
  and a couple other small generic clusters, same reasoning as #51's
  exclusions. 42 applied total. Vault total: **1116 of 1560 (71.5%)**, up
  from 1074 (68.8%).
- [x] ~~Revisit `agents-llm` and `linux`'s scope~~ — done (decisions.md
  #56). Split `linux` (81) into `linux` (53) + new `operating-systems`
  (28: general OS/systems-programming fundamentals + other-OS-family
  notes); split `agents-llm` (36) into `agents-llm` (18) + new
  `knowledge-representation` (8: KG/ontology cluster) + existing `python`
  (+10 tooling notes, 5 → 15). 46 notes reassigned, existing `domain:`
  values overwritten (not a fill-in — bypassed `apply_classifications`'
  skip-if-labeled behavior via a one-off verified script).
- [x] ~~Phase 4: deprioritize `"general"` in `recommend_domain()`~~ —
  done, `decisions.md` #50, picked up ahead of phase 2 by explicit user
  choice (cheapest of the four, and the only one with real effect on
  today's data). `"general"` now only wins the automatic-mode rotation
  when it's the *only* domain with any tracked activity at all — verified
  against a copy of the real `mistakes.db`: a `"general"` mistake
  backdated 90 days (older than every real domain, enough to have won
  under the old rule) still loses to `languages`.
- [ ] **Progressive iteration of concepts** — present a concept as a
  series of versions, each solving a problem the previous version
  introduced, so the learner sees each component's purpose and how
  complexity accrues, instead of being handed the final complex system.
  Pedagogical rationale (and limitations) lives in `docs/pedagogy.md`
  ("Progressive iteration of concepts"). Not scoped; per AGENTS.md it
  needs a `pedagogy.md` check before any code, and a real
  `decisions.md` entry if it graduates to work. Deliberately does not
  touch durable data (`mistakes.db`, mastery math) or the
  `tools_interface.TOOLS` contract — it surfaces in the session-design /
  prompt layer.

## Improvement ideas — retrieval / knowledge graph

**Read this first (`decisions.md` #65).** The reading primitives for the
typed-relation items below are **already built** in
`retrieval/relations.py` — `closure()` (relation-aware transitive
traversal), `foundational()` (transitive-`requires` ranking with its
own coverage), `discounted_backlinks()` (hub/MOC-discounted in-degree).
Study order is no longer computed here: it is read from the vault's
syllabi (`retrieval/syllabi.py`, #72). `uv run learning-os-graph`
measures them against the real vault. **Nothing consumes them on purpose**:
`most_important()` is untouched and no tool exposes them. So what's left
open below is the *consumer* decision in each case, not the graph code —
don't rebuild the reader.

#62's original numbers were measured on a rigged comparison and corrected
by #65: the typed subset is **112 notes of 1,828 (6%)**, and the typed vs.
raw-backlink top-10 overlap is **3, not 4**. Where an item below still
quotes 102 notes or 4/10, #65's numbers are the right ones.

- [x] ~~Weighted graph centrality core primitive~~ — done, `decisions.md`
  #37. `VaultIndex.most_important(limit)` ranks notes by backlink count;
  exposed as `most_important_notes`. Known tradeoff, still unresolved:
  raw in-degree conflates "foundational" with "generic and overused" — a
  note like `Object` or `Event` could rank high from casual cross-domain
  mentions rather than real domain centrality. PageRank-style recursive
  weighting (each in-link weighted by the linking note's own importance)
  is the named fix if raw counting proves too coarse in practice.
- [x] ~~First application: blind-spot cold-start fallback~~ — done,
  `decisions.md` #37. `create_session`'s automatic mode now offers a
  foundational, never-tracked concept instead of erroring when there's no
  mistake history to work from at all.
- [x] ~~Tiebreak within `related()`'s tiers~~ — done, `decisions.md` #38.
  Same-tier neighbors now rank by backlink count, alphabetical only as
  the tiebreak.
- [x] ~~Priority layer on top of #32/#33~~ — done, `decisions.md` #39.
  Concepts within the same overdue-urgency bucket now prefer the more
  foundational one. No case in today's real `mistakes.db` exercises it
  (only `classical-ml` has 2+ concepts, and their urgency gap is genuine,
  not close) — validated synthetically instead, same pattern #32/#33
  used before real data existed to demonstrate them.
- [x] ~~Weighting Career/CV strength summaries toward demonstrated
  mastery of hub concepts~~ — done, `decisions.md` #40. Scoped to
  `summarize_skills_for_cv` only, not `analyze_job_fit` (job relevance,
  not vault centrality, is the right signal there). All four named
  applications of the centrality primitive are now built.
- [ ] **Embedding search (semantic retrieval).** Lexical search (BM25 +
  plurals, `decisions.md` #36, #82) can't find a note whose words the
  query doesn't use: "adjective adverb" won't find *Object Complements*,
  "how a program finds a file" won't find *Absolute and relative paths*.
  Embeddings (a vector per note, nearest neighbours to the query's
  vector) would, as a second signal blended with BM25 rather than a
  replacement. Named as future work in #12 and deferred in #36. Open
  questions before scoping it: (1) **#76** says the backend never calls a
  model, and embedding is a model call; either a local embedding model
  counts as computation rather than judgment (needs its own decision),
  or the embeddings are computed outside the backend (a client, or a
  vault robot writing an index this repo reads) and the backend only
  does the vector math; (2) #70 deleted the last embedding code
  (`embed_texts`, the classifier), so any provider choice must stay
  isolated from the tool contract and durable data; (3) agents that can
  read files already search the vault their own way (#80), so measure
  how often lexical search misses in real sessions (the "Report misses"
  lines) before building it. (2026-12-18) Scoped once and dropped for
  now (#84): the candidate was `multilingual-e5-small` (118 MB int8 ONNX,
  about 100 languages, Spanish questions finding English notes) on ONNX
  Runtime (no PyTorch), blended with BM25; about 200 MB on disk, an
  estimated 10-20 min to embed the vault once on this machine's 2-core
  Celeron, then incremental.
- [ ] **Replace raw in-degree in `most_important()` with transitive
  `requires` depth** (`decisions.md` #62). The tradeoff #37 logged — raw
  in-degree conflating "foundational" with "generic and overused" — is now
  measurable rather than suspected: on the 112-note typed subset the two
  rankings overlap on only 3 of the top 10 (#65's corrected measurement;
  five of the raw top 10 have zero transitive dependants), and every note the raw count
  over-ranks (`HTTP` 29 backlinks/0 requires, `TCP-IP` 20/0, `Linux
  Directory Hierarchy` 28/0) is either a hub or a leaf nothing depends on.
  PageRank, named in #37 as the fix, is no longer the first choice: it
  re-weights an untyped graph, whereas `requires` is a *declared*
  prerequisite. The ranking itself exists (`foundational()`, which already
  returns its own `Coverage`); what's undecided is whether
  `most_important()` should switch, given it needs an untyped fallback for
  the 94% of notes still untyped.
- [ ] **Relation-aware traversal in `related()`.** `requires`, `kind-of`,
  `generalizes`, `assumes`, `supersedes` are transitive; `part-of`,
  `contrasts-with`, `causes` are not (Winston et al. 1987 for the
  `part-of` case). `RelationGraph.closure()` already enforces this
  (`TRANSITIVE` in `relations.py`); `related()` itself is still
  relation-blind, so the open work is deciding how a tool-facing
  `related_notes` should blend typed edges with the untyped 94%, not
  writing the traversal.
- [ ] **Discount `moc`/`hub` out-links when scoring importance.** An index
  note's links are a table of contents, not dependencies. Cheap, and it
  fixes most of the hub inflation on its own — independent of whether the
  `requires` ranking lands. Implemented as
  `RelationGraph.discounted_backlinks()`; open question is whether
  `most_important()` should adopt it, given it only knows `type:` for 6%
  of notes.
- [ ] **Study order from the syllabi** (`decisions.md` #72; replaces
  "Topological study order from `requires`", whose `study_order()` was
  deleted). The vault's syllabus builder writes each subject's topics in
  the order an authority teaches them, and `SyllabusIndex.placements()`
  already says where a note sits ("networking, topic 62 of 171"). Still
  unconsumed: the session planner doesn't use that position, for example
  to avoid introducing a concept before the earlier topics of its
  syllabus. That is the open change, and it is a pedagogy decision: check
  `pedagogy.md` first (it favours interleaving over blocked practice, which
  a strict topic-by-topic order could work against), and
  decide what to do for a note in two syllabi and for the ~40% of notes no
  syllabus names. Waits on the vault's `vault-health` branch merging,
  since `main` has no syllabi yet.
- [ ] **Question shape from relation type.** `contrasts-with` →
  discrimination, `often-confused-with` → deliberate trap, `solves` → "why
  does this exist" (answer already in the property), `assumes` → boundary
  question. Check against `pedagogy.md` before building — this is a new
  learning mechanism, not a retrieval change.
- [ ] **Skip `type: reference` and `status: stub` notes as session
  anchors.** Reference notes (charts, tables) generate the wrong question
  shape by construction; stubs are too thin to build on. Both are already
  machine-detectable.

- [x] ~~**Flip `infer_domain` to tree-first**~~ — done, `decisions.md`
  #71. The vault's evaluator now aligns a leaf's `domain:` with its home
  map when the home is right (vault commit `efdbf99`); whether to remove
  leaf `domain:` values altogether is still the vault's call (#70).

## Parked on purpose

### Drills, or a connection with Anki (`decisions.md` #92)

A quick practice run over due items only (no topic plan, graded per
item), from the phone. Left out of #92 on purpose: the user would rather
consider connecting items to Anki, later. Comes back once items exist.

### Anki as a source of what the learner knows (discussion, 2026-12-24)

Not a design yet. The user studies Japanese vocabulary, grammar and
reading/listening sentences in Anki, with months of history, and wants
this system to *read* it (never to re-study the same cards here): known
words (mature cards), words being forgotten (lapses, leeches, low
recall), grammar points, so the tutor can build sentences from known
words plus one weak target (about 98% known words for comfortable
reading, Hu & Nation 2000), keep speaking practice to vocabulary the
learner can follow, and notice words Anki says they recognise but they
can't produce (#93). Shape discussed: read-only, from a copy of
`collection.anki2` (full review log, replayable through this repo's
FSRS) or AnkiConnect (live, Anki must be open); the backend returns a
summary and a word check (the agent sends a sentence's dictionary forms,
the backend says which are unknown or weak), never the whole vocabulary.
Hard parts: a mapping per note type and deck, sentence cards covering
many words, recognition vs use, sync freshness. **Overlaps
Language-Lab's `KNOWN_WORDS.csv` and its planned "Pinned Sentence Miner"
(known-vocabulary lock, one new thing per sentence)**: decide the source
of truth before building (relates to "Language curriculum: two sources of
truth" and #7). **Waiting on the user:** where Anki runs (Anki is not on
this laptop; desktop elsewhere or AnkiDroid?), whether FSRS is on, which
decks matter, and optionally a copy of the collection to inspect before
a design entry.

### Another provider for the text and voice clients (`decisions.md` #83)

The text client (`clients/llm_client.py`, Chat Completions) and the voice
client (`clients/voice/`, Realtime) call OpenAI directly. Moving either
to another provider is code in `clients/` only (#2), never the tools or
the data. Optional, and only if the user wants those clients off OpenAI:
agents already choose their model in the harness. Was Milestone 12.

### Technicity: how technical a note, and an answer, is (`decisions.md` #68 → #75)

**What it was.** A 1-5 scale for technical depth: 1 everyday words, 2
terms named but not explained, 3 working vocabulary and the core
mechanism, 4 precise terms with mechanism and limits, 5 expert depth
(formalisms, edge cases, tradeoffs). Notes were to carry it as
`technicity:` frontmatter; the end-of-session grader scored each of the
learner's answers on the same scale (`response_technicity`), judging
wording only, never correctness, and wrote it to the session log.

**Why it was dropped (2026-12-18).** Nothing owned or used it: no robot
wrote the label and 0 notes carried it, no code read it, and no session
ever recorded the answer grade. And the signal itself was weak: a label
describes how a note is written, not how hard the topic is; one number
flattens notes that move from plain to formal; spoken answers score lower
than typed ones for the same understanding; and an expression-only grade
is the fluency signal `pedagogy.md` warns about.

**The part worth coming back for.** The gap between a note's level and
what the learner can produce: a note at 5 whose concept the learner can
only explain at 2 means they wrote down more than they can generate
(the generation effect in `pedagogy.md`). That gap, not either number
alone, is what would justify reviving it.

**What reviving it would need.**
- **An owner in the vault** (#70: this repo doesn't write there). Best
  fit: the connector, which reads every note in full per subject. Needs a
  `vault-skills` change (it writes relation keys only today), the rubric
  in a vault conventions note, the evaluator spot-checking labels, a
  backfill of subjects already connected, and re-labelling when a note is
  rewritten.
- **A consumer here**, built before the labels pile up: the tutor pitching
  questions at a note's level, or a "note vs. answer" report.
- **A fix for voice**: compare voice answers with voice answers, or let
  the grader credit a formula described in words.
- **Validation** that the grader's 3 vs. 4 follows the rubric on real
  sessions, before anything reads it.
- **The `pedagogy.md` rule**: it never feeds mastery or scheduling unless
  a recall-vs-fluency check like #44's shows it tracks understanding.

The removed code (`parse_technicity()`, `response_technicity`, the prompt
rubric, the log suffix) is in the commit that recorded #75: `git log -S
parse_technicity` finds it.
