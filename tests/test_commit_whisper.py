from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from click.testing import CliRunner

from commit_whisper.cli import main
from commit_whisper.core import (
    build_commit_message,
    classify_file,
    infer_commit_type,
    infer_scope,
    message_from_diff,
    parse_unified_diff,
    summarize_change,
)

ROOT = Path(__file__).resolve().parents[1]


def diff_for(path: str, added: int, removed: int) -> str:
    lines = [f"diff --git a/{path} b/{path}", f"--- a/{path}", f"+++ b/{path}"]
    lines += ["+new line"] * added
    lines += ["-old line"] * removed
    return "\n".join(lines)


def init_repo(path: Path) -> Path:
    path.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(path)], check=True)
    subprocess.run(["git", "-C", str(path), "config", "user.email", "test@example.com"], check=True)
    subprocess.run(["git", "-C", str(path), "config", "user.name", "Tester"], check=True)
    return path


def stage(repo: Path, relative: str, content: str) -> None:
    target = repo / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", relative], check=True)


def test_classify_dependency_files_before_docs_or_config():
    assert classify_file("requirements.txt") == "deps"
    assert classify_file("requirements-dev.txt") == "deps"
    assert classify_file("pyproject.toml") == "deps"
    assert classify_file("poetry.lock") == "deps"


def test_classify_docs_test_config_source_chore():
    assert classify_file("README.md") == "docs"
    assert classify_file("docs/guide.rst") == "docs"
    assert classify_file("tests/test_app.py") == "test"
    assert classify_file("app/contest.py") == "source"
    assert classify_file("config/settings.yaml") == "config"
    assert classify_file("app/main.py") == "source"
    assert classify_file("assets/logo.svg") == "chore"


def test_parse_diff_counts_lines():
    changes = parse_unified_diff(diff_for("src/app.py", 3, 1))
    assert len(changes) == 1
    assert changes[0].path == "src/app.py"
    assert changes[0].added == 3
    assert changes[0].removed == 1


def test_parse_deleted_file_uses_old_path():
    diff = "\n".join(
        [
            "diff --git a/old.py b/old.py",
            "--- a/old.py",
            "+++ /dev/null",
            "-print('old')",
        ]
    )
    changes = parse_unified_diff(diff)
    assert changes[0].path == "old.py"
    assert changes[0].removed == 1


def test_infer_commit_types():
    assert infer_commit_type(parse_unified_diff(diff_for("README.md", 4, 0))) == "docs"
    assert infer_commit_type(parse_unified_diff(diff_for("core/engine.py", 5, 0))) == "feat"
    assert infer_commit_type(parse_unified_diff(diff_for("core/engine.py", 1, 5))) == "refactor"
    assert infer_commit_type(parse_unified_diff(diff_for("tests/test_x.py", 3, 0))) == "test"
    assert infer_commit_type(parse_unified_diff(diff_for("requirements.txt", 1, 1))) == "chore"


def test_source_change_wins_over_docs_in_mixed_commit():
    mixed = diff_for("README.md", 2, 0) + "\n" + diff_for("app/main.py", 2, 0)
    assert infer_commit_type(parse_unified_diff(mixed)) == "feat"
    assert summarize_change(parse_unified_diff(mixed)) == "update source code"


def test_infer_scope():
    same = parse_unified_diff(diff_for("src/a.py", 1, 0) + "\n" + diff_for("src/b.py", 1, 0))
    assert infer_scope(same) == "src"
    mixed = parse_unified_diff(diff_for("src/a.py", 1, 0) + "\n" + diff_for("docs/b.md", 1, 0))
    assert infer_scope(mixed) is None
    assert infer_scope(parse_unified_diff(diff_for("root.py", 1, 0))) is None


def test_build_commit_message_with_scope():
    assert build_commit_message("feat", "engine", "update source code") == "feat(engine): update source code"
    assert build_commit_message("docs", None, "update documentation") == "docs: update documentation"


def test_english_message_from_diff():
    message = message_from_diff(diff_for("README.md", 2, 1))
    assert message == "docs: update documentation"


def test_chinese_message_from_diff_docs_and_source():
    assert message_from_diff(diff_for("README.md", 2, 1), lang="zh") == "docs: 更新文档"
    assert (
        message_from_diff(diff_for("app/main.py", 5, 0), lang="zh")
        == "feat(app): 更新源代码"
    )
    assert (
        message_from_diff(diff_for("app/main.py", 0, 3), lang="zh")
        == "refactor(app): 更新源代码"
    )


def test_empty_diff_defaults_and_invalid_language():
    assert message_from_diff("", lang="en") == "chore: update staged changes"
    assert message_from_diff("", lang="zh") == "chore: 更新暂存改动"
    try:
        message_from_diff(diff_for("README.md", 1, 0), lang="fr")
    except ValueError as exc:
        assert "unsupported language" in str(exc)
    else:
        raise AssertionError("unsupported language should fail")


def test_cli_message_on_real_git_repo_english(tmp_path: Path):
    repo = init_repo(tmp_path / "repo")
    stage(repo, "README.md", "# Demo")
    result = CliRunner().invoke(main, ["message", "--repo", str(repo)])
    assert result.exit_code == 0, result.output
    assert result.output.strip() == "docs: update documentation"


def test_cli_message_chinese_lang_option(tmp_path: Path):
    repo = init_repo(tmp_path / "repo")
    stage(repo, "app/main.py", "print('你好')")
    result = CliRunner().invoke(main, ["message", "--repo", str(repo), "--lang", "zh"])
    assert result.exit_code == 0, result.output
    assert result.output.strip() == "feat(app): 更新源代码"


def test_cli_message_zh_shortcut(tmp_path: Path):
    repo = init_repo(tmp_path / "repo")
    stage(repo, "requirements.txt", "click>=8.1,<9")
    result = CliRunner().invoke(main, ["message", "--repo", str(repo), "--zh"])
    assert result.exit_code == 0, result.output
    assert result.output.strip() == "chore: 更新依赖"


def test_cli_message_empty_staging(tmp_path: Path):
    repo = init_repo(tmp_path / "repo")
    result = CliRunner().invoke(main, ["message", "--repo", str(repo)])
    assert result.exit_code != 0
    assert "no staged changes" in result.output


def test_cli_invalid_language_rejected(tmp_path: Path):
    repo = init_repo(tmp_path / "repo")
    stage(repo, "README.md", "# Demo")
    result = CliRunner().invoke(main, ["message", "--repo", str(repo), "--lang", "fr"])
    assert result.exit_code != 0
    assert "fr" in result.output


def test_help_and_module_entry():
    result = CliRunner().invoke(main, ["--help"])
    assert result.exit_code == 0
    assert "Conventional Commit" in result.output
    run = subprocess.run(
        [sys.executable, "-W", "error::RuntimeWarning", "-m", "commit_whisper", "--help"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert run.returncode == 0, run.stderr
    assert "message" in run.stdout
    run = subprocess.run(
        [sys.executable, "-W", "error::RuntimeWarning", "-m", "commit_whisper", "message", "--help"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert run.returncode == 0, run.stderr
    assert "--zh" in run.stdout
