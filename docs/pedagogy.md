# Pedagogical Rationale

Everything else in `docs/` describes what this project would build. This
doc is the check on whether it's actually worth building: does the design
line up with what's known to work for learning, and where might it not?
Written to include real counter-arguments, not just supporting evidence —
a rationale that only cites evidence for what's already been designed
isn't a check, it's a rationalization.

**Gate (cleared).** This doc had to be revisited before `roadmap.md`'s
voice-MVP step (steps 8–9). That review happened against ~7 real session
logs and returned an explicit GO — `decisions.md` #19, tracked in
`milestones.md`'s "Gate" section. The same rule still applies to anything
new: before adding a learning mechanism (a review algorithm, a quiz mode, a
planning heuristic), check it against the evidence and limitations here
first, not after code is written around it.

## What learning science actually supports

The mechanisms with real evidence behind them, relevant to this project:

- **Retrieval practice / the testing effect** — actively recalling
  something strengthens memory more than re-reading it. Being quizzed beats
  being told.
- **Spaced repetition** — review spaced out over increasing intervals beats
  massed review, for the same total time invested.
- **Desirable difficulty** — learning that feels slightly effortful (recall
  under some struggle, interleaved practice) produces better retention than
  learning that feels smooth, even though it feels worse in the moment.
- **Generation effect** — producing an answer or explanation yourself
  (versus recognizing or reading a correct one) improves retention.
- **Interleaving** — mixing topics/problem types beats blocking practice by
  type, for building transferable understanding rather than pattern-matching
  within a block.
- **Elaboration / explaining in your own words** — connecting new material
  to existing knowledge and articulating it beats passive consumption.

## Where the design maps onto that evidence

- `learning-engine.md`'s teacher-style agent (asking questions, requesting
  explanations, interrupting instead of summarizing afterward) is a direct
  implementation of retrieval practice and the generation effect — it's
  structured to force production, not just permit it.
- `domain-model.md`'s mistake-memory entries plus `learning-engine.md`'s
  session planner (deciding what to review before a session starts) is a
  spaced-repetition scheduler in different clothing — the same underlying
  mechanism as Anki's, just driven by conversational performance instead of
  card-review ratings.
- Retrieval across the *whole* vault (`retrieval.md`) rather than one topic
  per session is a deliberate opening for interleaving — cross-domain
  sessions aren't just a feature, they're the mechanism this evidence says
  should help, if the retrieval and planning layers actually mix domains
  rather than defaulting to single-topic sessions.

## Two-sided evidence memory (`decisions.md` #44 — built)

Before `#44`, `mistakes.db` only recorded failure: a wrong answer wrote a
row, nothing was written for a right one, and `MistakeEntry.corrected`
never flipped to `True`. `#43` had to invent an explicit `untracked` state
instead of a score precisely because one number can't carry both "how much
evidence exists" and "what that evidence says" when evidence only ever
points one direction. `#44` fixes that at the source — recording successes
too, via a two-sided `evidence` table — and this section is the
evidence-and-limitations check `AGENTS.md` requires before that kind of
mechanism gets built, written before the code was.

**Why one-sided evidence is a real gap, not just an asymmetry.** Spaced
repetition's actual mechanism — the one cited above — depends on
*widening* an interval after a demonstrated success and *narrowing* it
after a failure. A store that can only ever record failure can only ever
narrow; today's linear 1–14-day map (`#32`) approximates the rest by
assuming absence of a recent mistake means things are fine, which is a
weaker signal than an actual confirmed recall. Recording successes isn't
a nice-to-have on top of spaced repetition — it's the missing half of the
mechanism the design already claims to implement.

**Where it's still generation effect and retrieval practice, not just
bookkeeping.** A `correct` observation in the proposed `evidence` table is
only meaningful if it reflects the same standard already required
elsewhere in this doc and in `tools.md`'s rules: production before
confirmation (rule 2), and — for the strongest grade,
`correct_with_application` — a novel-scenario transfer question actually
cleared (rule 11), not just a definition recited back correctly. If the
end-of-session grading pass graded on how fluent an explanation *sounded*
rather than on whether recall and application were actually demonstrated
during the conversation, it would reintroduce the exact illusion-of-
competence failure mode named below, just moved from live conversation
into a retrospective LLM judgment call. That's a new, specific instance
of "does the agent actually test recall, not just discuss?" (see
"Realistic goals"): does the grading pass actually require a demonstrated
application before marking a concept `correct_with_application`, or does
it default to crediting an agreeable-sounding transcript? This has to be
checkable the same way the live-session version already is.

