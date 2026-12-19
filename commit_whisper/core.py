"""Classify staged unified diffs and build Conventional Commit messages.

Pure functions only: git subprocess handling lives in :mod:`commit_whisper.cli`.
"""
from __future__ import annotations

from dataclasses import dataclass

SUPPORTED_LANGUAGES = {"en", "zh"}

SUMMARY_LABELS = {
    "en": {
        "none": "update staged changes",
        "docs": "update documentation",
        "test": "add or update tests",
        "source": "update source code",
        "config": "update configuration",
        "deps": "update dependencies",
        "chore": "apply chore changes",
    },
    "zh": {
        "none": "更新暂存改动",
        "docs": "更新文档",
        "test": "新增或更新测试",
        "source": "更新源代码",
        "config": "更新配置",
        "deps": "更新依赖",
        "chore": "执行杂项变更",
    },
}


@dataclass
class FileChange:
    path: str
    added: int = 0
    removed: int = 0


def classify_file(path: str) -> str:
    """Classify a repository path into a commit-relevant category."""
    normalized = path.replace("\\", "/").lower()
    basename = normalized.rsplit("/", 1)[-1]
    if (
        basename in {"requirements.txt", "pyproject.toml", "poetry.lock", "pipfile", "pipfile.lock"}
        or basename.endswith(".lock")
        or basename.startswith("requirements-")
        and basename.endswith(".txt")
    ):
        return "deps"
    if normalized.endswith((".md", ".rst", ".txt")) or "/docs/" in f"/{normalized}":
        return "docs"
    parts = normalized.split("/")
    if (
        any(part in {"test", "tests"} for part in parts[:-1])
        or basename.startswith("test_")
        or basename.endswith("_test.py")
    ):
        return "test"
    if normalized.endswith((".toml", ".yaml", ".yml", ".json", ".ini", ".cfg")):
        return "config"
    if normalized.endswith(".py"):
        return "source"
    return "chore"


def parse_unified_diff(diff: str) -> list[FileChange]:
    """Parse file paths and added/removed line counts from ``git diff`` text."""
    changes: list[FileChange] = []
    current: FileChange | None = None
    pending_old: str | None = None
    for line in diff.splitlines():
        if line.startswith("--- a/"):
            pending_old = line[6:].strip()
            continue
        if line.startswith("--- /dev/null"):
            pending_old = None
            continue
        if line.startswith("+++ "):
            target = line[4:].strip()
            if target == "/dev/null":
                path = pending_old or "deleted-file"
            elif target.startswith("b/"):
                path = target[2:]
            else:
                path = target
            current = FileChange(path=path)
            changes.append(current)
            pending_old = None
            continue
        if current is None:
            continue
        if line.startswith("+") and not line.startswith("+++"):
            current.added += 1
        elif line.startswith("-") and not line.startswith("---"):
            current.removed += 1
    return changes


def infer_commit_type(changes: list[FileChange]) -> str:
    types = [classify_file(change.path) for change in changes]
    if "source" in types:
        added = sum(change.added for change in changes)
        removed = sum(change.removed for change in changes)
        return "refactor" if removed > added else "feat"
    if "test" in types:
        return "test"
    if "deps" in types or "config" in types:
        return "chore"
    if "docs" in types:
        return "docs"
    return "chore"


def infer_scope(changes: list[FileChange]) -> str | None:
    if not changes:
        return None
    first = changes[0].path.split("/")[0]
    if all(change.path.split("/")[0] == first for change in changes):
        return first if "/" in changes[0].path else None
    return None


def _primary_category(changes: list[FileChange]) -> str | None:
    if not changes:
        return None
    types = {classify_file(change.path) for change in changes}
    for category in ("source", "test", "deps", "config", "docs"):
        if category in types:
            return category
    return "chore"


def summarize_change(changes: list[FileChange], lang: str = "en") -> str:
    """Return a short subject line in English or Simplified Chinese."""
    if lang not in SUPPORTED_LANGUAGES:
        raise ValueError(f"unsupported language: {lang}")
    category = _primary_category(changes)
    labels = SUMMARY_LABELS[lang]
    return labels[category or "none"]


def build_commit_message(commit_type: str, scope: str | None, summary: str) -> str:
    scope_part = f"({scope})" if scope else ""
    return f"{commit_type}{scope_part}: {summary}"


def message_from_diff(diff: str, lang: str = "en") -> str:
    """Build a Conventional Commit subject from unified diff text."""
    if lang not in SUPPORTED_LANGUAGES:
        raise ValueError(f"unsupported language: {lang}")
    changes = parse_unified_diff(diff)
    commit_type = infer_commit_type(changes)
    scope = infer_scope(changes)
    summary = summarize_change(changes, lang=lang)
    return build_commit_message(commit_type, scope, summary)
