# Milestones & Task Tracker

The detailed, session-by-session breakdown of `roadmap.md`'s build order.
`roadmap.md` says *what order*; this doc says *what exactly to do* within
each step, checkbox by checkbox, so a session can start by reading "Where
to resume" below and immediately know the next concrete task — no
re-deriving scope from `vision.md`/`architecture.md` each time.

## How to use this doc

- **This is a living document, not a fixed calendar.** No real dates —
  sessions happen irregularly, and per the project's own scope, tasks will
  change as features get added or principles get reformulated. Edit this
  doc directly when that happens: add, remove, reorder, or rewrite tasks.
  Don't preserve stale tasks for history's sake — `git log` already keeps
  that history.
- **Check off tasks as they're completed** (`- [x]`). Leave a one-line note
  next to anything that turned out differently than planned, so the next
  session isn't surprised.
- **When a change here is actually architectural** (not just re-scoping a
  task, but changing a principle from `architecture.md`/`vision.md`, or a
  provider/schema choice), log it in `decisions.md` too — this doc tracks
  *what to do*, `decisions.md` tracks *why*.
- **Update "Where to resume" at the end of every session**, even a short
  one — that line is what makes the next session able to start cold.

## Where to resume

**End of 2026-12-24: everything deployed; next, real sessions.** Merged
and live on the server: #12, #13, #16 and #17 (decisions #89–#95; schema
v9, 29 tools); the skill ZIP on claude.ai is rebuilt from `b2542d3`. Done
by hand on the server: the user set first priorities (checked with
`list_priorities`); four English patterns have confirmed kinds
("comparative structure errors" → `habit`, "stacked prepositions" →
`fluency`, the a/an and "how … like" patterns confirmed as they were);
the Linux lab's July results went in as 5 graded evidence rows (source
`linux-practice-lab`), so `Input Output Redirection and Pipes`, `Finding
Files with find and locate` and `Archiving and Compressing` are
`learning` and due. The Linux lab is now `pavsmg/cs-hands-on` (#96): the
hands-on workspace, tracking nothing itself; its Inbox became vault
notes (Starship; additions to PS1 and virtual environment, vault commit
`6d7153f`).

**Next:** real sessions before any more building (backlog: "Try #92",
"Try #93"): Linux practice in `~/Projects/cs-hands-on`, a Japanese
speaking practice, a grammar question; then "review what was recorded"
(copy the server's exports, compare with what the user remembers). **Open
with the user:** the Anki connection (backlog, discussion started
2026-12-24: where Anki runs, FSRS on or off, which decks, a copy of the
collection to look at, and the overlap with Language-Lab's
`KNOWN_WORDS.csv`). **Housekeeping the user does:** remove Claude Code's
local `learning-os` stdio connection (it writes to the laptop's old
database; the claude.ai connector already reaches the server) and rotate
`MCP_TOKEN` (printed by mistake in a session transcript on 2026-12-24).
Three merged branches remain on GitHub (`remote-mcp`,
`explanation-limit`, `search-accents`). Server updates: in `deploy/`,
`git pull && sudo docker compose up -d --build`.

**Pattern kinds confirmed by the learner, 2026-12-24 (decisions.md #95),
branch `cv-recall`.** Patterns have `kind_confirmed` (schema v9); the
skill asks the learner about guessed kinds at the end of a session and no
longer records self-corrections as slips. Deployed; the two English
patterns were corrected on the server per the user's answers.

**CV strengths must still be remembered, 2026-12-24 (decisions.md #94),
branch `cv-recall`.** `get_cv_strengths` requires predicted recall today
≥ 0.7 besides understanding ≥ 0.7, and no longer requires a past mistake;
job fit lists faded concepts as "known, needs a refresh".

**Deployed, 2026-12-24.** #12 (patterns on FSRS), #13 (concepts on
FSRS, #91) and #16 (topic life cycle #92 and language practice #93; #14
and #15 had merged into their stack bases, so #16 brought them to master)
are merged. The user deployed master on the server (schema v8, 29 tools)
and uploaded the rebuilt skill ZIP on claude.ai. Nothing new is built.
**Next:** real sessions, before any more building (backlog: "Try #92" and
"Try #93"): set first priorities (likely VIM, linux, maybe Japanese;
`set_priority`, check with `list_priorities`); one Japanese speaking
practice (does it load due patterns, steer towards them, correct as it
goes, and does Claude's voice mode call tools at all?); one grammar
question (recorded as a topic, words offered as recognition items). Then
review what was recorded on the server. Server updates: in `deploy/`,
`git pull && sudo docker compose up -d --build`.

**Language practice built, 2026-12-24 (decisions.md #93), branch
`language-modes` (stacked on `topic-lifecycle`).** Two modes in the skill
(rule 17): speaking (correct as it happens, steer towards due patterns,
collect missing words) and grammar dissection (grammar points as topics,
words as items with a direction, a closing production prompt). Schema v8:
items have `direction` and `context`; `record_question(forgotten=true)`
counts "remind me…" as a failed recall; `chinese` is a language. `uv run
pytest`: 474 passed, 1 skipped. **Next:** still waiting on the user:
deploy #12, then the PRs for `concepts-fsrs`, `topic-lifecycle` and
`language-modes` in that order; rebuild the skill ZIP; real sessions
(backlog).

**Topic life cycle step 4, 2026-12-20 (decisions.md #92), same branch
`topic-lifecycle`: all four steps built.** The Study Desk is a source:
drafts in `Study Desk/` and unticked study-log items are topics with
origin `study-desk`, new until tested, queued after asked-about topics
(drafts first, oldest first). `uv run pytest`: 465 passed, 1 skipped.
**Next:** the user deploys #12 when the server is reachable; push and PR
`concepts-fsrs`, then `topic-lifecycle`; rebuild the skill ZIP; then real
sessions to check the whole life cycle (backlog).

**Topic life cycle step 3, 2026-12-20 (decisions.md #92), same branch
`topic-lifecycle`.** Priorities: tiers on vault domains, maps or single
topics (`set_priority`), per-session limits (`set_session_limits`, 2 new
topics and 5 new items), `list_priorities`, and `study_queue` (due
topics, new asked-about topics, due items, priority first, off-interest
suggestions). The planner follows priorities in automatic mode and caps
new concepts per plan. Schema v7, 29 tools. `uv run pytest`: 457 passed,
1 skipped. **Next:** step 4 (Study Desk as a source), and the pushes/PRs
waiting on the user.

**Topic life cycle step 2, 2026-12-20 (decisions.md #92), same branch
`topic-lifecycle`.** Items: exact facts under a topic (cue → answer),
each with its own FSRS card; tables `items` and `item_reviews` (schema
v6); tools `add_item` (only after the learner's yes, refuses
near-duplicates), `review_item`, `list_items` (25 tools); skill rule 16.
`uv run pytest`: 439 passed, 1 skipped. **Next:** step 3 (fields and
tiers, the priorities tool, the queue and per-session limits), and the
pushes/PRs waiting on the user.

**Topic life cycle step 1, 2026-12-20 (decisions.md #92), branch
`topic-lifecycle` (on top of `concepts-fsrs`; nothing pushed).** Each
topic has a stage (new / learning / review / relearning, from its FSRS
history) and origins (vault, asked). New: the `questions` table (schema
v5), tools `record_question`, `get_topic`, `list_topics` (22 tools), a
stage per concept in the session plan and the profile, skill rules 13–15
and the skill's trigger on "what is X?" questions. `uv run pytest`: 422
passed, 1 skipped. **Next:** when the server is reachable, deploy #12;
push and PR `concepts-fsrs`, then this branch; then #92 step 2 (items).

**Concepts on FSRS, 2026-12-20 (decisions.md #91), branch
`concepts-fsrs` (on top of `pattern-recurrence`, not yet pushed).** The
concept scheduler's hand-picked growth rates and 30-day cap (#44) are
gone: concepts replay their mistakes and graded evidence through FSRS
(`mistakes/memory.py`, shared with patterns), outcomes mapped Again /
Hard / Good / Easy, grades under 0.5 certainty counted as Hard. The
profile gains `stability_days`, `recall_now` and `next_review`.
`uv run pytest`: 406 passed, 1 skipped. **Next:** PR after `pattern-recurrence` merges
(rebase onto master). The "questions reveal gaps" idea grew into a
design, `decisions.md` #92 (Proposed, branch `topic-lifecycle`): fields
(vault domains and maps, with priority tiers), topics with a stage (new /
learning / review / relearning) and an origin (vault / asked /
study-desk), and items (exact facts, own FSRS card, created after asking).
**Next:** merge PR #12, then `concepts-fsrs`, then build #92 step 1.

**Pattern memory model, 2026-12-20 (decisions.md #90), same branch
`pattern-recurrence`.** The user rejected "resolved after 2 clean
sessions" as arbitrary; after researching it, a pattern's status now
comes from FSRS (`fsrs` library, default parameters) over its slips and
deliberate clean checks: new table `pattern_checks` (schema v4), new tool
`check_pattern` (19 tools), `list_patterns` returns stability, next check,
`due` and `needs_new_approach`, `update_pattern` lost `status`. Skill
(SKILL.md, rule 12), `pedagogy.md` (the research), `tools.md` and
`domain-model.md` updated. `uv run pytest`: 397 passed, 1 skipped.
**Next:** push and PR (with #89), deploy on the server (`git checkout
master && git pull && sudo docker compose up -d --build` after merge;
the live database migrates to v4 by itself), rebuild the skill ZIP for
claude.ai, then a session to see whether real checks get recorded. After
that, the user wants concepts moved onto FSRS in a separate PR
(backlog).

**Pattern recurrence, 2026-12-20 (decisions.md #89), branch
`pattern-recurrence`.** The home-server deployment (PR #11) is merged and
in use from claude.ai; `mistakes.db` lives on the server now (the laptop
keeps `data/mistakes.db.moved-to-server` as a backup). Changed here: a new
occurrence sends a *watching* pattern back to active, not only a resolved
one; imports keep their file's status. Also untracked
`backend/data/mistakes.db-shm`, a SQLite temp file committed by mistake,
and ignored `*.db-shm`. `uv run pytest`: 378 passed, 1 skipped. **Next:**
deploy it (`git pull && sudo docker compose up -d --build` on the
server), a session from the phone.

**Home-server deployment, 2026-12-19 (decisions.md #88), branch
`docker-deploy`.** Deployed and reached from claude.ai: the first session
there found that `record_pattern` and `update_pattern` always failed
(their `name` parameter collided with `call_tool`'s own `name`, over MCP
and the text client alike); `call_tool`'s `name` is now positional-only,
with tests through the MCP protocol. 375 passed, 1 skipped. `deploy/` has the Dockerfile (tests run in the build),
a Compose project with three locked-down containers (Tailscale Funnel,
the MCP server with no internet, vault sync with the only GitHub key) and
`docs/deploy.md` with the steps. Also: the vault caches now follow the
vault's git commit, so a long-running server sees pulled notes. `uv run
pytest`: 373 passed, 1 skipped. Not yet run: the images were never built
here (Docker needs sudo on the laptop). **Next:** the user runs
`docs/deploy.md` on the server (Docker CE is already there, for Immich:
don't install Docker), then a session from the phone.

**Remote MCP, 2026-12-19 (decisions.md #87), branch `remote-mcp`.**
`learning-os-mcp --http` serves the 18 tools over streamable HTTP behind a
required token (bearer header or `/<token>/mcp`), stateless, on
`127.0.0.1:8765` by default, with the DNS-rebinding check widened to
`MCP_PUBLIC_HOSTS`. Tested offline and live on a local port. `uv run
pytest`: 366 passed, 1 skipped. **Next** (deployment, not code): on the
user's home server, install uv, clone this repo and the vault
(`pavsmg/Knowledge`, pulled on a schedule), move `mistakes.db` there once
with a backup, run the HTTP server as a systemd service, open an HTTPS
tunnel, then add the claude.ai custom connector, upload the tutor skill,
and point the laptop's Claude Code at the same server.

**First real agent session, then the explanation limit, 2026-12-19
(decisions.md #85), branch `explanation-limit`.** The first real agent
session (Claude Code, linux, redirections) ran the whole loop: plan,
`list_patterns`, quiz, two mistakes saved in-turn (one linked to the
redirection pattern), grades, `finish_session`; the transcript showed the
tutoring rules followed. Fixed here: explanations were cut silently at
280 characters mid-word; now 400, stated in the tool schema, cut at a
word boundary as a backstop. Also fixed on this branch (#86): search
now rewards notes matching more of the query, so "redirections in Linux"
anchors on the redirection note (31/32 test queries, was 29); and
`save_mistake(session_id=)` puts the session on the pattern occurrence.
Considered and kept as is (user, 2026-12-19): the
tutor announcing a pattern check ("this tests something you've slipped on
before") stays; rule 12 is unchanged. `uv run pytest`: 352 passed, 1
skipped.

**Search accents, 2026-12-18 (decisions.md #84), branch
`search-accents`.** `search_notes` folds accents instead of splitting on
them ("dirección" no longer returns *N-grams*). Embedding search was
scoped and dropped for now; its facts are in the backlog entry. `uv run
pytest`: 346 passed, 1 skipped. **Next**: the first real agent session.

**Milestone 12 superseded, 2026-12-18 (decisions.md #83), on `master`,
docs only.** The model is the harness's choice; the backend calls none
(#76), so the milestone's question holds by construction. Another
provider for the text and voice clients is parked in `backlog.md`.
**Next**: the first real agent session.

**Search plurals, 2026-12-18 (decisions.md #82), branch
`search-plurals`.** `search_notes` now treats a plural as its singular
(`_singular` in `retrieval/index.py`, applied to notes and queries):
"python module" finds *Python Modules*. Measured on the real vault: 9 of
22 queries got a better first result, none worse. Embedding search
written up in `docs/backlog.md` with its open questions (#76). `uv run
pytest`: 342 passed, 1 skipped. **Next**: the first real agent session.

**Error patterns, 2026-12-18 (decisions.md #81), branch
`error-patterns`.** Recurring slips now have their own record next to
mistakes: tables `patterns` and `pattern_occurrences` (schema v3), tools
`list_patterns`, `record_pattern`, `update_pattern` (18 tools now),
`save_mistake(pattern=)` linking a mistake to a pattern, a patterns export,
tutoring rule 12 and "Error patterns" in `SKILL.md`. The labs'
`MISTAKES.md` files were imported into the live store (6 english, 8
linux, 3 python, kinds empty) and the 8 old English fake-concept rows
deleted. `uv run pytest`: 338 passed, 1 skipped. **Next**: the first real
agent session, now also checking that patterns get listed, recorded and
moved (`list_patterns`).

**Files and tools, 2026-12-18 (decisions.md #80), branch
`skill-files-and-tools`.** Skill-only change: agents may read the vault's
files for content and as a fallback search, but every recorded concept is
a title the backend returned and the domain is the plan's; misses the
files reveal are reported to the user. `SKILL.md` gains "Finding notes";
`tutoring.md` rules 3, 5 and 10 updated. No code changes; `uv run
pytest`: 323 passed, 1 skipped. **Next** is unchanged: the first real agent
session.

**Agent setup, 2026-12-18, branch `agent-setup`.** Claude Code is
connected: `scripts/setup-agent.sh` registered the `learning-os` MCP
server at user scope (`claude mcp list`: ✔ Connected) and linked the tutor
skill into `~/.claude/skills/`. Checked over the real stdio protocol:
15 tools listed, `search_notes("TCP")` finds the vault's TCP note,
`recommend_review` answers "Turkish alphabet". Fixed on the way:
`finish_session` without a caller log (any agent) now writes the grades
and rationales to `logs/<session_id>.log`. `uv run pytest`: 323 passed, 1
skipped. Then extended to every harness (user decision: skills and MCP
server must not depend on the harness): the script also sets up OpenCode
(`opencode mcp add --global`; skill in `~/.config/opencode/skills/`) and
Hermes (entry under `mcp_servers` in `~/.hermes/config.yaml`; skill in
`~/.hermes/skills/`), done on this machine. Not verified live: OpenCode's
running `opencode serve` predates the change (restart it, then `opencode
mcp list`), and the Hermes launcher is broken (`~/.hermes/hermes-agent` is
missing) until Hermes is reinstalled. `AGENTS.md` is now the only
instruction file; `CLAUDE.md` just imports it (`@AGENTS.md`), since
OpenCode and Hermes read `AGENTS.md` first. **Next:** the first real agent
session, in a fresh Claude Code session: study one topic, then check `get_recent_mistakes`,
`uv run learning-os-observations list --session <id>` and
`recommend_review`.

**Agent-first, 2026-12-18 (decisions.md #76–#79), branch `agent-first`
(stacked on `study-next-naming`), rebased onto `master` after
`drop-technicity` merged, not pushed.** Technicity stays dropped (#75):
the tutor skill's rubric has no technicity score, and `GRADER_VERSION`
is `session_grading/v4`. The user's decisions:
the agent is the bridge between the model and this repo; the backend
never calls a model; voice is one client among several; the tutoring
rules are an agent skill; broken tools go. Scoped commits:
- #79: `get_learning_statistics` and `retrieve_vocabulary` (stubs that
  only raised) removed.
- #77: `conversation/` and `realtime/` moved to `learning_os/clients/`
  (`chat.py`, `voice/`), with `llm_client`, `debug_output`,
  `serialization`; entry points keep their names.
- #76: `finish_session(session_id, grades)` records the tutor's grades;
  without grades the session closes ungraded (ledger: `pending` with
  `finished_at`). The grading model call and backfill moved to
  `clients/`. Career tools became `get_cv_strengths` (data only);
  `learning-os-career` removed. 15 tools now.
- #78: `skills/learning-os-tutor/` (SKILL.md + tutoring, grading, career
  references) is the only copy of the rules; the clients build their
  prompts from it. `tests/test_agent_boundary.py` fails if a backend
  module imports a client or a model SDK.
- Docs: architecture.md has the role map (Reader / Advisor / Recorder /
  tutor skill / clients) as a diagram; README, AGENTS.md, CLAUDE.md,
  tools.md, mcp.md, roadmap.md, vision.md updated.

`uv run pytest`: 322 passed, 1 skipped. **Not yet done:** no real agent
session has run through MCP with the skill (the first real test: connect
Claude Code per README, study a topic, check `finish_session` recorded
grades). The chat and voice prompts now come from the skill, with lightly
reworded rules: worth one real session each. Open questions: #64's
mistake persistence is now the voice client's job; Milestone 12 (a second
provider) now only concerns the clients (later superseded, #83). The parked
`language-curriculum-from-vault` branch (#74) will conflict with this one
in `sessions/service.py` and the docs when either merges.

**"Two kinds of what to study next", 2026-12-18, branch
`study-next-naming`, not pushed.** Names recorded in `architecture.md`:
the robots list **notes to write** (vault PR #7, merged); this repo says
**due for review** and **not practised yet**. Backlog item ticked.

**Technicity dropped, 2026-12-18 (decisions.md #75), branch
`drop-technicity`, merged into local `master` 2026-12-18, not yet
pushed.** Robot overlap
plan, Priority 3, first user decision: `technicity:` is dropped on notes
and on answers rather than given to a robot (no note carried it, no code
read it, no session ever recorded the answer grade). Removed
`parse_technicity()`, `ConceptGrade.response_technicity`, its grading-
prompt paragraph and the log suffix; `GRADER_VERSION` →
`session_grading/v3`. The idea, why it went and what reviving it would
take are in `backlog.md` → "Parked on purpose". `uv run pytest`: 321
passed, 1 skipped (5 technicity tests removed). #74 (language curriculum)
is still only on `language-curriculum-from-vault`, so `master` has a gap
at #74 until that merges; expect small conflicts in `backlog.md` and
`milestones.md` between the two branches. **Next:** the user pushes / opens
PRs for both branches; vault-side and optional, drop `"technicity"` from
`vault.toml`'s `non_relation_keys` in a `vault-skills` PR. Then the last
Priority 3 item ("Two kinds of what to study next").

**Robot overlap plan, Priority 2 done, 2026-12-17 (decisions.md #71–#73),
merged into `master` as PR #2 (PR #1, `robot-overlap-p1`, merged
before it), both 2026-12-17.** Three scoped commits:
- **#71: `infer_domain` is tree-first** (tree domain → own `domain:` →
  title/tag/folder → `general`). The user chose to flip without waiting
  for `domain_drift` ≈ 0 (still 52 on `vault-health`): the app has had no
  real use yet, and the robots keep fixing the tree. Measured first on
  exports of the vault branches and a read-only copy of `mistakes.db`: 0
  history keys cut off on `vault-health`, 1 on `main` (`Gradient
  descent`, 1 mistake, `math-foundations` → `classical-ml`), accepted.
- **#72: study order is read from the vault's syllabi**
  (`retrieval/syllabi.py`, `placements(note)` / `order(node)`), no
  consumer yet. `learning-os-graph order`, `study_order()` and
  `has_cycle()` deleted. The syllabi exist only on the vault's
  `vault-health` branch; the vault checkout (what the app reads) is on
  `main`, so the reader finds none there and its real-vault test skips.
- **#73: `learning-os-graph coverage` deleted;** `rank` is the only
  command left. `RelationGraph.coverage()` stays. The vault is now 70%
  typed (1,439 of 2,067), not the 6% older entries quote.
`uv run pytest`: 326 passed, 1 skipped. The vault commit
that relaxes the evaluator's "never edit a leaf `domain:`" rule (made at
the user's request) is pushed to the vault's `main` as `efdbf99`
(rebased; it was `b738b5c` locally). **Next:** vault-side, the user's:
merge the vault's `vault-health` into its `main` (until then the
syllabus reader finds nothing), and 5 syllabus matches point at missing
notes (the robots' to fix). Then Priority 3 in `backlog.md`
(user decisions), or the planner consuming syllabus order ("Study order
from the syllabi", a pedagogy decision).

**Robot overlap plan, Priority 1 done, 2026-12-17 (decisions.md #70),
branch `robot-overlap-p1`, not pushed, no PR.** The vault's scheduled
robots (its `ROBOTS.md`) own its structure; this repo only reads it.
`vault-tree-domains` (#69) was fast-forwarded into local `master` (not
pushed) and `robot-overlap-p1` branched from it. Deleted outright (user
choice, not retirement stubs): the domain classifier
(`classification/`, `learning-os-classify-domains`, `embed_texts`, the
embedding-model setting), `learning-os-graph check` with
`vocabulary_violations()`, and `learning-os-graph duplicates` with
`find_collisions()`. `load_vault` had no real collision guard (last file
walked silently won), so one was built: it logs a shared title and keeps
the smaller path. Docs updated: `CLAUDE.md`, `AGENTS.md`, `README.md`,
`architecture.md`, `retrieval.md`, `technologies.md`, `backlog.md`
(Priority 1 ticked, the two classifier ideas closed). `uv run pytest`: 320
passed. **Next:** the user decides whether to push `master` and
`robot-overlap-p1` / open a PR, and how to hand #67's `Linux.md`
`also-known-as: "[[Linux Kernel]]"` question to the vault robots (this repo
doesn't edit the vault). Priority 2 followed (#71–#73, above).

**Vault tree decides domains, 2026-12-04 (decisions.md #69), branch
`vault-tree-domains`, merged into local `master` 2026-12-17.** The project now reads the vault's
`vault.toml` (relation vocabulary, `retrieval/vault_rules.py`) and its
generated `maps.json` (inherited domains, `retrieval/tree.py`) instead of
keeping copies. `infer_domain` gained a tree step after the note's own
`domain:`: 70 notes change domain, none with their own. The classifier is
report-only; `--apply` exits 2 (#70 later deleted it). `uv run pytest`:
339 passed. Later: tree-first once the vault's `domain_drift` ≈ 0
(`backlog.md`, Priority 2).

**Record-only response technicity, 2026-09-25 (decisions.md #68).**
User asked for a `technicity:` 1-5 frontmatter label on vault notes plus
grading response technicity on the same scale each session. Built the
record-only slice: `parse_technicity()` in `retrieval/loader.py` (1-5 or
`None`, never defaulted), `response_technicity` on `ConceptGrade` judged
for expression depth only, written to the session log
(`GRADE: X -> correct [technicity 4/5] (...)`), deliberately not an
`Evidence` column — no migration, no mastery/scheduling read, planner
untouched per user choice. `GRADER_VERSION` bumped to `session_grading/v2`.
*Dropped 2026-12-18 by #75 (all of it, `GRADER_VERSION` now v3); the idea
is parked in `backlog.md`.*
`uv run pytest`: 327 passed (321 before, 6 new). Still open: vault
authoring (no note carries the key yet) and live validation of the
grader's 1-5 judgments against a real session.

**Typed-relation bulk pass + duplicate cleanup, 2026-09-12 (decisions.md
#67).** Seven parallel agents typed **473 of 477** assigned notes across
networking, Linux/OS, AI and cybersecurity — coverage went from 169/1,879
(9%) to **680/1,880 (36%)**, clearing the 30% target the user set. Zero
dangling relations and zero invented relation names across ~650 edges;
the one body-prose edit found was a concurrent *other* session's work,
not an agent's, and was restored. The agents' cross-slice
backlog has since been applied: **21 asymmetric pairs closed** (all but
`router`/`switch`, held because `switch` is a `#transconcept` note whose
router contrast is true of only one of its three senses) and **33 of 37
`CANDIDATE:` edges written**. Three candidates were rejected on the spec's
own bar — the evidence sat in the *other* note, not the source
(`ANN kind-of Machine Learning`, `Optimizer requires Loss`) or the claim
failed scrutiny (`Data augmentation kind-of data balancing`, which is
"listed beside" not "is a kind of"). `VPN` was switched from
`requires: [[Tunneling]]` to `kind-of`, since its own first line says "a
VPN is tunneling applied to…" and the decision list puts `kind-of` first.

Applying those also surfaced the real gap in the agent partitioning:
slices were built from notes carrying `domain:`, but **979 of 1,878 notes
have no `domain:` at all**, so over half the vault was never in reach. The
untyped notes the reciprocals landed on (`Thread`, `switch`, `cron`,
`firewall`, `MBR`…) were all in that blind spot.

The pass doubled as a duplicate detector. One find was a real bug:
`validation data` existed as two files, and `load_vault` keys by lowercased
title, so one silently overwrote the other. Fixed, plus six merges, plus a
new `uv run learning-os-graph duplicates` check so it cannot recur. `uv run
pytest`: 321 passed. Vault now: zero exact and zero punctuation-tier
collisions. **Still open for the vault author:** `Linux.md`'s
`also-known-as: "[[Linux Kernel]]"` asserts the OS and the kernel are one
thing — a content call, see #67.

**Documentation accuracy pass, 2026-09-12 (no code changed).** Swept every
doc against the actual source. Fixed: `retrieval.md` claimed no retrieval
technology had been chosen (it's BM25, #12/#36); `mcp.md` was still written
as a future proposal though Milestone 11 shipped it; `learning-engine.md`
said automatic session planning was unimplemented and `create_session`
required a topic (both false since Milestone 6); `tools.md` didn't say that
only 7 of the 18 registered tools reach the tutor, or that
`get_learning_statistics` is a stub that raises over MCP;
`architecture.md`'s module list didn't map to the real packages;
`README.md` implied the tools were served over HTTP and listed 5 of 11
commands; `CLAUDE.md`/`roadmap.md` called Milestone 12 "next" rather than
blocked, and cited #22 without #64 superseding it. Also added the #66
entry below, which the previous session never recorded here. Current suite:
`uv run pytest` 311 passed (the per-session counts in older entries below
are the counts at the time, left as written).

**Schema migration gated, hot paths indexed, 2026-09-11 (decisions.md
#66).** Review of #63's database work found two real defects.
`_migrate()` ran on every connection — 2.12 ms per read, and because
`PRAGMA user_version = N` writes the file header, every *read* needed write
access, partly defeating #63's WAL mode. And the hot query shapes were full
scans: #63's UNIQUE index leads with `session_id`, so scoring's
`(domain, concept)` lookups couldn't use it. Fixed by comparing
`user_version` before migrating (`SCHEMA_VERSION` bumped to 2, now actually
compared rather than stamped) and adding four `COLLATE NOCASE` lookup
indexes. Reads 2.12 → 1.52 ms, read-only connections work, all four real
query shapes use an index. Deliberately left alone: the JSON export rewrite
per write, whose own stated revisit-trigger isn't met. `uv run pytest`:
311 passed (7 new).

**Database hardening, 2026-09-12 (decisions.md #63).** The learning
memory is now versioned (`PRAGMA user_version = 1`), atomic, and
human-correctable: one transaction per session's evidence with
`UNIQUE(session_id, domain, concept)` first-write-wins idempotency; a
compact `sessions` ledger (plan metadata only, never transcripts);
append-only `evidence_reviews` with result-only CLI correction
(`uv run learning-os-observations list/review/history`, deliberately
outside the model-facing tool contract); validated ranges
(confidence/quality 0–1, non-empty text); WAL + busy_timeout; atomic
JSON exports; `learning-os-backup` refreshes all three exports.
`uv run pytest`: 277 passed (258 before, 19 new). Verified against a
copy of the live DB (20 mistakes, 38 evidence intact). Found and fixed
while building: session tests without `DB_PATH` wrote 13 junk ledger
rows into the live DB (new conftest autouse fixture isolates them now;
junk rows deleted, no evidence referenced them). Next real session is
the first live exercise of the ledger + atomic write path.

**Project guidance, 2026-09-11.** Added root `AGENTS.md` for coding agents:
current milestone status, mandatory documentation checks, architecture and
pedagogy constraints, data safety, package layout, and `uv` commands. No
product behavior changed.

**Typed-relation reader built and measured, 2026-09-11 (`decisions.md`
#65).** `retrieval/relations.py` plus `uv run learning-os-graph`. Answers
#62's open question with real numbers: restricted to the 112 typed notes,
prerequisite depth and raw backlink counting overlap on only 3 of the top
10, five of the raw top 10 have zero transitive dependants (both hubs
among them), and `requires` is a DAG so a study order is computable.
Measuring also corrected three wrong claims — the vault has 1,828 notes
not ~1,000 (so coverage is 6%, not 11%), the first comparison was rigged
in the typed layer's favour, and `study_order()` was dropping untyped
prerequisites. **Nothing consumes it yet on purpose**: `most_important()`
is untouched and no tool exposes it, so the backlog items land on evidence
from use rather than on a 3/10 overlap over 6% of the vault.

**Voice persistence gap has a path now, 2026-09-11 (`decisions.md` #64).**
#22's `save_mistake`-never-fires gap is no longer open-ended. Put to
OpenAI's API guidance with #22's evidence: the behaviour is plausible but
undocumented, Realtime 2 is explicitly *not* the fix, and forced
`tool_choice` is supported but rejected here (it creates a tool-call turn,
i.e. an interruption in live speech). The decided fix is to persist from
the backend inside the turn — `realtime/loop.py` already has the hook, at
the `record_turn` call on `input_audio_transcription.completed` — with an
idempotent write, using a text model only to extract *what* the mistake
was, never to decide *whether* to store it. **Not yet built**; until it is,
#22's practical consequence still describes production behaviour. #22's
Status now points here rather than reading as unresolved.

**Vault-side change, 2026-09-11 (no backend work yet).** The Obsidian
vault now carries a typed-relation layer — a `type:` on each structured
note plus a closed 25-name relation vocabulary in frontmatter, specified
in the vault's `Knowledge graph relations.md`. 102 notes are typed so far
(~10%), with 163 relation values and a validated, cycle-free `requires`
DAG. This matters here because it addresses the tradeoff `decisions.md`
#37 left open in `most_important()`: measured on the typed subset, raw
backlink ranking and transitive-`requires` ranking overlap on only 4 of
the top 10. `decisions.md` #62 has the full evidence and the honest
limits; `retrieval.md` describes the layer; `backlog.md` has six scoped
consumer ideas under retrieval / knowledge graph. **Nothing is built in
this backend against it yet** — #62 is Proposed, and the next step there
is a reader, not more typing.

**Status: Milestone 11 complete.** Next up: Milestone 12 — additional AI
providers (`roadmap.md` step 12): evaluate at least one alternative
realtime voice provider per the provider-resilience decision
(`decisions.md` #2/#5), confirming a switch doesn't touch
`domain-model.md` data. **Blocked** as of 2026-08-11: no API key for a
second provider yet — pick this up once one is available, rather than
building against a provider that can't be validated with a real key. The backend now has three live consumers of
`tools_interface.TOOLS`: the text loop, the voice loop, and (as of
Milestone 11) an MCP server (`mcp_server/server.py`) exposing all 18
tools generically over stdio to secondary clients like Claude
Desktop/Code — validated end-to-end via a real subprocess against the
real vault and `mistakes.db` (`decisions.md` #24). Language-Lab's real
English mistake data is imported into `mistakes.db` and flows through the
same `recommend_review`/Career-coaching machinery as every other domain
(`decisions.md` #23); `retrieve_vocabulary` stays an honest stub (no
source data exists) — and, as of Milestone 11, is exposed as such over
MCP too (a stub call surfaces a real MCP error, not a faked success).
Carried-forward known gaps, not bugs: voice sessions still can't persist
mistakes (`save_mistake` doesn't reliably fire over the Realtime API —
`decisions.md` #22); cross-domain interleaving isn't implemented in the
session planner; `MistakeEntry.corrected` never flips to `True`;
registering the server with Claude Desktop/Code itself is left for the
user to try whenever convenient (config snippet below), not blocking
since the protocol layer is already validated for real. (The
`_infer_domain` gap previously noted here — a vault-triggered session not
detecting a specific language, so new mistakes wouldn't auto-join the
language-import bucket — was fixed 2026-08-12, `decisions.md` #31.) See
`decisions.md` #9–31 for the choices made so far, plus #32–42 from the
2026-08-13 session (BM25 search, spaced repetition, vault centrality,
pedagogy rule refinements including #41's anchor-concept grounding fix,
and #42's full-detail `--debug` tool-call rendering, which is how #41 was
found — see `backlog.md` for what's still pending real-session
validation).

**2026-08-15 session — #43–46.** #45 (built): `estimate_mastery` returns
`null` for a concept with no recorded history instead of the old `1.0`
default, which read as "fully understood" to any caller that didn't also
check `mistake_count`. #46 (built): #10's backups and git-tracked JSON
export finally exist — `learning-os-backup`, plus an automatic refresh on
every write. #43 and #44 are **proposed, not built**: #43 scopes
difficulty/duration from real evidence (and found that neither field has
any reader today), #44 proposes the larger shift to a two-sided evidence
store with an honest Anki comparison, staged behind real session volume.

**Gaps found in the 2026-08-15 audit, none of them built yet**, roughly by
severity: sessions live only in an in-memory dict, so turns and summaries
vanish when the process exits (the text loop's missing transcript, the
other half of this gap, was fixed 2026-08-15 by #47 — both loops now write
`logs/<session_id>.log`); the Language-Lab importer dedupes by concept, so it imports each pattern
once and never picks up later status/`seen_count` changes; `severity` is
written on every row and read by no calculation; `confidence` drives the
entire understanding metric while being defined nowhere the model can see
it (#45 documents both); `get_learning_statistics` is still a
`NotImplementedError` stub; the FastAPI app exposes only `/` and
`/health`, so none of the 18 tools are reachable over HTTP.

**2026-08-16 session — #49–53, closing the `_infer_domain`-falls-to-
`general` gap for real.** Found live: `_infer_domain` (renamed
`infer_domain`, now public) had no signal at all for `TCP.md` — no
frontmatter, no tag, no folder — so it fell to `"general"`, which then
competed as a real domain inside `recommend_domain()`'s automatic-mode
rotation. Fixed in four phases, all built, none skipped: #49 (folder
fallback — verified to change **zero** real notes today, since every
folder-organized note in the vault was already tagged; a safety net for
future notes, not a fix for `TCP.md` itself); #50 (`"general"`
deprioritized in `recommend_domain()` — only wins when it's the *only*
domain with tracked activity, verified against a copy of the real
`mistakes.db`); #51 (new `classification/` module + `uv run
learning-os-classify-domains`, an embeddings classifier matching
unlabeled notes against domains already in real use — the first place
this project writes to the vault instead of only reading it, an explicit
user choice against my own recommendation of a backend-owned cache; a
real quality bug was caught and fixed *before* touching any file, where
the naive first pass turned an organizational meta-tag [`transconcept`]
into a fake "domain"); #52 (a clustering pass over the 741 remaining
unlabeled notes surfaced 8 real, previously-untracked topics —
`networking`, `linux`, `javascript`, `algorithms`, `databases`,
`computer-architecture`, `data-structures`, `bash-scripting` — seeded
with the user's approval, which is what actually closed the motivating
case: `TCP.md` now reads `domain: networking`, confirmed by reading the
file directly); #53 (neighbor-vote inference via `related_notes`,
`--method neighbor-vote` on the same CLI — `min_votes` tuned against real
data after the naive threshold let two real mislabels through). Real
vault effect across the session: unlabeled-note count dropped from 790 to
575. `uv run pytest` passes 197 tests. Deferred, not decided: whether a
note can carry more than one domain (`backlog.md`) — a real schema change
(`MistakeEntry`/`SessionPlan`/`recommend_domain` are single-`str`
throughout today), not yet needed since no real note found so far
genuinely needed two.

**Same 2026-08-16 session, continued — #54–55, two more real passes over
the domain-tagging gap.** #54: lowered neighbor-vote's `min_votes` from 3
to 2 for one manually-reviewed run rather than as a new default — 107
candidates, read the actual note content (not titles) for every
structurally risky one, found 18 real errors (~17%, mostly the
"contrasted-with-not-part-of" pattern #53 already knew about, plus a
naming-scope issue where `agents-llm` pulls in general Python-tooling
notes), applied the other 89. `DEFAULT_MIN_VOTES` stays 3.
#55: of the notes still unlabeled, 164 have real graph neighbors but none
of *those* carry a domain either (the original `TCP` shape) — re-ran #52's
clustering scoped to just that set. 17 real clusters found; each one's
actual titles (not a guessed name) were shown to the user for a per-
cluster decision, not auto-approved by size. Result: 4 new domains
(`python`, `frontend`, `software-engineering`, `personal-development` —
the first non-technical domain in the system) and two folds into existing
domains (`computer-architecture`, `linux`), 42 notes applied; one 4-note
cluster too ambiguous to name was left alone rather than guessed at.
Vault-wide domain coverage: 985/1560 (63.1%) before #54 → 1074/1560
(68.8%) after #54 → **1116/1560 (71.5%)** after #55, i.e. 444 notes still
unlabeled. `uv run pytest`: 197 passed throughout, no code changes in
#54/#55 (pure data curation). Open,
flagged not fixed: `agents-llm`/`linux`'s scope reads broader than their
names suggest (`backlog.md`); multiple-domains-per-note still deferred.
**Vault-repo housekeeping note for next session:** the vault
(`~/Documents/Obsidian-Digital-Brain`, a separate git repo) had ~350
uncommitted files by the end of this session — some mine (`domain:`
frontmatter, committed in two clean batches: 271 then 42, both verified
to contain *only* a frontmatter addition), most the user's own concurrent
note-writing (new notes, vault `CLAUDE.md` edits, ~40 notes where my
`domain:` write landed in the same file as the user's own content edits).
Left the non-mine ~82 for the user's own review/commit rather than
bundling it — if a future session is asked to commit "the vault," don't
assume everything uncommitted there is this project's doing.

**Same 2026-08-16 session, continued again — #56, rescoping `linux` and
`agents-llm`.** Closed the `backlog.md` open item from #53/#54: queried
live domain membership and confirmed both domains were each two or three
distinct topics glued together by #52's clustering, not one coherent
subject. Two follow-up questions to the user resolved the scope calls
that weren't obvious from the data alone (fold the ~7 other-OS-family
notes into the new domain rather than leave them under `linux`; split the
8-note knowledge-representation cluster into its own new domain rather
than leave it under `agents-llm`). Result: `linux` 81 → 53 (−28 to new
`operating-systems`), `agents-llm` 36 → 18 (−8 to new
`knowledge-representation`, −10 into existing `python`, 5 → 15). This was
a *reassignment* of already-set `domain:` values, not a fill-in, so it
bypassed `apply_classifications` (which skips already-labeled notes) via
a small one-off script that asserted the expected old value before
overwriting each of the 46 files — verified with a dry run first, then a
post-write `git diff --numstat` confirming exactly one line changed per
file, zero other diff. `uv run pytest`: 197 passed, no code changes (pure
data curation, same as #54/#55). Total notes-with-a-domain unchanged at
1116/1560 (71.5%) — this only moved existing labels. New backlog item
opened (not started): taxonomy-aware classification, prompted by this
rescoping — the embeddings weren't wrong, the flat per-domain-name
classing was. Vault repo: committed as a single clean commit (46 files);
project repo: `decisions.md` #56 + `backlog.md` updated in this pass.

**Same 2026-08-16 session, continued a third time — #43 shipped, real
code this time (everything from #49 through #56 was data curation).**
`target_difficulty`/`expected_duration_minutes` were fixed defaults since
Milestone 4; now `sessions/service.py` classifies each planned concept as
`untracked`/`shaky`/`settled` (split at `SHAKY_SETTLED_THRESHOLD = 0.5`
on `conceptual_understanding`, checked against the real `mistakes.db`'s
10 tracked pairs before picking that number) and aggregates a session's
concepts to `foundational`/`consolidating`/`extending`
(none-tracked/all-shaky → foundational, all-settled → extending, mixed →
consolidating — the likely-common case once a session has more than one
or two concepts). Duration is now per-class minutes (shaky costs more
than settled) instead of a flat `5 × concept_count`, floor unchanged at
15. Wired the half that actually carries value: `build_system_prompt`
gained a `Starting point:` line so the model gets told where to open
from, not just handed a value nothing read (`create_session` computed
`target_difficulty` before this and nothing downstream ever consumed it).
Two new tests files' worth of coverage: 3 tests on the aggregation/
duration split in `test_sessions_service.py`, 3 on the prompt wiring in
new `test_conversation_prompt.py`. `uv run pytest`: 203 passed (197
before). Documented as `decisions.md` #43 (flipped Proposed → Decided);
`backlog.md`'s item closed, its explicit limit flagged in both places:
0.5 and the aggregation rule are checked against today's 10 tracked
pairs, not tuned — worth revisiting once real session volume gives more
than one or two tracked concepts per domain. Explicitly deferred (named
in #43, not started): per-concept evidence annotations in the prompt
itself (e.g. "TCP (3 mistakes tracked)") — flattening a session to one
label loses per-concept nuance; needs a new `SessionPlan` field and a
`domain-model.md` change, a separate decision.

**2026-08-17 session — #44 built, two-sided evidence memory.** Triggered
by reviewing a real physics session and finding the model had called
`save_mistake` on 3 of 8 turns it had explicitly graded correct,
permanently degrading those concepts' understanding scores under the
one-sided store. User explicitly overrode #44's data-volume gate (still
only 20 tracked rows) rather than let more bad data accumulate in a
schema already known to be wrong — sound because the gate's real concern
was fitted-parameter scheduling, which this design never does. Built in
full: additive `evidence` table (`mistakes/store.py`,
`mistakes/models.py`); end-of-session LLM-graded capture pass
(`sessions/grading.py`, hooked into `finish_session`, idempotent,
swallow-to-stderr on failure) replacing the per-turn misuse that caused
the bug; Anki-shaped stability/difficulty scheduler with fixed,
FSRS-doc-verified constants (`mistakes/service.py`); `MAX_REVIEW_INTERVAL_DAYS`
raised 14 → 30 (user-confirmed); `corrected` finally gets meaning.
New `learning-os-backfill-evidence` CLI regraded all 5 real historical
session logs — confirmed for real that Quantum Mechanics and
Electromagnetism (the physics session's exact bug) now grade
`correct_with_application` and their `mistakes` rows flip `corrected=True`;
sampled that grade's rationale in the session log and confirmed it cites
the real rule-11 transfer exchange, not a fluent-sounding definition
(`pedagogy.md`'s required check, actually run). A real bug was found and
fixed mid-build: `end_session` wasn't forwarding its `chat_fn` into the
new grading call, so an unmocked test made real API calls and wrote
fabricated evidence into the live `mistakes.db` before this was caught —
fixed by threading `chat_fn` through. `uv run pytest`: 232 passed (203
before). Full detail: `decisions.md` #44 (flipped Proposed → Decided),
`domain-model.md`'s new "Evidence" section, `pedagogy.md`'s "Two-sided
evidence memory" section (flipped built). `backlog.md`'s item closed.
Not done, worth naming: voice-session grading is structurally wired
(reads the same shared `logs/<session_id>.log` format) but hasn't been
exercised against a real voice session yet — the #22 close is
structural, not yet independently verified live.

**2026-08-18 session — #57 built, prefer tracked concepts over blind
graph traversal for every domain.** Closed the last open item off
`backlog.md`'s session-planner list: #31 fixed the Turkish-alphabet bug
(a reference note picked as a quiz target) for language domains only, by
sourcing concepts from Language-Lab curriculum instead of vault graph
traversal. Every other domain still had no equivalent. New
`_prefer_tracked_concepts` reorders `related_notes`-filled concept slots
to favor notes with real tracked evidence (post-#44, every domain now has
some) over untracked graph neighbors — without ever overriding the anchor
or an explicitly-named topic, unlike #31's full-replacement approach,
which isn't safe outside languages. `uv run pytest`: 238 passed (232
before, 6 new). `backlog.md`'s "Extend the 'prefer tracked data...' fix"
item is now fully closed — nothing left in that list.

**2026-08-18 session — #58, real voice-session bug report.** User ran a
real `learning-os-voice` electromagnetism session (speakers, open mic) and
hit two problems: a nonsense transcript (Whisper-hallucination-shaped, not
a real mis-hearing) and audio stutter right as the first response started.
Two targeted fixes, not a redesign: `far_field` noise reduction (SDK docs'
own recommendation for laptop/room mics vs. headsets) plus an `"en"`
transcription language hint for non-language domains only (never forced
for language-practice sessions, where the learner may genuinely be
speaking the target language), and a 0.3s speaker warm-up delay before the
model is allowed to start talking. `uv run pytest`: 241 passed (238
before). Unit-tested at the config level only — **live verification still
needed**, tracked in `backlog.md`.

**2026-08-18 session — #59, second real voice-session bug report,
deeper than #58.** User tried again after #58's fixes and hit new
problems: mid-answer interruption, "didn't capture what I was saying at
all," a real `response_cancel_not_active` API error, the closing recap's
audio cut off mid-sentence, and raspy/buggy assistant audio specifically
during its own turns. The real session log (`logs/1ee432b2-....log`)
confirmed three of these concretely: one answer fragmented into two
unrelated transcribed turns ("science." / "Thank you." two seconds
apart), the exact API error, and a ~2-minute stall right after it.
Root-caused, not guessed: `handle_tool_call` ran `call_tool` *
synchronously* inside the same event loop that feeds the speaker and
reads the mic — real vault I/O (a first-ever ~2s index build) blocking
audio delivery during almost every turn, since grounding tool calls
(rule 5) land right before the assistant starts talking. Fixed with
`asyncio.to_thread`. Also fixed: `Speaker.wait_until_drained()` (closing
audio was being cut off because `response.done` only means the server
finished generating, not that local playback caught up), `silence_
duration_ms` raised to 800ms (was fragmenting speech at the SDK's
500ms default), and a defensive `response_in_progress` reset on the
specific `response_cancel_not_active` error code (self-heals the state
desync instead of risking it getting stuck). `uv run pytest`: 247 passed
(241 before, 6 new). **Not yet verified live** — both #58 and #59 need
the same next real voice session to check, tracked in `backlog.md`.

**2026-08-18 session — #60, third real voice session: console
readability and stale-response bleed-through.** User asked to review a
third real session's log (RAG/agents-llm) and separately reported the
console mixing "You said: ..." into the middle of the assistant's still-
printing speech. The log *file* was already clean (confirmed directly —
`"You said:"` never appears there, it's console-only); the actual
mechanism was two-fold: (1) the assistant's transcript prints
incrementally with no trailing newline until done, so any other print
landing mid-stream visibly splits it — now guarded with an
`assistant_line_open` flag that forces a newline first; (2) the same
`response_cancel_not_active` race #59 found (and which recurred in this
session) can leave stray delta/done events for an already-cancelled
response with nothing distinguishing them from a live one — now filtered
by tracking `current_response_id` and skipping any event whose id doesn't
match, with barge-in explicitly invalidating it rather than waiting on a
`response.done` that this exact race can already deliver unreliably.
Not unit-tested — this logic lives inside the live event loop, the same
stated boundary `test_realtime_loop.py` already draws around real
audio/event orchestration; flagged in `decisions.md` #60 as a real gap
worth a proper fake-connection test harness if this class of bug recurs
again. `uv run pytest`: 247 passed, unchanged. **Not yet verified live**
— #58, #59, and #60 all now need the same next real voice session to
check together, tracked in `backlog.md`.

**2026-08-18 session — #61, full Opus-reviewed hardening pass on the
voice system.** After three real bug reports (#58/#59/#60) in three real
sessions, asked Claude Opus 5 to independently review the whole real-time
voice system rather than continuing to fix one report at a time. Found 16
issues, several proving earlier fixes were incomplete: #59's `wait_
until_drained` audio-drain math was still broken (it measured elapsed
time since the *speaker's* first-ever write, not the *response's*, so
any real idle gap made the estimate permanently negative — a silent
no-op on essentially every real closing recap); #60's response-id
staleness filter could make a barge-in during the closing recap skip the
`response.done` the session-ending `break` was waiting on, so Enter
could stop working; and the barge-in `response.cancel()` call itself —
which #59 and #60 both built defenses around — turned out to be
redundant with the server's own default auto-cancel behavior, and was
the actual cause of every real `response_cancel_not_active` error seen so
far. All fixed, plus: tool calls now run concurrently instead of
blocking dispatch, exactly one follow-up response is created per turn
regardless of how many tools it calls (confirmed multiple in real logs),
resource acquisition (PipeWire module, subprocesses) moved inside
try/finally with a startup reap for anything a hard-killed prior run
leaked, barge-in now truncates the server-side conversation item (not
just local playback), Ctrl+C no longer risks a multi-minute hang,
transcription failures and unknown event types are logged instead of
silently dropped, the transcription model/keywords/silence-duration/
noise-reduction settings moved into `Settings` for A/B testing without
code changes, and `finish_session` no longer opens a redundant second log
handle. Built a new async-iterable `FakeRealtimeConnection` test harness
(`test_realtime_loop_dispatch.py`) specifically to close the testing gap
#60 flagged — the first tests to exercise `run_voice_session`'s actual
dispatch logic, not just its helper functions. `uv run pytest`: 258
passed (247 before, 11 new). Explicit non-goals, not silently dropped:
automatic reconnect-on-disconnect, a smarter speaker-warmup readiness
probe, reconsidering the echo-cancel module's sample rate, and a full
chronological reorder of the log (a prompt-level mitigation shipped
instead — see `decisions.md` #61). **Still not verified live** — #58
through #61 all now need the same next real voice session to confirm,
tracked together in `backlog.md`.

**Post-MVP work (session planner robustness, prompt-rule refinements,
anything pending a real conversation to confirm) now lives in
`backlog.md`, not here** — this doc stays scoped to `roadmap.md`'s
original 12-step build, which is done except for the Milestone 12 item
above.

---

## Milestone 0 — Project setup (prerequisite to `roadmap.md` step 1)

Not itself one of `roadmap.md`'s numbered steps — the scaffolding those
steps assume already exists.

- [x] Choose backend language/framework: Python + FastAPI, dependency
  management via `uv`. Logged in `decisions.md` #9.
- [x] Choose persistence approach for mistake/session/profile data: SQLite
  as the live store, with periodic backups plus a git-tracked flat-file
  export for a diffable audit trail. Logged in `decisions.md` #10. (Not
  wired up yet — that's Milestone 1/6's job; this milestone only needed the
  decision made.)
- [x] Decide where the backend runs: local process (`uv run`) for initial
  development. Logged in `decisions.md` #11.
- [x] Basic project scaffold: `backend/pyproject.toml`,
  `backend/src/learning_os/main.py` (FastAPI app + `run()` entrypoint,
  wired as the `learning-os` script), dev-running section in the root
  README.
- [x] Minimal test setup: pytest + httpx, one passing test
  (`backend/tests/test_main.py`), `uv run pytest` documented in the README.

**Definition of done:** a backend project exists that runs, has an obvious
place to add each module from `architecture.md`, and the two open decisions
above are logged in `decisions.md`. **Done** — `uv run learning-os` serves
`GET /` returning `{"status": "ok", "service": "learning-os"}`; `uv run
pytest` passes. Module folders (retrieval/mistakes/sessions/tools-interface)
are deliberately not created yet — that's Milestone 1's explicit task, not
this one's.

---

## Milestone 1 — Backend service (`roadmap.md` step 1)

- [x] Lay out module boundaries per `architecture.md`'s modular-architecture
  list: `backend/src/learning_os/{retrieval,mistakes,sessions,
  tools_interface}/` created as empty packages (hyphen in "tools-interface"
  isn't valid in a Python module name, hence the underscore).
- [x] Config/env handling for API keys and the vault path: `config.py`'s
  `Settings` (pydantic-settings, reads `.env`/env vars) holds `vault_path`
  and `openai_api_key` — generic settings object, no provider-specific
  logic baked outside its own module. `.env.example` documents the two
  vars.
- [x] Health-check / run entrypoint: `GET /health` reports config-load
  status, whether `vault_path` resolves to a real path, and whether an
  OpenAI key is set (booleans only — never echoes the key itself).

**Definition of done:** process runs; module boundaries exist; nothing
provider-specific leaks outside its own module yet (nothing to leak yet,
but the folder structure shouldn't invite it later). **Done** — verified
live: `uv run learning-os` with `VAULT_PATH` set serves a `/health` that
correctly reports `config_loaded`, `vault_path_exists`, and
`openai_api_key_set`; `uv run pytest` passes (3 tests total, including two
new `/health` cases with and without config present).

---

## Milestone 2 — Obsidian retrieval (`roadmap.md` step 2, `retrieval.md`)

- [x] Note loader: `backend/src/learning_os/retrieval/loader.py` parses
  vault markdown files, `[[wikilinks]]` (incl. piped aliases, excluding
  image embeds), and leading YAML frontmatter (gracefully falling back to
  `{}` on absence or malformed/non-dict YAML — never crashes the whole
  vault load on one bad file).
- [x] Implement `search_notes` — naive weighted keyword/token scoring
  (title/tags/body), no external library or embeddings. Logged as
  `decisions.md` #12 (interim/provisional, same status as #11).
- [x] Implement `get_note` — case-insensitive title lookup, returns full
  content + frontmatter + tags + outgoing links.
- [x] Implement `related_notes` — 1-hop, **bidirectional** (outgoing links
  + backlinks, deduped, self excluded); 2-hop and embeddings deliberately
  deferred per this doc's own note.
- [x] Manually validated against real vault content
  (`~/Documents/Obsidian-Digital-Brain`, 1441 notes) across two domains:
  AI/ML (`Adam optimizer` ↔ `Gradient descent`, the latter reached mainly
  via backlinks — proves bidirectionality matters) and language
  (`TURKISH ROADMAP` → `Turkish alphabet` ← `Turkish Study Plan`). See
  `backend/tests/test_retrieval_real_vault.py` for the automated regression
  version of this same validation.

**Definition of done:** all three functions return correct results against
real vault notes in at least two domains. **Done** — `uv run pytest` passes
43 tests (loader unit tests incl. real vault edge cases like the
no-closing-`---` file and zero-byte notes; index unit tests on synthetic
notes; real-vault integration tests across both domains, skipped
automatically if the vault isn't present on the machine running them).

---

## Milestone 3 — Tool/function architecture (`roadmap.md` step 3, `tools.md`)

- [x] Define the function-calling contract as actual code interfaces (names,
  params, return types): `tools_interface/registry.py`'s `Tool`
  dataclass + `TOOLS: dict[str, Tool]` + `call_tool(name, **kwargs)`
  dispatcher, populated at import time in `tools_interface/__init__.py`
  from all 18 functions named in `tools.md`, each with real Python type
  hints (and pydantic models — `MistakeEntry`, `SessionPlan`/`SessionSummary`,
  `MasteryEstimate`, `JobFitAnalysis` — for the structured ones) rather than
  just the prose list.
- [x] Wire Milestone 2's three retrieval functions behind that contract —
  `search_notes`/`get_note`/`related_notes` registered directly from
  `learning_os.retrieval`, no reimplementation.
- [x] Stub every other function from `tools.md`. Mistakes and sessions each
  got their own module (`mistakes/service.py`, `sessions/service.py`,
  matching `retrieval/service.py`'s pattern — typed signatures per
  `domain-model.md`'s `MistakeEntry` fields and milestones.md M4's session
  fields, bodies raise `NotImplementedError` naming the milestone that
  implements them). Progression, Language module, Stats, and Career don't
  have a dedicated module yet (no milestone has created one), so their
  stubs live provisionally in `tools_interface/stubs.py` — expect these to
  move out into their own modules once Milestones 6/9/7 actually implement
  them.

**Definition of done:** one consistent interface exists that a model could
call today, with real retrieval behind three functions and honest stubs
behind the rest. **Done** — `call_tool("search_notes", query=...)` dispatches
to the real Milestone 2 implementation; `call_tool` on any of the other 15
names raises a `NotImplementedError` naming which milestone implements it;
an unknown tool name raises `KeyError`. `uv run pytest` passes 53 tests
(3 new files covering the registry's completeness/dispatch behavior and
each stub module's honest-failure behavior). No FastAPI routes or JSON-schema
generation were added — that's Milestone 7 (Realtime function-calling) and
Milestone 11 (MCP)'s job to build on top of this registry, not this one's.

---

## Milestone 4 — Session planner (`roadmap.md` step 4, `learning-engine.md`)

- [x] Implement the session data model from `domain-model.md` (objective,
  concepts to review, target difficulty, expected duration) — already
  existed as `sessions/models.py`'s `SessionPlan` since Milestone 3, no
  change needed.
- [x] Implement `create_session` using retrieval (mistake data doesn't
  exist yet at this point — that's fine, plan without it for now):
  `target_difficulty` is a fixed `"beginner"` default and
  `expected_duration_minutes` is derived only from concept count (5 min/
  concept, 15 min floor) — both honestly provisional until Milestone 6
  gives mastery data to inform them for real.
- [x] Build planning heuristic v1 — doesn't need to be smart, just
  functional: anchor on `search_notes(topic, limit=1)`'s best match, expand
  via `related_notes(anchor)` up to `max_concepts` (default 5). Raises
  `ValueError` if the topic matches no vault note at all — a session with
  no real grounding isn't a session, not a case worth faking a plan for.
- [x] While here: corrected `finish_session`/`summarize_session`'s stub
  docstrings, which had over-claimed "Milestone 4" back in Milestone 3 —
  this milestone's task list only ever covered `create_session`; the other
  two now point at Milestone 5, where `learning-engine.md`'s session-ends
  step (summary generation, memory update) actually lives.

**Definition of done:** `create_session` produces a real plan grounded in
actual vault content, even with a naive heuristic. **Done** — validated
against the real vault across two domains: `create_session("Adam
optimizer")` → `['Adam optimizer', 'Gradient descent', 'Optimizer',
'Optimizers & Training Mechanics']`; `create_session("Turkish alphabet")` →
`['Turkish alphabet', 'TURKISH ROADMAP', 'Turkish Study Plan']`. `uv run
pytest` passes 56 tests (synthetic-vault unit tests for the heuristic,
max_concepts capping, and the no-match error path, plus a real-vault
regression test).

---

## Milestone 5 — Text-only conversations (`roadmap.md` step 5)

- [x] Wire planner + retrieval + tool-calling into a minimal text chat loop
  (CLI is enough) against a text-capable LLM — no realtime API yet.
  `conversation/loop.py`'s `start_session`/`send_message`/`end_session`
  (plus a real interactive `run()` CLI, `uv run learning-os-chat`) call
  `create_session` (Milestone 4) to open, expose exactly the 3 real
  retrieval tools to the model via OpenAI function-calling (Milestone 2/3),
  and call `finish_session`/`summarize_session` (now real, not stubs — see
  below) to close. LLM: OpenAI Chat Completions, `decisions.md` #14.
- [x] Implement the actual teacher-style behavior from `learning-engine.md`:
  encoded as explicit rules in `conversation/prompt.py`'s system prompt
  (ask-before-tell, immediate correction, no lecturing, ground in vault
  content via tools, revisit shaky concepts before ending, open naturally).
  `sessions/service.py` gained a real in-memory transcript
  (`record_turn`/`_SESSIONS`, process-local — no persistence milestone has
  been built yet) so `finish_session`/`summarize_session` are real: summary
  is naive-but-real (which plan concepts were actually mentioned across the
  transcript), consistent with Milestone 4's own "doesn't need to be smart"
  precedent rather than adding LLM-based summarization.
- [x] Ran 4 real sessions (1 more than required) across 3 domains: AI/ML
  (`Adam optimizer`), language (`Turkish alphabet`), and chemistry
  (`Reaction Rate`, run twice — once before and once after a prompt fix, see
  check-in below).
- [x] **Pedagogy check-in** (2026-08-10): **Mostly passes, with one real gap
  found and fixed, not just noted.**
  - **Asking for production before answering:** yes, consistently across
    all 4 sessions — every opening and follow-up was a question ("how would
    you explain X"), never a lecture opener.
  - **Immediate correction — the actual finding:** session 1 (Adam
    optimizer) and session 2 (Turkish alphabet) both correctly caught and
    corrected wrong claims in the very next reply, grounded in real note
    text (e.g. "29 letters... 8 vowels and 21 consonants," not the
    learner's guessed "26, same as English"). Session 3 (Reaction Rate)
    broke this: when the learner said *"if I raise concentration, rate goes
    down... right?"* — a wrong claim hedged as a question — the model
    **let it slide** and pivoted to its next planned question instead of
    confirming or correcting it. This is exactly the failure mode
    `pedagogy.md` warns about (a claim going unaddressed, not a lecture,
    but the same practical effect: an error left standing). Root cause:
    the original prompt's rule 2 said to address wrong statements but
    didn't say what to do when a wrong claim is phrased as a tentative
    question rather than a flat assertion, and the model treated it as
    "already implicitly handled by moving on."
  - **Fix applied, not just logged:** `prompt.py` rule 2 rewritten to
    explicitly require confirming or correcting a claim — hedged or not —
    before pivoting to a new question. Re-ran the *exact same* failing
    exchange afterward: the model now responds "No — that's incorrect.
    Higher concentration usually makes the rate go up, not down" before
    continuing. Fix verified against the real case that exposed it, not
    just assumed to work.
  - **Revisit shaky concepts before ending:** present in all sessions (a
    recall check before wrap-up each time), though generic ("what's one
    thing you remember") rather than always targeting the specific concept
    that was shakiest that session — a real but minor limitation, not
    blocking.
  - **Grounding in vault content:** confirmed genuine, not just claimed —
    corrections consistently quoted actual note wording (letter counts,
    Ç/Ğ pronunciation, Adam's "smarter version of gradient descent"
    phrasing), meaning the model was actually calling `search_notes`/
    `get_note`/`related_notes` rather than relying on general knowledge.
  - **One unrelated minor observation, not fixed:** the model occasionally
    (twice, out of ~20 assistant turns across all runs) emitted a single
    reply with its own sentence duplicated verbatim
    (`"Hi! ...?\nHi! ...?"`). Looks like an OpenAI-side decoding quirk, not
    a bug in `loop.py` (tool-calling and multi-turn state were correct in
    the same runs) — worth a `.strip()`-adjacent look during later polish,
    not blocking this milestone.

**Definition of done:** a real, unscripted text conversation that plans,
quizzes, produces a session summary, and passes the pedagogy check-in above.
**Done** — `uv run pytest` passes 65 tests, fully offline/mocked (no real
API calls in the automated suite); 4 real sessions run across 3 domains: all
produced real `SessionSummary` objects, and the one pedagogy gap the check-in
found was fixed and re-verified against the real failing case, not just
documented.

---

## Milestone 6 — Mistake-memory updates (`roadmap.md` step 6, `domain-model.md`)

- [x] Implement `save_mistake` / `search_mistakes` / `get_recent_mistakes`
  against the schema in `domain-model.md`: real SQLite persistence
  (`mistakes/store.py`, stdlib `sqlite3`, fulfilling `decisions.md` #10),
  `MistakeEntry` gained a `domain: str` field it was missing
  (`decisions.md` #17).
- [x] Wire mistake detection into Milestone 5's loop — when the agent flags
  an error mid-conversation, it gets saved, not just mentioned.
  the tutor's tool list now includes `save_mistake` (and
  `get_recent_mistakes`, so the model can check known gaps at session
  start); `prompt.py` instructs the model to call it on every correction,
  using the session's real (server-inferred) domain. (That list was
  `CONVERSATION_TOOLS` in `conversation/loop.py` at the time; it is now
  `TUTORING_TOOLS` in `conversation/prompt.py`, shared with voice.)
- [x] Wire `recommend_review` / `estimate_mastery` (reading saved mistakes)
  back into Milestone 4's planner — `create_session(topic: str | None =
  None)`: omitted topic now falls back to `recommend_review()`'s top pick,
  raising `ValueError` if nothing's recommended yet (the realistic state
  right after this shipped, before real usage accumulates). Both functions
  — plus `get_learning_profile` — moved from `tools_interface/stubs.py`
  into `mistakes/service.py` since they're entirely mistake-data-derived
  (`decisions.md` #17). `MasteryEstimate.mastery` renamed to
  `conceptual_understanding` + a new `mistake_count` field, resolving the
  scope-honesty gap `decisions.md` #15 had flagged but not yet acted on.
- [x] Verify the loop closes for real: a mistake made in one session
  visibly changes what the next session's planner chooses to review.
  Verified with real data, not just unit tests (see below).

**Definition of done:** the mistake-memory → planner feedback loop is
demonstrably closed, not just each half built in isolation. **Done** —
`uv run pytest` passes 85 tests, fully offline. Real end-to-end run: a
session on `Adam optimizer` (domain `classical-ml`) got the deliberately
wrong claim "Adam is basically just gradient descent but faster, right?",
corrected it immediately per the Milestone 5 pedagogy rules, and called
`save_mistake` — confirmed by querying the live SQLite DB directly
afterward (not assumed):
```
classical-ml|Adam optimizer|Described Adam as 'basically just gradient
descent but faster.' The note says Adam is a smarter version of gradient
descent with memory of past descent (momentum) and an adaptive learning
rate, not merely generic faster gradient descent.|conceptual confusion|medium|0.93
```
Immediately afterward, `create_session(topic=None)` — automatic mode —
proposed exactly that concept: `objective="Review Adam optimizer (due for
review) and related concepts"`, `domain="classical-ml"`. The loop closes
with real data, not a synthetic fixture.

---

## Milestone 7 — Career/CV coaching (`roadmap.md` step 7, `tools.md`'s
Career functions)

- [x] Implement `summarize_skills_for_cv` — read the learner profile
  (`domain-model.md`, `mistakes/service.py`'s `get_learning_profile`,
  now domain-optional per `decisions.md` #18) and produce a CV-ready
  summary of actual technical strengths, grounded in tracked mastery rather
  than self-reported skill level. Filters to concepts with
  `mistake_count > 0` and `conceptual_understanding >= 0.7`; returns an
  honest "not enough tracked history" message rather than fabricating
  content when nothing qualifies (real behavior when run against only the
  session's genuine, high-confidence mistakes — see below).
- [x] Implement `analyze_job_fit` — take a target job description as input,
  compare its stated requirements against the learner profile via a real
  LLM call (semantic matching against free-form prose, unlike Milestone
  5's naive substring-based `summarize_session` — `decisions.md` #18
  explains why the same "keep it naive" precedent didn't apply here), and
  return matching strengths / gaps.
- [x] Validated against a real (synthetic, per this session's decision) job
  description — see the real transcript below. New `career/` module
  (`models.py`/`prompt.py`/`service.py`/`cli.py`, `uv run
  learning-os-career`), following Milestone 6's exact precedent: implement
  for real, move out of `tools_interface/stubs.py`.

**Definition of done:** given a real job posting, the assistant produces a
CV skills summary and an honest gap list, both grounded in real mastery
data rather than guesswork. **Done** — `uv run pytest` passes 94 tests,
fully offline. Real validation, in order:
1. Enriched the real profile with 2 more live conversation sessions
   (`Turkish alphabet`, `Gradient descent`), each with a deliberate mistake
   — real `mistakes.db` then held 3 domains (`classical-ml`, `languages`,
   `math-foundations`), all genuine high-confidence corrections.
2. `summarize_skills_for_cv()` against just that real data returned the
   honest empty-state message — *none* of the 3 crossed the strength
   threshold, correctly, since they were real, confidently-flagged
   mistakes, not solid concepts.
3. Added one more entry directly (confidence 0.15, simulating a minor
   slip) to also exercise the populated path against a real LLM call:
   > "**Classical ML:** Demonstrated understanding of **optimizers**
   > through tracked review, with solid conceptual grasp (**0.85**
   > understanding) and limited errors (**1** mistake) during tutoring
   > sessions."
4. `analyze_job_fit()` against a synthetic junior-ML-engineer posting
   (gradient-based optimization, neural net training, Kubernetes, SQL,
   multilingual/localization) correctly returned `Optimizer` as the one
   matching strength and folded `Gradient descent`/`Adam optimizer`/
   `Turkish` — all real tracked entries, but weak — into the gap
   description alongside genuinely untracked skills (Kubernetes, SQL) —
   distinguishing "topic touched" from "topic mastered" rather than
   forcing a false match on topical overlap alone.

---

## Gate — re-check `pedagogy.md` before voice (per `roadmap.md`)

- [x] Reviewed all real session logs across Milestones 5–7 (~7 real
  sessions, not just 5–6 as originally scoped — Milestone 7 also produced
  real conversation data worth including) against `pedagogy.md`'s
  realistic-goals criteria. Full review: `decisions.md` #19.
- [x] Explicit decision, logged in `decisions.md` #19: **GO**. Recall-testing
  is consistently real (corrections happen in-turn, grounded in actual
  note content, including one gap found-and-fixed-and-reverified in
  Milestone 5); conceptual-understanding scoping shows up in real generated
  output, not just docs. Two non-blocking notes carried forward rather than
  silently dropped: cross-domain interleaving isn't actually implemented in
  the planner yet (confirmed against real behavior, not assumed — a
  backlog item, not a blocker); `corrected`/`save_mistake` domain-trust
  limitations from Milestones 6–7 still stand.

---

## Milestone 8 — OpenAI Realtime integration (`roadmap.md` step 8)

- [x] Get a working realtime smoke test in this project's context. Used
  the `openai` SDK's own built-in `client.realtime.connect()` rather than
  hand-rolling WebSocket code (`decisions.md` #20) —
  `Language-Lab/realtime-test/` stayed the reference for the audio
  pipeline (PipeWire echo-cancel + `parec`/`paplay`), ported to Python via
  `asyncio.create_subprocess_exec` in `realtime/audio.py`.
- [x] Wire Milestone 3's tool/function contract into the Realtime API's
  function-calling shape: `realtime/tools.py`'s `to_realtime_tools` (the
  flat `{"type":"function","name":...}` shape, confirmed different from
  Chat Completions' nested envelope before writing any code). Scoped to
  the 3 retrieval tools only (`search_notes`/`get_note`/`related_notes`)
  — `save_mistake`/session-lifecycle wiring is Milestone 9's explicit job,
  not this one's (`decisions.md` #20).
- [x] Handle session config: voice (`marin`, configurable), output
  modalities, and interruption — barge-in cancels the response
  server-side (`connection.response.cancel()`) *and* cuts local playback
  (`speaker.restart()`), improving on the reference script which only did
  the local half.

**Definition of done:** a live voice call can trigger at least one real
backend tool call (e.g. `search_notes`) and speak back a real result.
**Done** — validated for real, not assumed: `uv run pytest` passes 99
tests (the WebSocket connection, session config, event loop, and audio
subprocess plumbing are explicitly *not* offline-tested — stated as a real
boundary in `decisions.md` #20, not silently skipped). Real validation
(text input standing in for human speech — see #20 for why): confirmed
`gpt-realtime-mini` availability against the live model list; a real
session over text input triggered a real `search_notes` → `get_note` tool
chain (the model chained both unprompted before answering), produced a
real transcript carrying the same teacher-style prompt behavior from text
sessions ("...Now, how would you explain what the gradient is?"), and
477,600 bytes of real PCM16 24kHz audio, verified as a valid WAV file, not
just assumed non-empty. Separately confirmed the `pactl`/`parec` audio
subprocess plumbing itself spawns, captures real bytes, and cleans up
completely (`pactl list` showed no leftover virtual devices afterward). A
real human-voice round trip is Milestone 9's job, or `uv run
learning-os-voice` right now since this machine has real audio hardware.

**Follow-up after real use (`decisions.md` #21):** user tried
`learning-os-voice` for real and found two real gaps — no `backend/.env`
existed yet (fixed: created from `.env.example` with the real vault path),
and no way to review a session's transcript or tool calls afterward (fixed:
`SessionLog` writes a per-session log to `logs/<session_id>.log`, and tool
calls now print live too; the module lived at `realtime/session_log.py`
then and is now `learning_os/session_log.py`, shared with text — see
`decisions.md` #47). Not part of
Milestone 9's scope — this is a local convenience log, not domain-model
persistence.

---

## Milestone 9 — Voice conversations (`roadmap.md` step 9)

- [x] Port the full session loop (plan → converse → detect mistakes →
  summarize → update memory) from text (Milestones 5–6) to voice.
  `TUTORING_TOOLS` (`conversation/prompt.py`) is now the single shared
  tool list both loops use — closes a real drift risk (`realtime/loop.py`
  had gone stale, missing `save_mistake`/`get_recent_mistakes` since
  Milestone 6). `record_turn`/`finish_session`/`summarize_session` wired
  into `realtime/loop.py`'s event loop, reusing `sessions/service.py`
  unchanged. **"Update memory" is the one part that isn't actually
  achieved yet — see the honest finding below, not glossed over.**
- [x] Handle teacher-style interruption specifically for voice (real
  barge-in, not just a text-loop analog) — **already done in Milestone 8**
  (`connection.response.cancel()` + `speaker.restart()`); nothing new
  needed here, noted rather than re-implemented.
- [x] Run at least 3 full voice sessions across 2 domains — ran 5 real
  sessions total (3 required + 2 diagnostic, see below).

**Definition of done:** parity with Milestone 6's text loop, voice-driven,
same pedagogy check applied. **Partially done — stated honestly, not
claimed as full parity.** Real validation (`decisions.md` #22), 5 real
sessions:
- **Confirmed full parity**: conversational mistake correction (4/4 real
  sessions caught and corrected wrong claims in-turn, grounded in real
  note content); transcript recording → real session summaries;
  automatic mode (`topic=None`) correctly picked `Turkish alphabet` via
  `recommend_review()` — the actual weakest tracked concept — proving
  Milestone 6's planner-feedback loop works identically over voice.
- **Real gap, not fixed**: `save_mistake` never fired in any of 4 separate
  real attempts (original prompt, a strengthened "mandatory" rewrite,
  tested against both `gpt-realtime-mini` and full `gpt-realtime`) —
  confirmed via direct SQLite queries each time, not assumed. The same
  instructions work reliably via Chat Completions (text mode). Decided
  with the user: document this as a known, unresolved Realtime-API
  limitation rather than chase a backend-triggered nudge heuristic now.
  **Concretely: mistakes corrected in a voice session are not currently
  persisted to `mistakes.db`, so they don't inform future
  `recommend_review`/`estimate_mastery` the way text-session mistakes do.**
  Voice today has a real teaching loop, not yet a real memory loop —
  worth revisiting as a follow-up, not scheduled to a specific future
  milestone yet.
- **Pedagogy check-in** (same criteria as Milestone 5's check-in and the
  pre-voice gate, `decisions.md` #19): recall-testing holds up identically
  over voice — real corrections, grounded in vault content, not
  lecture-and-affirm. Conceptual-understanding scoping unchanged (no new
  concern). Consistency-over-baseline still not assessable (no
  longitudinal usage yet, correctly not forced). The mistake-persistence
  gap above is a real pedagogical-loop concern worth tracking, but it's a
  *memory-update* gap, not a *recall-testing* gap — the teaching behavior
  itself passes the same bar text did.

---

## Milestone 10 — Language coaching integration (`roadmap.md` step 10)

- [x] Design the integration contract between `tools.md` and
  `Language-Lab`'s existing tracked files (`ROADMAP.md`, `MISTAKES.md`,
  `PRACTICE_LOG.md` per language). Regexes verified against all 4 real
  languages' real files before any code was written.
- [x] Decide: read Language-Lab's files directly, or build an adapter that
  translates them into this project's `domain-model.md` schema? **Decided,
  then reversed after discussion, before implementation**: import
  `MISTAKES.md` as real `MistakeEntry` rows (`language/importer.py`,
  reusing `save_mistake` unmodified) rather than a permanent read-only
  lookup — logged in `decisions.md` #23 with the full reasoning (real
  scheduling/Career-visibility payoff a read-only adapter wouldn't give,
  since the source data is test entries with nothing precious to preserve
  exactly-as-is).
- [x] Implement `get_language_profile` / `get_curriculum` /
  `retrieve_vocabulary` against real Language-Lab data.
  `get_language_profile` combines the imported mastery data (via
  Milestone 6/7's existing `get_learning_profile`) with a live read of
  `PRACTICE_LOG.md` (`recent_practice`) and `ROADMAP.md`
  (`roadmap_status`) — only the mistakes half needed converting; the
  other two are session-narrative/syllabus-status, not mistakes, no
  schema conflict. `retrieve_vocabulary` stays an honest stub — confirmed
  no vocabulary-tracking file exists anywhere in Language-Lab.

**Definition of done:** a Personal Learning OS session can pull real
Language-Lab practice history into its planning, for at least one
language. **Done** — `uv run pytest` passes 125 tests. Real validation:
`uv run learning-os-language-import` imported exactly 6 real English
mistake entries into the actual `mistakes.db` (confirmed idempotent — 0 on
re-run); `recommend_review()` afterward interleaved language concepts with
vault-domain ones by weakness, not just in theory; a real conversation
session — checked by inspecting `state.messages` directly, not inferred
from the reply's wording — showed the model actually calling
`get_language_profile("English")` and `get_curriculum("English")`, with
the real imported data (the "make + object" pattern, "Grammar Precision —
In progress") visibly shaping its opening question. Known limitation
flagged, not fixed: `_infer_domain` doesn't yet detect a specific language
from a vault-triggered session, so newly-caught mistakes from natural
conversation won't automatically join the same per-language bucket this
import created (`decisions.md` #23).

---

## Milestone 11 — MCP server (`roadmap.md` step 11, `mcp.md`)

- [x] Thin transport layer wrapping the existing `tools.md` contract — no
  new logic, per `mcp.md`. `mcp_server/server.py`: one generic loop over
  `tools_interface.TOOLS`, no per-tool wrappers; all 18 tools (including
  stubs) exposed identically. See `decisions.md` #24.
- [x] Test from a real secondary client with a real query. Validated with
  the SDK's own `ClientSession` two ways: in-process (`InMemoryTransport`,
  the offline pytest suite) and a genuine OS subprocess (`stdio_client`
  spawning `uv run learning-os-mcp`) against the real vault and
  `mistakes.db`. Claude Desktop/Code registration is a config-file change
  left for the user to try at their convenience (see `decisions.md` #24);
  not blocking since the protocol layer is already validated end-to-end.

**Definition of done:** "what did I get wrong on graph algorithms last
week" is answerable from outside the voice app. **Met** — real subprocess
validation: `search_notes("graph")` returned the real vault note,
`get_recent_mistakes` returned real imported mistake data, both over the
actual stdio transport a secondary client would use.

**Try it yourself in Claude Desktop or Claude Code** (restart the app
after editing its MCP config for the change to take effect):

```json
{
  "mcpServers": {
    "learning-os": {
      "command": "uv",
      "args": ["run", "learning-os-mcp"],
      "cwd": "/home/knife/Projects/Personal-Learning-OS/backend"
    }
  }
}
```

---

## Milestone 12 — Additional AI providers (`roadmap.md` step 12)

**Superseded (2026-12-18, `decisions.md` #83).** Written when this repo
was the LLM app. Under the agent-first design the model is chosen in the
harness, the backend calls none (#76), and the tools and data hold
nothing provider-specific, so the definition of done below holds by
construction. Moving the text and voice clients off OpenAI is an
optional backlog item, not a milestone. The original tasks, kept for
history:

- [ ] Evaluate at least one alternative realtime voice provider, per the
  provider-resilience decision (`decisions.md` #2/#5).
- [ ] Confirm switching providers doesn't require touching
  `domain-model.md` data — this is the actual validation of the
  provider-resilience ADR, not just a stated principle.

**Definition of done:** a second provider works end-to-end without any
change to durable data or the `tools.md` contract.