**Why FSRS's default parameters but no per-user fitting (`decisions.md`
#91; #44 first used hand-picked growth rates instead).** Modern spaced-repetition
schedulers (FSRS) fit per-user stability/difficulty parameters from
review history — and need on the order of 10^3 graded reviews to do that
reliably. Twenty minutes of Anki review generates on that order in a
handful of sessions; twenty minutes of conversation generates roughly
five graded observations. Copying FSRS's *fitting* approach at this data
volume wouldn't be a smaller version of a validated method, it would be
overfitting noise and calling it personalization. FSRS's *default*
parameters are a different thing: fitted on large collections of other
people's Anki reviews, they are the best available prior, far better
than growth rates chosen by hand. #44 used hand-picked rates (×1.8 for a
correct answer, a 30-day cap); #91 replaced them with FSRS itself. So a
concept's schedule now follows the same forgetting curve as Anki's, and
the profile reports `recall_now`, the predicted chance of still
recalling it, which falls with time even when the understanding score
doesn't.

**Untested claim this doesn't resolve.** Whether an LLM's single
end-of-session graded pass over a transcript produces stability/
confidence estimates *comparable in quality* to Anki's turn-by-turn
self-reported grades is not established by anything above — it's a
structural argument for why the comparison is fair to attempt (better
per-observation quality, far fewer observations), not evidence that the
resulting schedule is actually well-calibrated. Same status as the rest
of this project's central bet: a hypothesis to check against real use
(`recommend_review`'s interval predictions actually holding up against
when the learner turns out to still remember something), not a foregone
conclusion.

## Error patterns (`decisions.md` #81 — built)

Mistakes are recorded per concept, but some of what the learner keeps
getting wrong isn't a concept: a slip under load, a rule carried over from
another command or language, effortful speech on abstract topics. The
Linux lab found the clearest case: "relative vs absolute paths" scored 4/4
on a prediction drill yet kept slipping mid-command. Re-teaching it would
have been the wrong response. Patterns record these with a *kind* that
names why they recur, and the tutor skill (rule 12) ties each kind to a
different response: explain and retest (`knowledge`), point at the
routine check and watch it under load (`habit`), contrast the two
contexts (`transfer`), practice volume (`fluency`). Patterns stay
out of mastery scores: they say how to respond to a slip, not how well a
concept is understood. Open risk: kinds are the tutor's judgment, and
nothing yet checks that agents set them well; review them by hand
(`list_patterns`) until a few real sessions have shown how they're used.

