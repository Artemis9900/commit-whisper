"""commit_whisper: Conventional Commit messages from staged git diffs."""
from .core import (
    FileChange,
    build_commit_message,
    classify_file,
    infer_commit_type,
    infer_scope,
    message_from_diff,
    parse_unified_diff,
    summarize_change,
)

__all__ = [
    "FileChange",
    "build_commit_message",
    "classify_file",
    "infer_commit_type",
    "infer_scope",
    "message_from_diff",
    "parse_unified_diff",
    "summarize_change",
]
__version__ = "1.0.0"
