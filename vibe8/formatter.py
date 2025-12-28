"""The VibeFormatter - AI-powered code formatting.

Every. Single. Token. Gets. Its. Own. API. Call.
"""

from __future__ import annotations

import io
import json
import tokenize
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from vibe8.client import VibeClient


@dataclass
class FormattingDecision:
    """A formatting decision for a single token.

    Attributes:
        token: The token string.
        leading_space: Whitespace to insert before the token.
        trailing_newlines: Number of newlines after the token.
        reasoning: Model's explanation for this decision.
    """

    token: str
    leading_space: str
    trailing_newlines: int
    reasoning: str


SPACING_PROMPT = """You are a code formatting expert. Your job is to decide the EXACT spacing for a single token in Python code.

You will receive:
- The token to format
- The previous token (for context)
- The next token (for context)
- The line so far

Respond with JSON:
{
    "leading_spaces": <number of spaces before this token, 0-8>,
    "trailing_newlines": <number of newlines after this token, 0-2>,
    "reasoning": "<brief explanation of your decision>"
}

Consider:
- PEP 8 guidelines (but feel free to interpret creatively)
- The emotional flow of the line
- Breathing room for complex expressions
- The token's need for personal space

Remember: formatting is not about rules, it's about FEELING.
"""

INDENT_PROMPT = """You are deciding the indentation level for a line of Python code.

Context:
- Previous line: {prev_line}
- Current line content: {current_line}
- Current nesting depth (based on colons/blocks): {depth}

How many spaces should this line be indented? Respond with JSON:
{{
    "spaces": <number, typically 0, 4, 8, 12, etc. but you decide>,
    "reasoning": "<why this indentation feels right>"
}}

The standard is 4 spaces per level, but maybe this line needs more breathing room. Or less. Trust your instincts.
"""


