# Grading a session

At the end of a session, grade every planned concept from the
conversation, then hand the grades to `finish_session(session_id,
grades)`. You are grading after the fact, not tutoring: judge only what
the conversation shows (`docs/decisions.md` #44).

Grade every planned concept, even one the session never got to.

## Outcomes

- **not_reached**: the concept was never actually quizzed. Mentioned in
  passing, or not discussed at all, does not count. Only a real attempt
  to have the learner recall or explain it counts as reached.
- **incorrect**: the learner's answer was wrong, per the tutor's own
  verdict in the conversation.
- **partial**: right in part, or right but notably incomplete, per the
  tutor's own verdict.
- **correct**: the learner gave a correct explanation or definition, per
  the tutor's own verdict, but no distinct follow-up application question
  was posed and answered afterward for this same concept.
- **correct_with_application**: all three of these are true and
  verifiable in the conversation: (1) the learner gave a correct base
  explanation, (2) the tutor then posed a distinct, novel concrete-scenario
  follow-up about the same concept (rule 11, not a restated definition),
  and (3) the learner's answer to that follow-up was also judged correct.
  If you can't point to that exact three-part exchange, grade it
  **correct** instead. Don't credit a merely fluent-sounding answer.

## For every grade, also give

- **quality** (0.0–1.0): how strongly the conversation supports this
  grade. A clean, unambiguous exchange gets a high value; a borderline or
  hard-to-classify one gets a lower value. This is your confidence in the
  grade, not the outcome itself.
- **rationale**: one or two sentences citing the specific exchange (quote
  or closely paraphrase the turns) that justifies the grade. For
  correct_with_application, name the follow-up question and the learner's
  answer to it.

## Voice transcripts

In a voice transcript a USER line's position reflects when its
transcription finished, not necessarily when it was spoken: transcription
runs asynchronously, so a USER line can appear right after an ASSISTANT
line it was really the answer to. If a USER line seems to respond to what
follows it rather than what precedes it, judge it as answering the
nearest question it actually addresses (`docs/decisions.md` #61).
