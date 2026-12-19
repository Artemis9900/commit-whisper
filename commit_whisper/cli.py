"""Command-line interface for commit-whisper."""
from __future__ import annotations

import subprocess
from pathlib import Path

import click

from .core import message_from_diff


def _staged_diff(repo: Path) -> str:
    command = ["git", "-C", str(repo), "diff", "--cached", "--no-color", "--no-ext-diff"]
    try:
        result = subprocess.run(command, capture_output=True, text=True, check=True)
    except FileNotFoundError as exc:
        raise click.ClickException("git executable not found") from exc
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or "git diff failed").strip()
        raise click.ClickException(detail) from exc
    return result.stdout


@click.group()
def main() -> None:
    """Generate Conventional Commit messages from staged Git changes."""


@main.command("message")
@click.option(
    "--repo",
    "repo_path",
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    default=".",
    show_default=True,
    help="Path to the git repository.",
)
@click.option(
    "--lang",
    type=click.Choice(["en", "zh"]),
    default="en",
    show_default=True,
    help="Subject language: en or zh.",
)
@click.option("--zh", is_flag=True, help="Shortcut for --lang zh (Chinese subject).")
def message_command(repo_path: Path, lang: str, zh: bool) -> None:
    """Print a conventional commit message for staged changes in REPO."""
    if zh:
        lang = "zh"
    diff = _staged_diff(repo_path)
    if not diff.strip():
        raise click.ClickException("no staged changes found")
    click.echo(message_from_diff(diff, lang=lang))


if __name__ == "__main__":  # pragma: no cover
    main()
