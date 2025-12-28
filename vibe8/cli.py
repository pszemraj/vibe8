"""CLI for vibe8.

Usage:
    vibe8 lint file.py
    vibe8 format file.py
"""

from __future__ import annotations

import difflib
import json
import sys
from pathlib import Path
from typing import TYPE_CHECKING

import click
from rich.console import Console

from vibe8 import __version__
from vibe8.client import VibeClient
from vibe8.formatter import VibeFormatter
from vibe8.linter import VibeLinter

if TYPE_CHECKING:
    from vibe8.linter import LintIssue

console = Console()
err_console = Console(stderr=True)


@click.group()
@click.version_option(version=__version__)
def main() -> None:
    """Vibe8 - AI-powered Python linter and formatter.

    Every token deserves individual attention.
    """


@main.command()
@click.argument("files", nargs=-1, type=click.Path(exists=True))
@click.option("--model", default="gpt-4o-mini", help="Model to use for analysis")
@click.option(
    "--temperature",
    default=0.9,
    type=float,
    help="Model temperature (higher = more creative)",
)
@click.option(
    "--consensus",
    default=1,
    type=int,
    help="Number of parallel calls for voting (multiplies API cost)",
)
@click.option(
    "--retrograde-strict",
    is_flag=True,
    help="Force Mercury retrograde mode",
)
@click.option("--no-emotional", is_flag=True, help="Disable emotional analysis")
@click.option("--no-spiritual", is_flag=True, help="Disable spiritual analysis")
@click.option("--no-astrological", is_flag=True, help="Disable astrological awareness")
@click.option("--json", "output_json", is_flag=True, help="Output as JSON")
@click.option("--base-url", envvar="OPENAI_BASE_URL", help="API base URL")
@click.option("--api-key", envvar="OPENAI_API_KEY", help="API key")
def lint(
    files: tuple[str, ...],
    model: str,
    temperature: float,
    consensus: int,
    retrograde_strict: bool,
    no_emotional: bool,
    no_spiritual: bool,
    no_astrological: bool,
    output_json: bool,
    base_url: str | None,
    api_key: str | None,
) -> None:
    """Lint Python files for vibe issues."""
    if not files:
        if output_json:
            err_console.print("[red]Error:[/red] No files specified")
        else:
            console.print("[red]Error:[/red] No files specified")
        sys.exit(1)

    try:
        client = VibeClient(
            api_key=api_key,
            base_url=base_url,
            model=model,
            temperature=temperature,
        )
    except ValueError as e:
        if output_json:
            err_console.print(f"[red]Error:[/red] {e}")
        else:
            console.print(f"[red]Error:[/red] {e}")
        sys.exit(1)

    linter = VibeLinter(
        client=client,
        enable_emotional=not no_emotional,
        enable_spiritual=not no_spiritual,
        enable_astrological=not no_astrological,
        consensus=consensus,
        force_retrograde=retrograde_strict,
    )

    all_issues: list[LintIssue] = []
    errors: list[dict[str, str]] = []

    for file in files:
        path = Path(file)
        if path.suffix != ".py":
            if output_json:
                err_console.print(f"[yellow]Skipping non-Python file:[/yellow] {file}")
            else:
                console.print(f"[yellow]Skipping non-Python file:[/yellow] {file}")
            continue

        if output_json:
            err_console.print(f"[dim]Checking vibes:[/dim] {file}")
        else:
            console.print(f"[dim]Checking vibes:[/dim] {file}")

        try:
            issues = linter.lint_file(path)
            all_issues.extend(issues)
        except Exception as e:
            errors.append({"file": str(path), "message": str(e)})
            if output_json:
                err_console.print(f"[red]Error processing {file}:[/red] {e}")
            else:
                console.print(f"[red]Error processing {file}:[/red] {e}")

    if output_json:
        output = {
            "issues": [
                {
                    "file": i.file,
                    "line": i.line,
                    "column": i.column,
                    "code": i.code,
                    "message": i.message,
                    "severity": i.severity,
                }
                for i in all_issues
            ],
            "api_calls": client.call_count,
            "errors": errors,
        }
        sys.stdout.write(json.dumps(output))
        sys.stdout.write("\n")
    else:
        _print_issues(all_issues, client.call_count)
        if errors:
            console.print(
                f"[red]Could not read the vibes for {len(errors)} file(s).[/red]"
            )

    exit_code = 1 if errors or any(i.severity == "error" for i in all_issues) else 0
    sys.exit(exit_code)


