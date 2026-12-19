# Retrieval

The corpus this project retrieves from is the Obsidian vault
(`~/Documents/Obsidian-Digital-Brain`) itself — a Zettelkasten-style
knowledge base of ~1,828 atomic markdown notes linked by `[[wikilinks]]`,
plus numbered "roadmap" notes that act as tables of contents for a given
domain (e.g. `LINUX ROADMAP.md`, `TURKISH ROADMAP.md`). See that vault's
own `CLAUDE.md` for the note-format and linking conventions this retrieval
layer needs to work with.

## What retrieval needs to do

On a request like "quiz me on algorithms," the assistant should:

1. Retrieve the relevant atomic notes for the requested topic.
2. Understand the relationships between them (the wikilink graph, and for
   domains that have one, the roadmap note's structure/ordering).
3. Build a natural conversation from that material rather than following a
   fixed script.
4. Ask questions, ask for explanations in the learner's own words, detect
   gaps as they show up, and adapt the rest of the conversation
   accordingly.

This generalizes what a language-specific `ROADMAP.md` note already does
for one domain (grammar/vocab topics with status, in `Language-Lab`) to
every domain in the vault, including ones with no existing roadmap
structure at all (math, physics, sport) — for those, retrieval has to work
off the raw note graph rather than a curated index.

## The typed-relation layer

As of 2026-09-11 the vault carries more than untyped wikilinks. Notes
declare a `type:` (`moc`, `hub`, `concept`, `process`, `reference`) and
name their relations in frontmatter, using a closed 25-name vocabulary
specified in the vault's own `Knowledge graph relations.md` — that note is
the authority for what each name means; `decisions.md` #62 records why
this project cares.

What retrieval gets from it:

- **A real foundational ranking.** `requires` is transitive and cycle-free
  (verified), so following it gives prerequisite depth instead of link
  volume. Restricted to typed notes so the comparison is like-for-like, it
  disagrees with raw backlink counting on 7 of the top 10 — see #65 for
  the measurement and #62 for the reasoning.
- **Declared prerequisites.** `requires` says what a concept depends on.
  Study order itself is not sorted from these edges here: it is read from
  the vault's syllabi (below, `decisions.md` #72).
- **Question shape per edge.** `contrasts-with` implies a discrimination
  question, `often-confused-with` a deliberate trap, `solves` a "why does
  this exist" question whose answer is already written in the property,
  `assumes` a boundary question. See `pedagogy.md` before turning any of
  these into a quiz mode.
- **Notes that should not anchor a session.** `type: reference` marks
  lookup material (charts, tables) where question generation produces the
  wrong kind of question by construction.

Three constraints any consumer must respect:

1. **Traversal has to be relation-aware.** `requires`, `kind-of`,
   `generalizes`, `assumes` and `supersedes` are transitive; `part-of`,
   `contrasts-with`, `causes` and the rest are **not**. Chaining a
   non-transitive relation invents facts nobody asserted.
2. **Discount out-links from `moc` and `hub` notes** — they are indexes,
   not dependencies. This alone fixes most of what #37 flagged.
3. **Coverage is partial** (112 of 1,828 notes, 6%, as of 2026-09-11). Typed edges are
   an enrichment over the untyped graph, not a replacement for it; an
   untyped fallback is mandatory, and any ranking must say which
   population it was computed over.

Some relation values are plain strings rather than wikilinks — `solves`
in particular is string-valued in practice, because the *problem* a
concept solves rarely has a note of its own. A consumer must handle both
shapes; the string ones are annotations, not graph edges.

The vault also uses a pre-existing `status: stub` property on ~172 thin
notes. It is not a relation, and it is a useful signal in its own right:
a stub is poor material to build a session on.

## Interface

Exposed to the model as `search_notes`, `get_note`, and `related_notes` —
see `tools.md`. Whatever indexing approach implements these is an
implementation detail behind that contract, swappable per the
provider-resilience principle in `architecture.md`.

What implements them today (`retrieval/index.py`, built in-process at
first use, no external search service):

- `search_notes` — Okapi BM25 scored separately over title and body, then
  combined. Textbook `k1`/`b` constants, not tuned against this vault.
  Started as naive keyword scoring (`decisions.md` #12) and was replaced by
  real BM25 in `decisions.md` #36. Words are lowercased, accents are
  folded ("dirección" = "direccion", #84) and plurals count as their
  singular ("python module" finds *Python Modules*, #82). A note's score
  is scaled by how many of the query's content words (stopwords aside) it
  contains, so "redirections in Linux" anchors on the redirection note,
  not the one-word *Linux* (#86). There is no further stemming, no
  synonyms and no cross-language matching.
- `get_note` — direct title lookup, case-insensitive.
- `related_notes` — 1-hop wikilink traversal, returned in tiers rather than
  flat: mutually-linked notes first, then this note's own outgoing links,
  then backlink-only notes. Within a tier, higher backlink count wins
  (`decisions.md` #38).

`most_important_notes` (in-degree centrality, `decisions.md` #37) also
lives here but is backend-only — the planner uses it, no tool exposes it.

## Reading the typed layer

`retrieval/relations.py` implements this (`decisions.md` #65).
`RelationGraph.from_notes()` builds it from the same loaded vault
`VaultIndex` uses; `foundational()`, `closure()` and
`discounted_backlinks()` are the useful entry points. Relation names
outside the vocabulary land in `unknown_relations` and missing targets in
`dangling`, so neither is read as an edge; reporting them is the vault
robots' checker's job, not this reader's (`decisions.md` #70).
Exposed through `service.py` as `get_relation_graph()` and
`foundational_concepts()`.

`uv run learning-os-graph rank` measures it against the real vault
(`decisions.md` #73 dropped `coverage`: the robots' `stages.json` tracks
which subjects are typed; `rank` still prints its own Coverage line,
since that is the population its answer covers). It is a measurement
tool, not a feature: the question of whether prerequisite depth ranks
*better* is about this vault specifically, so it has to be answered by
looking.

**Shared titles.** `load_vault` keys notes by lowercased title, so two
files sharing a title (ignoring case) would share one entry. It logs the
pair and keeps the file with the smaller path, so grounding doesn't depend
on filesystem walk order (`decisions.md` #70). Finding and merging such
pairs is the vault robots' job (`DUP-NAME`); #67's `duplicates` command
that used to do it here is gone.

## What this project reads from the vault besides notes

`decisions.md` #69 and #72. Three generated or rules files, all optional:

- **`<vault>/.claude/vault.toml`** (`retrieval/vault_rules.py`): the
  relation vocabulary, note types and metadata keys the vault's robots
  enforce. Without it, the built-in constants in `relations.py` apply.
- **`<vault>/<state_dir>/maps.json`** (`retrieval/tree.py`; `state_dir`
  from the toml, default `.claude/health`): the vault's knowledge tree,
  written daily by its `map_check.py`. Only `expected_domain` is read.
- **`<vault>/<syllabus dir>/<node>.md`** (`retrieval/syllabi.py`; the
  directory from the toml's `[syllabus].dir`, default `.claude/syllabi`):
  one syllabus per subject, written by the vault's syllabus builder from
  authoritative sources (curricula, exam objectives, textbook contents).

**Study order** (`decisions.md` #72) comes from those syllabi. Each page
lists topics under `## ` sections in learning order, each with the notes
that cover it (`` - Topic · matches: `Note.md` `` or `none`). The reader
gives every topic its position, and `placements(note)` says where a note
sits in each syllabus that names it ("networking, topic 62 of 171"). A
note can sit in more than one (`Gradient descent` is in both
`machinelearning` and `maths`). The root page (`KNOWLEDGE`, `tier: root`)
lists fields, not an order, so it is skipped; backticks in a trailing
parenthesis are hints for the robots, not matches; `provisional: true`
marks a syllabus built from the model's own knowledge rather than a
source. Nothing consumes the order yet: making the session planner
respect it is an open pedagogy decision (`backlog.md`). Syllabi live on
the vault's `vault-health` branch until it merges, so a checkout of
`main` reads none and every note has no placement.

**Domain resolution** (`sessions/service.py`, `infer_domain`):

1. the domain it inherits from its home map in the tree
2. the note's own `domain:` frontmatter
3. language title pattern (`... ROADMAP` of a language, etc.)
4. tags
5. top-level folder
6. `general`

The tree is first since `decisions.md` #71: the vault's robots own the
tree and keep fixing it, so a note's domain follows their structure. The
own `domain:` only covers notes the tree doesn't reach, and steps 3-5 are
a last resort. Mistake and evidence history is keyed on the domain string,
so when the robots move a note, its old history stays under the old
domain. Inheritance logic lives only in the vault; this project never
re-derives the tree.


## When the vault changes

The vault index, the knowledge tree and the syllabus index are built on
first use and cached, keyed by the vault's path and its git HEAD commit
(`retrieval/freshness.py`, `decisions.md` #88). When the vault moves to a
new commit (a pull on the home server, a robot's commit on the laptop),
the next tool call rebuilds them; between commits they're reused. A vault
that isn't a git checkout is cached for the life of the process.
Uncommitted edits don't change the commit, so a long-running server sees
them only after a commit or a restart.
