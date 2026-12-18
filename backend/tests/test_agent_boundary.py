"""decisions.md #76-#78: the backend never calls a model, and every client
tutors from the one tutor skill."""

import ast
from pathlib import Path

import learning_os
from learning_os.clients.grading_prompt import build_grading_prompt
from learning_os.clients.skill import SKILL_DIR
from learning_os.clients.tutor_prompt import build_system_prompt
from learning_os.sessions.models import SessionPlan

PACKAGE = Path(learning_os.__file__).parent


def _imports(path: Path) -> set[str]:
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
    return names


def test_no_backend_module_imports_a_client_or_a_model_sdk():
    offenders = {}
    for path in PACKAGE.rglob("*.py"):
        if "clients" in path.relative_to(PACKAGE).parts:
            continue
        bad = {
            name
            for name in _imports(path)
            if name.startswith("learning_os.clients") or name.split(".")[0] in {"openai", "anthropic"}
        }
        if bad:
            offenders[str(path.relative_to(PACKAGE))] = sorted(bad)

    assert offenders == {}


def test_the_skill_has_its_entry_point_and_references():
    assert (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8").startswith("---\nname: learning-os-tutor\n")
    for name in ("tutoring.md", "grading.md", "career.md"):
        assert (SKILL_DIR / "references" / name).is_file()


def test_the_clients_tutor_and_grade_from_the_skill():
    plan = SessionPlan(
        session_id="s",
        domain="classical-ml",
        objective="Review Gradient descent",
        concepts=["Gradient descent"],
        target_difficulty="foundational",
        expected_duration_minutes=15,
    )
    rules = (SKILL_DIR / "references" / "tutoring.md").read_text(encoding="utf-8").strip()
    rubric = (SKILL_DIR / "references" / "grading.md").read_text(encoding="utf-8").strip()

    assert rules in build_system_prompt(plan)
    assert rubric in build_grading_prompt("classical-ml", ["Gradient descent"], "...")
