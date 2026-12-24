# Career: CV lines and job fit

The backend gives you facts; you write the words (decisions.md #76).

## CV lines

Call `get_cv_strengths`. Each entry is a concept the learner has shown
solid understanding of in tracked sessions and still remembers
(decisions.md #94): domain, concept, `conceptual_understanding` (0–1),
`mistake_count`, `recall_now` (predicted recall today, at least 0.7),
`next_review`, and `vault_importance` (how many of their notes point at
it, a proxy for how foundational it is). They come most foundational
first.

- If the list is empty, say there isn't enough tracked, recent evidence
  yet to claim a strength. Don't write a CV line anyway.
- Concepts they understood once but have likely forgotten aren't listed.
  Find them in `get_learning_profile` (`conceptual_understanding` ≥ 0.7,
  `recall_now` below 0.7) and offer a quick review: a strength comes
  back once it's shown again.
- Organize by domain. Keep it tight: a short paragraph or a few bullets.
- Don't invent skills, employers, projects, years of experience, or
  anything the list doesn't imply.
- Don't claim more than "demonstrated understanding of X through tracked
  review": this is conceptual understanding checked in conversation, not
  applied or production experience.
- Lead with higher `vault_importance` concepts within each domain. Don't
  drop a real strength because its importance is low; it just doesn't
  lead.

## Job fit

Call `get_learning_profile`: every tracked concept, strong and weak, with
its `conceptual_understanding`. Then extract the skills and technologies
the job description actually requires, and report:

- **Matching strengths:** tracked concepts with `conceptual_understanding`
  ≥ 0.7 and `recall_now` ≥ 0.7 that are genuinely relevant to the job.
  Don't force a match.
- **Known, needs a refresh:** relevant concepts understood once
  (`conceptual_understanding` ≥ 0.7) but with `recall_now` below 0.7:
  worth a review before an interview, not a claim yet.
- **Gaps:** skills the job requires that are not tracked at all, or are
  tracked below 0.7. Don't invent a gap the description doesn't imply.

Don't weigh `vault_importance` here: a job can need a niche skill that
isn't foundational to the vault.
