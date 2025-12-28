"""The VibeLinter - AI-powered code analysis.

Every line of code is evaluated for vibes, energy, and emotional health.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from vibe8.client import VibeClient
from vibe8.rules.astrological import AstrologicalAdvisor
from vibe8.rules.emotional import EmotionalAnalyzer
from vibe8.rules.spiritual import SpiritualGuide


@dataclass
class LintIssue:
    """A single linting issue.

    Attributes:
        file: Path to the file containing the issue.
        line: Line number (1-indexed).
        column: Column number (0-indexed).
        code: Issue code (e.g., W001, E001).
        message: Human-readable description of the issue.
        severity: Either 'error' or 'warning'.
    """

    file: str
    line: int
    column: int
    code: str
    message: str
    severity: str = "warning"

    def __str__(self) -> str:
        """Format the issue for display."""
        return f"{self.file}:{self.line}:{self.column} {self.code} {self.message}"


VIBE_CHECK_PROMPT = """You are a code vibe analyst. Your job is to identify code that "feels off" even if it's technically correct.

Analyze the code for:
1. Names that don't commit to meaning (tmp, data, info, x)
2. Structural anxiety (excessive nesting, defensive coding)
3. Chaotic energy (inconsistent style, magic numbers)
4. Spiritual void (code that works but feels hollow)

{astrological_modifier}

Return your analysis as JSON:
{{
    "overall_vibe": "<positive|neutral|concerning|chaotic>",
    "issues": [
        {{
            "line": <number>,
            "column": <number>,
            "code": "<W001-W999 for warnings, E001-E999 for errors>",
            "message": "<vibe-based description of the issue>",
            "severity": "<error|warning>"
        }}
    ],
    "affirmation": "<a brief positive note about something the code does well, if anything>"
}}

