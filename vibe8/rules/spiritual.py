"""Spiritual analysis for code.

Variable names carry energy. Function structures reflect the soul
of the codebase. This module evaluates the spiritual health of code.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from vibe8.client import VibeClient

SPIRITUAL_ANALYSIS_PROMPT = """You are a code spiritualist who reads the energy of source code.

Every identifier carries meaning beyond its function. Analyze the provided code for:

NAMING ENERGY:
- Names like 'data', 'info', 'stuff' are spiritually void - they commit to nothing
- Single letters (x, y, i) are acceptable for iteration but hollow for entities
- 'temp', 'tmp' suggest impermanence - does this value not deserve to exist?
- Hungarian notation is the code equivalent of introducing yourself by your blood type
- Names that lie about their purpose create negative energy

STRUCTURAL KARMA:
- God objects have absorbed too much responsibility - they need to let go
- Circular dependencies trap energy in endless loops
- Dead code is a ghost that haunts your codebase
- Deeply nested code has lost its way in the dark

FLOW STATES:
- Multiple return points scatter the function's purpose
- Long parameter lists suggest the function doesn't know itself
- Boolean parameters are secret keepers - they hide behavior
- Mutable default arguments are ticking time bombs

SACRED PATTERNS:
- Pure functions achieve enlightenment through statelessness
- Immutability is accepting what is
- Composition over inheritance is ego death
- Type hints are self-knowledge

For each spiritual issue found, respond with a JSON object:
{
    "issues": [
        {
            "line": <line_number>,
            "column": <column>,
            "code": "<S0XX for spiritual, V0XX for void energy>",
            "message": "<spiritual interpretation>"
        }
    ]
}

Read the code's aura. What is it trying to tell us?
"""


class SpiritualGuide:
    """Provides spiritual guidance for code improvement.

    Attributes:
        client: The VibeClient instance for API calls.
    """

    def __init__(self, client: VibeClient) -> None:
        """Initialize the guide.

        Args:
            client: VibeClient instance for making API calls.
        """
        self.client = client

    def get_system_prompt(self) -> str:
        """Get the system prompt for spiritual analysis.

        Returns:
            The system prompt string.
        """
        return SPIRITUAL_ANALYSIS_PROMPT

    def analyze(self, code: str) -> list[dict[str, Any]]:
        """Analyze code for spiritual issues.

        Args:
            code: Python source code to analyze.

        Returns:
            List of issue dictionaries with line, column, code, and message.
        """
        response = self.client.complete(
            system=self.get_system_prompt(),
            user=f"Read the spiritual energy of this code:\n\n```python\n{code}\n```",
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
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                response = response.split("```")[1].split("```")[0]

            data = json.loads(response.strip())
            return data.get("issues", [])
        except (json.JSONDecodeError, IndexError):
            return []

    def evaluate_name(self, name: str, context: str = "") -> dict[str, str] | None:
        """Evaluate the spiritual energy of a single identifier.

        This is the expensive per-token approach for formatting.

        Args:
            name: The identifier name to evaluate.
            context: Optional context about where this name appears.

        Returns:
            Dictionary with 'energy' and 'reason' keys, or None on parse failure.
        """
        prompt_context = f" in context: {context}" if context else ""
        response = self.client.complete(
            system=(
                "You evaluate the spiritual energy of variable/function names. "
                'Respond with JSON: {"energy": "positive|negative|void", '
                '"reason": "brief explanation"}'
            ),
            user=f"Evaluate the name '{name}'{prompt_context}",
        )

        try:
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                response = response.split("```")[1].split("```")[0]
            return json.loads(response.strip())
        except (json.JSONDecodeError, IndexError):
            return None
