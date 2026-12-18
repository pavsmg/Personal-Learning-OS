"""decisions.md #81: Language-Lab's MISTAKES.md entries are error
patterns, imported as such (area = the language). The old import wrote
each one into `mistakes` as a fake concept; those rows are removed here as
their patterns arrive."""

from learning_os.language.loader import language_dir, parse_mistakes
from learning_os.language.service import LANGUAGES
from learning_os.mistakes import store
from learning_os.mistakes.pattern_import import import_patterns

SOURCE = "language-lab"


def import_language_mistakes(language: str) -> int:
    """Imports one language's patterns; returns how many were new."""
    mistakes_path = language_dir(language) / "MISTAKES.md"
    if not mistakes_path.exists():
        return 0
    text = mistakes_path.read_text(encoding="utf-8")
    area = language.lower()
    created = import_patterns(text, area, SOURCE)
    store.delete_mistakes(area, [entry.pattern for entry in parse_mistakes(text)] + created)
    return len(created)


def import_all_languages() -> dict[str, int]:
    return {language: import_language_mistakes(language) for language in LANGUAGES}
