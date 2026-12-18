"""The grading pass's prompt: the tutor skill's rubric (decisions.md #78)
around this session's plan and transcript."""

from learning_os.clients.skill import read_reference

_TEMPLATE = """\
{rubric}

---

Domain: {domain}

Planned concepts for this session (grade every one of them, even if the \
transcript never got to it):
{concepts}

Full session transcript:
{transcript}

You are this session's grading pass: instead of calling finish_session \
yourself, call record_session_grades with one grade per planned concept, \
in the order the concepts were given above. The client records them.
"""


def build_grading_prompt(domain: str, concepts: list[str], transcript: str) -> str:
    concept_lines = "\n".join(f"- {concept}" for concept in concepts)
    return _TEMPLATE.format(
        rubric=read_reference("grading.md"), domain=domain, concepts=concept_lines, transcript=transcript
    )