class VibeFormatter:
    """AI-powered code formatter.

    Makes one API call per token for spacing decisions.
    Makes one API call per line for indentation decisions.
    Embraces non-determinism as a feature.

    Attributes:
        client: The VibeClient for API calls.
        chaos_mode: If True, use maximum temperature.
    """

    def __init__(
        self,
        client: VibeClient | None = None,
        *,
        chaos_mode: bool = False,
    ) -> None:
        """Initialize the formatter.

        Args:
            client: VibeClient instance. Creates one if not provided.
            chaos_mode: Enable maximum non-determinism (temperature=1.5).
        """
        self.client = client or VibeClient()
        self.chaos_mode = chaos_mode

        if chaos_mode:
            self.client.temperature = 1.5

    def format(self, code: str) -> str:
        """Format the provided code.

        Warning: This makes approximately N API calls where N is the
        number of tokens in the code. Budget accordingly.

        Args:
            code: Python source code to format.

        Returns:
            Formatted code string.
        """
        try:
            tokens = list(tokenize.generate_tokens(io.StringIO(code).readline))
        except tokenize.TokenizeError:
            return self._format_unparseable(code)

        formatted_lines: list[str] = []
        current_line: list[str] = []

        for i, token in enumerate(tokens):
            tok_type, tok_string, _start, _end, _line = token

            # Skip ENCODING, ENDMARKER, and empty tokens
            if tok_type in (tokenize.ENCODING, tokenize.ENDMARKER):
                continue

            if not tok_string.strip():
                if tok_type in (tokenize.NEWLINE, tokenize.NL):
                    self._commit_line(formatted_lines, current_line)
                    current_line = []
                continue

            # Get context for spacing decision
            prev_token = tokens[i - 1] if i > 0 else None
            next_token = tokens[i + 1] if i < len(tokens) - 1 else None

            decision = self._decide_spacing(
                token=tok_string,
                prev_token=prev_token[1] if prev_token else "",
                next_token=next_token[1] if next_token else "",
                line_so_far="".join(current_line),
            )

            current_line.append(decision.leading_space + tok_string)

            for _ in range(decision.trailing_newlines):
                self._commit_line(formatted_lines, current_line)
                current_line = []

        # Commit any remaining content
        if current_line:
            self._commit_line(formatted_lines, current_line)

        return "\n".join(formatted_lines)

    def format_file(self, filepath: str | Path) -> str:
        """Format a file by path.

        Args:
            filepath: Path to the Python file.

        Returns:
            Formatted code string.
        """
        path = Path(filepath)
        code = path.read_text()
        return self.format(code)

    def format_file_in_place(self, filepath: str | Path) -> None:
        """Format a file and overwrite it.

        Args:
            filepath: Path to the Python file to format in place.
        """
        path = Path(filepath)
        formatted = self.format_file(path)
        path.write_text(formatted)

    def _commit_line(
        self,
        formatted_lines: list[str],
        current_line: list[str],
    ) -> None:
        """Commit the current line with proper indentation.

        Args:
            formatted_lines: List of already formatted lines.
            current_line: List of tokens for the current line.
        """
        if not current_line:
            formatted_lines.append("")
            return

        line_content = "".join(current_line)
        indent = self._decide_indentation(
            prev_line=formatted_lines[-1] if formatted_lines else "",
            current_line=line_content,
            depth=self._estimate_depth(formatted_lines),
        )
        formatted_lines.append(" " * indent + line_content)

    def _decide_spacing(
        self,
        token: str,
        prev_token: str,
        next_token: str,
        line_so_far: str,
    ) -> FormattingDecision:
        """Make an API call to decide spacing for a single token.

        Args:
            token: The token to format.
            prev_token: The previous token string.
            next_token: The next token string.
            line_so_far: Content of the line so far.

        Returns:
            FormattingDecision with spacing details.
        """
        response = self.client.complete(
            system=SPACING_PROMPT,
            user=f"""Decide spacing for this token:
Token: {token!r}
Previous token: {prev_token!r}
Next token: {next_token!r}
Line so far: {line_so_far!r}""",
        )

        data = self._extract_json(response)
        if data:
            leading = " " * min(data.get("leading_spaces", 0), 8)
            trailing = min(data.get("trailing_newlines", 0), 2)
            reasoning = data.get("reasoning", "Vibes")

            return FormattingDecision(
                token=token,
                leading_space=leading,
                trailing_newlines=trailing,
                reasoning=reasoning,
            )

        # Default: single space if there's a previous token
        return FormattingDecision(
            token=token,
            leading_space=" " if prev_token else "",
            trailing_newlines=0,
            reasoning="Failed to parse, using defaults",
        )

    def _decide_indentation(
        self,
        prev_line: str,
        current_line: str,
        depth: int,
    ) -> int:
        """Make an API call to decide indentation for a line.

        Args:
            prev_line: The previous line content.
            current_line: The current line content (without indentation).
            depth: Estimated nesting depth.

        Returns:
            Number of spaces for indentation.
        """
        response = self.client.complete(
            system=INDENT_PROMPT.format(
                prev_line=repr(prev_line),
                current_line=repr(current_line),
                depth=depth,
            ),
            user="Decide the indentation.",
        )

        data = self._extract_json(response)
        if data:
            return min(data.get("spaces", depth * 4), 32)

        return depth * 4

    def _estimate_depth(self, lines: list[str]) -> int:
        """Estimate nesting depth based on colons and structure.

        Args:
            lines: List of already formatted lines.

        Returns:
            Estimated nesting depth.
        """
        depth = 0
        for line in lines:
            stripped = line.strip()
            if stripped.endswith(":"):
                depth += 1
        return max(depth, 0)

    def _extract_json(self, response: str) -> dict[str, Any] | None:
        """Extract JSON from a model response.

        Args:
            response: Raw response that may contain JSON in code blocks.

        Returns:
            Parsed JSON dictionary or None if parsing fails.
        """
        if "```json" in response:
            response = response.split("```json")[1].split("```")[0]
        elif "```" in response:
            response = response.split("```")[1].split("```")[0]

        try:
            return json.loads(response.strip())
        except json.JSONDecodeError:
            return None

    def _format_unparseable(self, code: str) -> str:
        """Handle code that fails to tokenize.

        Args:
            code: Invalid Python code.

        Returns:
            Model's attempt at fixing and formatting the code.
        """
        response = self.client.complete(
            system=(
                "You are a Python code formatter. The provided code failed to parse. "
                "Reformat it to be valid Python while preserving the apparent intent. "
                "Return ONLY the formatted code, no explanation."
            ),
            user=f"Fix and format this code:\n\n{code}",
        )

        # Strip markdown code blocks if present
        if "```python" in response:
            response = response.split("```python")[1].split("```")[0]
        elif "```" in response:
            response = response.split("```")[1].split("```")[0]

        return response.strip()