def _print_issues(all_issues: list[LintIssue], call_count: int) -> None:
    """Print issues in human-readable format.

    Args:
        all_issues: List of LintIssue objects.
        call_count: Total API calls made.
    """
    if all_issues:
        console.print()
        for issue in all_issues:
            severity_color = "red" if issue.severity == "error" else "yellow"
            console.print(
                f"[{severity_color}]{issue.code}[/{severity_color}] "
                f"[dim]{issue.file}:{issue.line}:{issue.column}[/dim] "
                f"{issue.message}"
            )
        console.print()
        console.print(f"[dim]Found {len(all_issues)} vibe issues[/dim]")
    else:
        console.print("[green]Vibes are immaculate.[/green]")

    console.print(f"[dim]API calls: {call_count}[/dim]")


@main.command()
@click.argument("files", nargs=-1, type=click.Path(exists=True))
@click.option("--model", default="gpt-4o-mini", help="Model to use for formatting")
@click.option("--temperature", default=0.9, type=float, help="Model temperature")
@click.option(
    "--chaos",
    is_flag=True,
    help="Maximum non-determinism (temperature=1.5)",
)
@click.option("--in-place", "-i", is_flag=True, help="Modify files in place")
@click.option("--diff", is_flag=True, help="Show diff instead of formatted output")
@click.option("--base-url", envvar="OPENAI_BASE_URL", help="API base URL")
@click.option("--api-key", envvar="OPENAI_API_KEY", help="API key")
def format(
    files: tuple[str, ...],
    model: str,
    temperature: float,
    chaos: bool,
    in_place: bool,
    diff: bool,
    base_url: str | None,
    api_key: str | None,
) -> None:
    """Format Python files with AI-powered token-by-token decisions."""
    if not files:
        console.print("[red]Error:[/red] No files specified")
        sys.exit(1)

    try:
        client = VibeClient(
            api_key=api_key,
            base_url=base_url,
            model=model,
            temperature=temperature,
        )
    except ValueError as e:
        console.print(f"[red]Error:[/red] {e}")
        sys.exit(1)

    formatter = VibeFormatter(client=client, chaos_mode=chaos)
    had_errors = False

    for file in files:
        path = Path(file)
        if path.suffix != ".py":
            console.print(f"[yellow]Skipping non-Python file:[/yellow] {file}")
            continue

        console.print(f"[dim]Formatting (this may take a while):[/dim] {file}")

        try:
            original = path.read_text()
            formatted = formatter.format(original)

            if diff:
                _show_diff(original, formatted, file)
            elif in_place:
                path.write_text(formatted)
                console.print(f"[green]Formatted:[/green] {file}")
            else:
                console.print(formatted)

        except Exception as e:
            had_errors = True
            console.print(f"[red]Error processing {file}:[/red] {e}")

    console.print(f"[dim]API calls: {client.call_count}[/dim]")
    sys.exit(1 if had_errors else 0)


def _show_diff(original: str, formatted: str, filename: str) -> None:
    """Show unified diff between original and formatted code.

    Args:
        original: Original code content.
        formatted: Formatted code content.
        filename: Filename for diff headers.
    """
    diff_lines = difflib.unified_diff(
        original.splitlines(keepends=True),
        formatted.splitlines(keepends=True),
        fromfile=f"{filename} (original)",
        tofile=f"{filename} (vibed)",
    )
    console.print("".join(diff_lines))


@main.command()
def status() -> None:
    """Check current astrological conditions."""
    from vibe8.rules.astrological import AstrologicalAdvisor

    advisor = AstrologicalAdvisor()

    if advisor.is_mercury_retrograde():
        console.print("[red]Mercury is in retrograde.[/red]")
        console.print("Expect communication issues. Code carefully.")
        console.print(f"Strictness multiplier: {advisor.get_strictness_multiplier()}x")
    else:
        console.print("[green]Mercury is direct.[/green]")
        console.print("Conditions are favorable for coding.")


if __name__ == "__main__":
    main()
