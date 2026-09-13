# Tool / Function Interface

The model talks to the backend through small, single-purpose functions
rather than a few large ones. Each function does exactly one thing — avoid
"god functions" that bundle multiple responsibilities, since that's exactly
what would make swapping providers (`architecture.md`) hard later.

All of the functions below are registered in
`tools_interface/__init__.py` (18 today). That registry is the single
contract; text (`conversation/loop.py`), voice (`realtime/loop.py`) and MCP
(`mcp_server/server.py`) are three transports over it, not three interfaces.

## Not every registered tool is offered to the tutor

Being in the registry does not mean the tutoring model can call it. Three
audiences read this list, and they see different subsets:

- **The in-session tutor (text *and* voice)** sees only the 7 names in
  `TUTORING_TOOLS` (`conversation/prompt.py`): `search_notes`, `get_note`,
  `related_notes`, `save_mistake`, `get_recent_mistakes`,
  `get_language_profile`, `get_curriculum`. Text and voice share one list on
  purpose, so the two modes can't drift into different tutors.
- **The backend** calls the rest itself — session lifecycle, mastery
  estimates, review scheduling, career summaries. The model never triggers
  those and isn't told they exist.
- **MCP clients** get all 18, because a maintenance client asking "what did
  I get wrong last week" is a different actor from a tutor mid-lesson.

Adding a function to the registry therefore exposes it over MCP
immediately, but exposes it to the tutor only if you also add it to
`TUTORING_TOOLS`.

## Knowledge (`retrieval.md`)

- `search_notes`
- `get_note`
- `related_notes`

## Progression (`domain-model.md`)

- `get_learning_profile`
- `estimate_mastery` — conceptual understanding of one concept, derived from
  both recorded mistakes and end-of-session graded evidence
  (`decisions.md` #44). Returns `null` for a concept with no recorded
  history: "no evidence yet," which is not the same as understood, and is
  deliberately not reported as a score (`decisions.md` #45).
- `recommend_review`

## Error memory (`domain-model.md`)

- `search_mistakes`
- `save_mistake` — records a live, in-conversation correction (rule 2/3).
  Not the evidence-capture mechanism for successes: those are graded once
  at session end (`decisions.md` #44), not via a per-turn tool, so the
  model is never asked to call a "success" counterpart to this.
- `get_recent_mistakes`

## Sessions (`learning-engine.md`)

- `create_session`
- `finish_session` — also runs the end-of-session evidence-grading pass
  (`decisions.md` #44), backend-orchestrated, not something the model
  triggers or is aware of.
- `summarize_session`

## Language module (delegates to `Language-Lab`, integrated in Milestone 10
— see `decisions.md` #7, #23)

- `get_language_profile`
- `get_curriculum`
- `retrieve_vocabulary`

## Stats

- `get_learning_statistics` — **stub, not implemented**
  (`tools_interface/stubs.py` raises `NotImplementedError`). It is
  registered, so MCP advertises it and a client calling it gets that error;
  it is deliberately absent from `TUTORING_TOOLS`, so no tutoring session
  can hit it. Not scheduled to a milestone yet.

## Career (`domain-model.md`'s learner profile, read-only)

- `summarize_skills_for_cv` — turn current per-domain mastery into CV-ready
  skill language.
- `analyze_job_fit` — given a target job description, compare it against the
  learner profile: which tracked strengths to foreground, which required
  skills are gaps not yet covered by the profile.
