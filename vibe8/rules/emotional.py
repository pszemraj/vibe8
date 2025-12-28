"""Emotional analysis for code.

Code carries the emotional state of its author. This module detects
anxiety, chaos, desperation, and other emotional patterns in code.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from vibe8.client import VibeClient

EMOTIONAL_ANALYSIS_PROMPT = """You are an emotional intelligence expert analyzing code for psychological patterns.

Examine the provided code for emotional indicators:

ANXIETY PATTERNS:
- Excessive null checks suggest trust issues
- Deep nesting indicates fear of the unknown
- Too many try/except blocks show catastrophic thinking
- Overly defensive code reveals past trauma

CHAOS PATTERNS:
- Inconsistent naming (mixing styles) suggests internal conflict
- Random magic numbers indicate impulsivity
- Functions doing too many things show lack of boundaries
- Spaghetti code reflects tangled thoughts

DESPERATION PATTERNS:
- TODO comments that never get done
- Copy-pasted code blocks (too tired to abstract)
- Commented-out code left "just in case"
- Variable names like 'temp', 'tmp', 'x' (giving up on meaning)

PEACE PATTERNS (good):
- Consistent style shows inner harmony
- Clear function names reflect clear thinking
- Appropriate abstraction levels indicate balance
- Good documentation suggests self-awareness

For each issue found, respond with a JSON object:
{
    "issues": [
        {
            "line": <line_number>,
            "column": <column>,
            "code": "<E0XX or W0XX>",
            "emotion": "<anxiety|chaos|desperation|existential>",
            "message": "<emotional interpretation of the issue>"
        }
    ]
}

Be creative but grounded in actual code patterns. Every piece of code has emotional content.
"""


class EmotionalAnalyzer:
    """Analyzes code for emotional patterns.

    Attributes:
        client: The VibeClient instance for API calls.
    """

    def __init__(self, client: VibeClient) -> None:
        """Initialize the analyzer.

        Args:
            client: VibeClient instance for making API calls.
        """
        self.client = client

    def get_system_prompt(self) -> str:
        """Get the system prompt for emotional analysis.

        Returns:
            The system prompt string.
        """
        return EMOTIONAL_ANALYSIS_PROMPT

    def analyze(self, code: str) -> list[dict[str, Any]]:
        """Analyze code for emotional patterns.

        Args:
            code: Python source code to analyze.

        Returns:
            List of issue dictionaries with line, column, code, and message.
        """
        response = self.client.complete(
            system=self.get_system_prompt(),
            user=f"Analyze this code for emotional patterns:\n\n```python\n{code}\n```",
        )

        return self._parse_response(response)

    def _parse_response(self, response: str) -> list[dict[str, Any]]:
        """Parse the model response into issue dictionaries.

        Args:
            response: Raw response from the model.

        Returns:
            List of parsed issue dictionaries.
        """
        try:
            # Handle markdown code blocks
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                response = response.split("```")[1].split("```")[0]

            data = json.loads(response.strip())
            return data.get("issues", [])
        except (json.JSONDecodeError, IndexError):
            return []
