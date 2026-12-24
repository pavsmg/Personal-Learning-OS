"""decisions.md #92, step 1: topics, their stage and their origin.

A topic is a vault note title, or a name from the learner's questions
when there's no note. Its stage (new / learning / review / relearning)
comes from the concept's FSRS history (mistakes/memory.py), its origins
from where it was seen: the vault, the learner's questions. Nothing here
is stored except the questions themselves."""

from datetime import UTC, datetime
from typing import Annotated

from pydantic import Field

from learning_os.mistakes import store
from learning_os.mistakes.models import Evidence, Question
from learning_os.mistakes.service import (
    MAX_EXPLANATION_CHARS,
    UNTRACKED_DOMAIN,
    ConceptMemory,
    concept_memories,
    record_evidence,
    shorten,
)
from learning_os.retrieval import get_note
from learning_os.topics.fields import note_fields, topic_tier
from learning_os.topics.items import list_items
from learning_os.topics.models import Origin, Stage, Topic, TrackedItem
from learning_os.topics.study_desk import StudyDeskEntry, study_desk_topics

RECENT_QUESTIONS = 3

#: decisions.md #93: evidence written when the learner says they forgot a topic.
FORGOTTEN_SOURCE = "learner_forgot"

QuestionText = Annotated[
    str,
    Field(
        description=(
            f"The learner's question in short, at most {MAX_EXPLANATION_CHARS} characters "
            "(e.g. \"What does D do in vim?\"). Not the conversation. Longer text is cut."
        )
    ),
]


def record_question(
    topic: str,
    question: QuestionText,
    domain: str | None = None,
    session_id: str | None = None,
    source: str = "conversation",
    forgotten: bool = False,
) -> Topic:
    """Records a question that shows the learner doesn't know a topic yet
    (decisions.md #92): "what is X?", "how does X work?", "what's the
    difference between X and Y?". `topic`: the vault note's title when
    search_notes finds one (it's normalised to the note's own spelling),
    else a short name for the topic. `domain`: the vault domain, if known.
    `forgotten` (decisions.md #93): the learner says they knew it and lost
    it ("remind me the difference between kureru and morau"); it then
    also counts as a failed recall of the topic, which its schedule takes
    like a missed quiz question. Returns the topic as it stands now."""
    note = get_note(topic)
    title = note.title if note else topic.strip()
    now = datetime.now(UTC)
    store.insert_question(
        Question(
            topic=title,
            question=shorten(question),
            timestamp=now,
            domain=domain,
            source=source,
            session_id=session_id,
        )
    )
    if forgotten:
        fields = note_fields(title)
        record_evidence(
            [
                Evidence(
                    domain=domain or (fields[0] if fields else UNTRACKED_DOMAIN),
                    concept=title,
                    timestamp=now,
                    outcome="incorrect",
                    quality=1.0,  # the learner's own word, not a grader's guess
                    source=FORGOTTEN_SOURCE,
                    # Evidence is keyed by session; outside one, the moment stands in.
                    session_id=session_id or f"forgotten-{now.isoformat()}",
                )
            ]
        )
    return get_topic(title)


def get_topic(title: str) -> Topic:
    """One topic's stage, origins, questions and memory model. A title that
    is neither a vault note nor ever asked about nor tested is simply `new`
    with no origin: nothing is known about it."""
    note = get_note(title)
    name = note.title if note else title.strip()
    questions = store.query_questions(name)
    return _topic(
        name,
        note is not None,
        questions,
        concept_memories().get(name.lower()),
        list_items(name),
        study_desk_topics().get(name.lower()),
    )


def list_topics(stage: Stage | None = None, origin: Origin | None = None) -> list[Topic]:
    """Topics the learner has been tested on, asked about, has items in or
    has on the Study Desk, most
    recently active first, optionally filtered by stage and/or origin.
    Vault notes never tested and never asked about are not listed (almost
    the whole vault): they are `new`, and get_topic answers for any one."""
    memories = concept_memories()
    items: dict[str, list[TrackedItem]] = {}
    for item in list_items():
        items.setdefault(item.topic.lower(), []).append(item)
    questions: dict[str, list[Question]] = {}
    for question in store.query_questions():
        questions.setdefault(question.topic.lower(), []).append(question)
    desk = study_desk_topics()

    topics = []
    for key in dict.fromkeys(list(memories) + list(questions) + list(items) + list(desk)):
        memory = memories.get(key)
        asked = questions.get(key, [])
        if memory:
            name = memory.concept
        elif asked:
            name = asked[-1].topic
        elif key in items:
            name = items[key][0].topic
        else:
            name = desk[key].title
        note = get_note(name)
        title = note.title if note else name
        topics.append(
            _topic(title, note is not None, asked, memory, items.get(title.lower(), []), desk.get(title.lower()))
        )

    def last_active(topic: Topic) -> datetime:
        memory = memories.get(topic.title.lower())
        moments = [topic.last_asked, memory.last_reviewed if memory else None]
        moments += [item.last_reviewed for item in items.get(topic.title.lower(), [])]
        present = [m for m in moments if m is not None]
        # Study Desk topics with no activity of their own sort last.
        return max(present) if present else datetime.min.replace(tzinfo=UTC)

    selected = [t for t in topics if (stage is None or t.stage == stage) and (origin is None or origin in t.origins)]
    return sorted(selected, key=last_active, reverse=True)


def _topic(
    title: str,
    in_vault: bool,
    questions: list[Question],
    memory: ConceptMemory | None,
    items: list[TrackedItem],
    desk: StudyDeskEntry | None = None,
) -> Topic:
    origins: list[Origin] = []
    if in_vault:
        origins.append("vault")
    if questions:
        origins.append("asked")
    if desk:
        origins.append("study-desk")
    domains = list(memory.domains) if memory else []
    for question in questions:
        if question.domain and question.domain not in domains:
            domains.append(question.domain)
    fields = note_fields(title) if in_vault else []
    for domain in domains + [item.domain for item in items if item.domain]:
        if domain and domain != "general" and domain.lower() not in {f.lower() for f in fields}:
            fields.append(domain)
    return Topic(
        title=title,
        in_vault=in_vault,
        origins=origins,
        stage=memory.stage if memory else "new",
        domains=domains,
        fields=fields,
        tier=_tier(title, fields, desk),
        study_desk=desk.kind if desk else None,
        study_desk_order=desk.order if desk else None,
        times_asked=len(questions),
        last_asked=questions[-1].timestamp if questions else None,
        recent_questions=[q.question for q in reversed(questions)][:RECENT_QUESTIONS],
        conceptual_understanding=memory.conceptual_understanding if memory else None,
        observation_count=memory.observation_count if memory else 0,
        stability_days=memory.stability_days if memory else None,
        recall_now=memory.recall_now if memory else None,
        next_review=memory.next_review if memory else None,
        items=len(items),
        items_due=sum(1 for item in items if item.due),
    )


def _tier(title: str, fields: list[str], desk: StudyDeskEntry | None) -> str:
    """decisions.md #92 step 4: the learner chose to capture a Study Desk
    topic, so with no field of its own it counts as normal, not unfiled;
    an explicit ignore still wins."""
    tier = topic_tier(title, fields)
    return "normal" if tier == "unfiled" and desk else tier