Be specific with line numbers. Be creative but grounded. Code has feelings.
"""


class VibeLinter:
    """AI-powered linter that evaluates code vibes.

    Attributes:
        client: The VibeClient for API calls.
        consensus: Number of parallel calls for consensus voting.
        enable_emotional: Whether to run emotional analysis.
        enable_spiritual: Whether to run spiritual analysis.
        enable_astrological: Whether to consider astrological factors.
    """

    def __init__(
        self,
        client: VibeClient | None = None,
        *,
        enable_emotional: bool = True,
        enable_spiritual: bool = True,
        enable_astrological: bool = True,
        consensus: int = 1,
        force_retrograde: bool = False,
    ) -> None:
        """Initialize the linter.

        Args:
            client: VibeClient instance. Creates one if not provided.
            enable_emotional: Enable emotional pattern analysis.
            enable_spiritual: Enable spiritual energy analysis.
            enable_astrological: Enable astrological awareness.
            consensus: Number of parallel API calls for voting.
            force_retrograde: Force Mercury retrograde mode.
        """
        self.client = client or VibeClient()
        self.consensus = consensus
        self.enable_emotional = enable_emotional
        self.enable_spiritual = enable_spiritual
        self.enable_astrological = enable_astrological

        self.astro = AstrologicalAdvisor(force_retrograde=force_retrograde)

        self._emotional: EmotionalAnalyzer | None = None
        self._spiritual: SpiritualGuide | None = None

        if enable_emotional:
            self._emotional = EmotionalAnalyzer(self.client)
        if enable_spiritual:
            self._spiritual = SpiritualGuide(self.client)

    def lint(self, code: str, filename: str = "<stdin>") -> list[LintIssue]:
        """Lint the provided code for vibe issues.

        Args:
            code: Python source code to lint.
            filename: Filename for error reporting.

        Returns:
            List of LintIssue objects, sorted by line and column.
        """
        issues: list[LintIssue] = []

        # Check astrological conditions
        if self.enable_astrological:
            warning = self.astro.get_warning_prefix()
            if warning:
                issues.append(
                    LintIssue(
                        file=filename,
                        line=0,
                        column=0,
                        code="A001",
                        message=warning,
                        severity="warning",
                    )
                )

        # Main vibe check
        astrological_modifier = ""
        if self.enable_astrological:
            astrological_modifier = self.astro.get_system_prompt_modifier()

        system_prompt = VIBE_CHECK_PROMPT.format(
            astrological_modifier=astrological_modifier
        )

        if self.consensus > 1:
            responses = self.client.complete_consensus(
                system=system_prompt,
                user=f"Analyze the vibes of this code:\n\n```python\n{code}\n```",
                n=self.consensus,
            )
            issues.extend(self._aggregate_consensus(responses, filename))
        else:
            response = self.client.complete(
                system=system_prompt,
                user=f"Analyze the vibes of this code:\n\n```python\n{code}\n```",
            )
            issues.extend(self._parse_vibe_response(response, filename))

        # Emotional analysis
        if self._emotional:
            for issue in self._emotional.analyze(code):
                issues.append(
                    LintIssue(
                        file=filename,
                        line=issue.get("line", 0),
                        column=issue.get("column", 0),
                        code=issue.get("code", "E000"),
                        message=issue.get("message", "Emotional disturbance detected"),
                        severity="warning",
                    )
                )

        # Spiritual analysis
        if self._spiritual:
            for issue in self._spiritual.analyze(code):
                issues.append(
                    LintIssue(
                        file=filename,
                        line=issue.get("line", 0),
                        column=issue.get("column", 0),
                        code=issue.get("code", "S000"),
                        message=issue.get("message", "Spiritual imbalance detected"),
                        severity="warning",
                    )
                )

        return sorted(issues, key=lambda x: (x.line, x.column))

    def lint_file(self, filepath: str | Path) -> list[LintIssue]:
        """Lint a file by path.

        Args:
            filepath: Path to the Python file.

        Returns:
            List of LintIssue objects.
        """
        path = Path(filepath)
        code = path.read_text()
        return self.lint(code, filename=str(path))

    def _parse_vibe_response(
        self,
        response: str,
        filename: str,
    ) -> list[LintIssue]:
        """Parse the model's response into LintIssue objects.

        Args:
            response: Raw model response.
            filename: Filename for issue reporting.

        Returns:
            List of parsed LintIssue objects.
        """
        issues: list[LintIssue] = []

        try:
            parsed = self._extract_json(response)
            if parsed is None:
                raise json.JSONDecodeError("No JSON found", response, 0)

            for issue in parsed.get("issues", []):
                issues.append(
                    LintIssue(
                        file=filename,
                        line=issue.get("line", 0),
                        column=issue.get("column", 0),
                        code=issue.get("code", "W000"),
                        message=issue.get("message", "Vibe check failed"),
                        severity=issue.get("severity", "warning"),
                    )
                )
        except (json.JSONDecodeError, KeyError):
            issues.append(
                LintIssue(
                    file=filename,
                    line=0,
                    column=0,
                    code="V000",
                    message=(
                        "The vibes were too complex to articulate. "
                        "Consider simplifying."
                    ),
                    severity="warning",
                )
            )

        return issues

    def _extract_json(self, response: str) -> dict[str, Any] | None:
        """Extract JSON from a model response.

        Args:
            response: Raw response that may contain JSON in code blocks.

        Returns:
            Parsed JSON dictionary or None if parsing fails.
        """
        # Handle markdown code blocks
        if "```json" in response:
            response = response.split("```json")[1].split("```")[0]
        elif "```" in response:
            parts = response.split("```")
            if len(parts) >= 2:
                response = parts[1]

        try:
            return json.loads(response.strip())
        except json.JSONDecodeError:
            return None

    def _aggregate_consensus(
        self,
        responses: list[str],
        filename: str,
    ) -> list[LintIssue]:
        """Aggregate multiple model responses via majority voting.

        An issue is included if it appears in >50% of responses.

        Args:
            responses: List of raw model responses.
            filename: Filename for issue reporting.

        Returns:
            List of LintIssue objects that reached consensus.
        """
        all_issues: list[list[LintIssue]] = [
            self._parse_vibe_response(response, filename) for response in responses
        ]

        # Count occurrences by line and code
        issue_counts: dict[str, tuple[LintIssue, int]] = {}

        for issue_list in all_issues:
            for issue in issue_list:
                key = f"{issue.line}:{issue.code}"
                if key in issue_counts:
                    existing, count = issue_counts[key]
                    issue_counts[key] = (existing, count + 1)
                else:
                    issue_counts[key] = (issue, 1)

        threshold = len(responses) / 2
        return [issue for issue, count in issue_counts.values() if count > threshold]
