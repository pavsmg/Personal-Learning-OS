import shutil
import subprocess

import pytest

from learning_os.retrieval.freshness import per_vault_version, vault_version
from learning_os.retrieval.index import get_vault_index

COMMIT_A = "a" * 40
COMMIT_B = "b" * 40


def _fake_git(vault, head="ref: refs/heads/main", ref=COMMIT_A, packed=None):
    git = vault / ".git"
    (git / "refs" / "heads").mkdir(parents=True, exist_ok=True)
    (git / "HEAD").write_text(head + "\n", encoding="utf-8")
    if ref is not None:
        (git / "refs" / "heads" / "main").write_text(ref + "\n", encoding="utf-8")
    if packed is not None:
        (git / "packed-refs").write_text(packed, encoding="utf-8")


def test_no_git_means_no_version(tmp_path):
    assert vault_version(tmp_path) is None


def test_version_from_a_loose_ref(tmp_path):
    _fake_git(tmp_path)
    assert vault_version(tmp_path) == COMMIT_A


def test_version_from_packed_refs(tmp_path):
    _fake_git(tmp_path, ref=None, packed=f"# pack-refs with: peeled\n{COMMIT_B} refs/heads/main\n")
    assert vault_version(tmp_path) == COMMIT_B


def test_version_of_a_detached_head(tmp_path):
    _fake_git(tmp_path, head=COMMIT_B, ref=None)
    assert vault_version(tmp_path) == COMMIT_B


def test_cache_is_rebuilt_only_when_the_commit_changes(tmp_path):
    calls = []
    get = per_vault_version(lambda path: calls.append(path) or len(calls))
    _fake_git(tmp_path)

    assert get(tmp_path) == 1
    assert get(tmp_path) == 1  # same commit: cached
    _fake_git(tmp_path, ref=COMMIT_B)
    assert get(tmp_path) == 2  # new commit: rebuilt
    get.cache_clear()
    assert get(tmp_path) == 3


def test_without_git_the_cache_lives_as_before(tmp_path):
    calls = []
    get = per_vault_version(lambda path: calls.append(path) or len(calls))
    assert get(tmp_path) == get(tmp_path) == 1


@pytest.mark.skipif(shutil.which("git") is None, reason="needs git")
def test_a_pulled_note_is_searchable_without_a_restart(tmp_path):
    def git(*args):
        subprocess.run(["git", "-C", str(tmp_path), *args], check=True, capture_output=True)

    git("init", "-q", "-b", "main")
    git("config", "user.email", "t@example.com")
    git("config", "user.name", "t")
    (tmp_path / "Gradient descent.md").write_text("optimization\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-q", "-m", "one")
    assert get_vault_index(tmp_path).get("Backpropagation") is None

    (tmp_path / "Backpropagation.md").write_text("chain rule\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-q", "-m", "two")
    assert get_vault_index(tmp_path).get("Backpropagation") is not None
