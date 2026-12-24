from learning_os.config import get_settings
from learning_os.retrieval.index import get_vault_index
from learning_os.retrieval.loader import load_vault
from learning_os.retrieval.models import Note, NoteSummary
from learning_os.retrieval.relations import Coverage, Ranked, RelationGraph
from learning_os.retrieval.vault_rules import load_vault_rules


def search_notes(query: str, limit: int = 10) -> list[NoteSummary]:
    return get_vault_index(get_settings().vault_path).search(query, limit=limit)


def get_note(title: str) -> Note | None:
    return get_vault_index(get_settings().vault_path).get(title)


def all_notes() -> list[Note]:
    return get_vault_index(get_settings().vault_path).notes()


def related_notes(title: str) -> list[NoteSummary]:
    return get_vault_index(get_settings().vault_path).related(title)


def concept_importance(title: str) -> int:
    return get_vault_index(get_settings().vault_path).importance(title)


def most_important_notes(limit: int = 20) -> list[NoteSummary]:
    return get_vault_index(get_settings().vault_path).most_important(limit=limit)


def get_relation_graph() -> RelationGraph:
    """decisions.md #62: the typed-relation layer over the same vault the
    rest of this module reads. Separate from `VaultIndex` on purpose --
    that one answers questions about text and untyped links, this one
    about declared relations, and neither should grow into the other."""
    vault_path = get_settings().vault_path
    # decisions.md #69: the vocabulary comes from the vault's own rules file.
    return RelationGraph.from_notes(load_vault(vault_path), load_vault_rules(vault_path).vocabulary)


def foundational_concepts(limit: int = 20) -> tuple[list[Ranked], Coverage]:
    """Notes ranked by how many others transitively require them.

    Returns its own coverage alongside the ranking: this reads only the
    typed layer, which is a small fraction of the vault, and a bare list
    would read as if it ranked everything. Callers that need whole-vault
    coverage want `most_important_notes` instead, which is blind to
    relation types but sees every note.
    """
    return get_relation_graph().foundational(limit=limit)
