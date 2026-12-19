"""decisions.md #88: cached vault data is rebuilt when the vault moves to a new commit.

The vault index, the knowledge tree and the syllabus index are built once
and cached, keyed by the vault's path. A harness's stdio server lives for
one session, so that never mattered; the HTTP server on the home server
lives for weeks while its vault clone is pulled every few minutes, and
would keep serving the vault as it was when it started.

So the caches are also keyed by the vault's git HEAD commit, read straight
from `.git` (no git binary needed, the MCP image has none). A vault that
isn't a git checkout has no version, and its cache lives as long as the
process, as before.
"""

from __future__ import annotations

import functools
from pathlib import Path
from typing import Callable, TypeVar

T = TypeVar("T")


def vault_version(vault_path: Path) -> str | None:
    """The commit the vault's HEAD points to, or None when it isn't a git checkout."""
    git = vault_path / ".git"
    try:
        head = (git / "HEAD").read_text(encoding="utf-8").strip()
    except OSError:
        return None
    if not head.startswith("ref: "):
        return head or None  # detached HEAD: the commit itself
    ref = head.removeprefix("ref: ")
    try:
        return (git / ref).read_text(encoding="utf-8").strip() or None
    except OSError:
        pass
    try:
        for line in (git / "packed-refs").read_text(encoding="utf-8").splitlines():
            commit, _, name = line.partition(" ")
            if name == ref:
                return commit
    except OSError:
        pass
    return None


def per_vault_version(build: Callable[[Path], T]) -> Callable[[Path], T]:
    """Cache `build(vault_path)` until the vault's commit changes. Keeps one
    entry, so an old index is dropped instead of piling up in memory; has
    `cache_clear()` like `functools.lru_cache`."""

    @functools.lru_cache(maxsize=1)
    def cached(vault_path: Path, version: str | None) -> T:
        return build(vault_path)

    @functools.wraps(build)
    def get(vault_path: Path) -> T:
        return cached(vault_path, vault_version(vault_path))

    get.cache_clear = cached.cache_clear  # type: ignore[attr-defined]
    return get