**When is a pattern fixed? (`decisions.md` #90 — built.)** The labs'
rule was "resolved after two clean sessions in a row". The user rejected
it as arbitrary, and the evidence agrees:

- No count is backed by research. Successive relearning (recall to one
  correct answer per session, then relearn across spaced sessions) is the
  best-supported method for material that must be recalled exactly, and
  more spaced relearning sessions keep improving retention (eighth
  graders with three relearning sessions recalled about 60% a month
  later). Its authors write that research "has not yet systematically
  explored 'how much is enough'" for very long-term retention; Bahrick's
  studies found that lifelong retention came from continued use, not from
  passing a threshold once (Dunlosky et al., *Successive relearning*).
- A clean result soon after practice proves little. Bjork's distinction
  between retrieval strength (easy to recall now) and storage strength
  (how well it's learned) means high retrieval strength right after
  practice can hide weak storage; a clean recall after a long gap is the
  strong evidence (desirable difficulty). Two clean sessions in one
  afternoon were counted as "two in a row".
- The best gap between reviews grows with how long the thing must be
  remembered: about 20–40% of a one-week horizon, about 5–10% of a
  one-year one (Cepeda et al., 2008). So intervals should widen without a
  fixed endpoint.
- A lapse doesn't erase what was learned: relearning is much faster than
  first learning (30–40 minutes, then about 15, then under 5, in one
  example), so a slip shouldn't reset a pattern to zero.
- Some items don't respond to repetition. Anki flags a card that keeps
  failing as a leech (default 8 lapses; common advice 4–8), because it
  needs a different approach, not more of the same.
- Elsewhere, mastery is a probability, not a count: knowledge-tracing
  systems call a skill mastered above an estimated 95%, and the classic
  model's lack of forgetting is a known weakness.

So a pattern's status now comes from a memory model, not a count: FSRS,
the scheduler modern Anki uses, replays the pattern's slips and
deliberate clean checks. A clean check's weight depends on the gap (a
second one the same afternoon adds almost nothing) and on the pattern's
own difficulty, learned from how often it slipped. The next check is due
when the predicted chance of avoiding the slip falls to 90%. That's days
at first, then weeks, then months, with no ceiling, so even a resolved
pattern keeps coming back. A slip cuts stability without zeroing it.
FSRS's default parameters were fitted on large collections of Anki
reviews, the exact-recall material (vocabulary, commands) patterns are
most often about, so they are not this project's guesses. This project's
own numbers only name states: "resolved" means stability of 90 days or
more, and 4 slips after a clean check flag a pattern as needing a new
approach.

What counts as a check matters as much as the model: the tutor must set
up a task where the slip could happen, and the learner must produce the
answer from scratch (typing the command, saying the sentence), not
recognise it. A session where the pattern simply didn't come up is not a
check. Limits: the defaults are fitted on flashcard reviews, while a
pattern check happens in conversation, and a `habit` slip under load may
not follow the same forgetting curve as a forgotten word. Once a few
dozen checks exist, compare the predicted recall with what happened
(fitting FSRS's parameters to the learner's own history is in the
backlog).

## Progressive iteration of concepts — pending

**The idea.** Instead of introducing a concept as the finished, complex
system it has become, present it as a series of iterations: version one
does one thing well; version two hits an edge case the first version
can't handle, so it gains a new component; version three hits another
problem created by that improvement, so it gains yet another; and so on.
Each iteration is an improvement that solves a problem introduced by the
previous one. The learner sees each component introduced for a concrete
reason, understands how it contributes to the whole, and watches
complexity accrue only where it's actually needed — mirroring how the
technology progressed rather than front-loading the final product.

**Why it fits this project.** This is a question-generation /
session-design mechanism, so per `architecture.md` it belongs in the
tutor skill's rules (`skills/learning-os-tutor/`) and the session flow
in `learning-engine.md`, not in retrieval or persistence. It composes
with mechanisms already here: each iteration's first version is a
recall/production check (retrieval practice, generation effect), and
moving to the next version only after the current one is understood is
desirable difficulty. It also naturally grounds every new piece in the
vault note that motivated it (rule 5 grounding).

**Limitations / open questions.** Unvalidated against real sessions —
nothing in `pedagogy.md`'s evidence base studies this exact sequencing
for LLM tutoring, so it's a hypothesis to test, not a foregone
conclusion (same status as this project's central voice + cross-domain
bet). It risks increasing time-to-first-word and session complexity
(`pedagogy.md`'s friction risk), so any build should start narrow: one
concept per session, one or two iterations, and confirm the model
actually steps through versions rather than summarizing the final
system. Scope decision: it describes how to *order and present* concepts
inside a session; it does not change what `mistakes.db` stores, how
mastery is calculated, or the `tools_interface.TOOLS` contract.

Status: **Proposed** — improvement idea in `docs/backlog.md` ("Session
planner"), not yet built or decided.

## Honest limitations and open risks

- **Is voice actually better, or just more appealing to build?** Anki plus
  disciplined active recall already implements retrieval practice and
  spacing with a fraction of the engineering effort and an already-proven
  track record. Nothing here has evidence that a voice-based LLM tutor
  outperforms that baseline for retention — it's an assumption this project
  is built on, not a validated finding. The honest case for voice is
  lower-friction *habit formation* (talking is easier to start than opening
  a deck) and coverage of material Anki-style cards don't fit well
  (open-ended explanation, debugging a reasoning error live) — not proven
  superior retention per unit of time invested.
- **Illusion of competence from conversational fluency.** A fluent-sounding
  conversation about a topic is not the same as being able to reproduce or
  apply it later — verbal fluency is a notoriously bad proxy for durable
  learning. `learning-engine.md`'s "interrupt when wrong, come back to shaky
  concepts" design is the right instinct here, but only holds if the agent
  is actually implemented to test recall and production, not just to
  discuss and affirm — a design intent right now, not something built and
  verified yet. Resolved into a concrete scope decision under "Realistic
  goals" below: the system claims to verify conceptual understanding of
  fundamentals, explicitly not overall competence — even that narrower claim
  isn't bulletproof (recited definitions can outrun real understanding of
  the mechanism behind them — the "illusion of explanatory depth"), which is
  exactly why interrupt-and-probe still matters rather than accepting a
  fluent answer at face value.
- **Cross-domain breadth vs. depth.** Interleaving helps *within* related
  material (e.g. mixed algorithm problem types) more reliably than it helps
  across unrelated domains in the same sitting (algorithms, then Turkish
  grammar, then squat form). A single "coach" spanning everything risks
  diluting depth for the sake of breadth if the session planner doesn't
  deliberately manage that tradeoff — this needs to be a planner design
  constraint, not an assumed benefit of the architecture.
- **No evidence for this specific combination.** Voice interface +
  cross-domain + LLM-driven adaptive tutoring, together, is not a studied
  configuration — each piece individually has some evidence base (retrieval
  practice, spacing), but their combination here is a novel design, not an
  application of a validated system. Treat the whole thing as a hypothesis
  to test against actual use, not a foregone conclusion.
- **Friction risk in the other direction.** A more elaborate system can
  paradoxically reduce practice frequency if it's more effortful to start a
  session than opening a simpler tool — `vision.md`'s "minimal interface"
  goal is explicitly trying to prevent this, but it's worth stating as a
  real failure mode: build complexity that increases time-to-first-word
  works against the entire premise.

## Realistic goals

Given the above, the honest goal for a first build isn't "prove this
improves learning outcomes" — that needs longitudinal data this project
won't have early on. A more realistic bar:

- **Conceptual understanding, not overall competence.** What a conversation
  can actually verify is whether the learner can produce a topic's
  foundational concepts on demand — definitions, mechanisms, how one idea
  differs from a related one — not whether they're skilled at applying it
  under real, unscripted conditions (solving a novel problem, executing a
  physical skill, using a language spontaneously). Conflating the two
  overclaims what conversational testing proves. Every "mastery"/"level"
  signal this system reports should be scoped to the former and should not
  imply the latter — this is the concrete resolution to the illusion-of-
  competence risk below, not just a flagged concern.
- **Consistency over the baseline.** Does having this available increase
  actual session frequency/consistency compared to current habits (ad hoc
  note review, occasional Language-Lab sessions)? This is measurable early
  and is the mechanism (spacing depends on consistency) most of the
  pedagogical case actually rests on.
- **Does the agent actually test recall, not just discuss?** A concrete,
  checkable property of any early build: sample a few sessions and verify
  the agent is asking for production/explanation rather than defaulting to
  lecture-and-affirm. If it drifts toward the latter, the core pedagogical
  premise isn't actually being implemented regardless of what this doc
  claims.
- **Don't chase retention metrics before the tool is used enough to
  generate them.** Early success criteria should be behavioral (is it being
  used, is it testing recall) — not "did retention improve," which needs
  much more usage history than an MVP will have.
- **Two-sided evidence memory's grading pass (`decisions.md` #44) is
  built — the same recall-vs-discuss check applies to it, and was
  actually run, not just planned.** Regrading the 5 real historical
  session logs (`learning-os-backfill-evidence`) produced a
  `correct_with_application` grade for the physics session's Quantum
  Mechanics and Electromagnetism concepts; sampling that grade's
  rationale in the session log confirmed it cited the real rule-11
  transfer exchange (the follow-up scenario question and the learner's
  answer to it), not a fluent-sounding definition. A grader that credits
  fluency would quietly reintroduce the illusion-of-competence risk this
  doc already flags, just inside a scheduler instead of a live
  conversation — this is the concrete check that it didn't.
