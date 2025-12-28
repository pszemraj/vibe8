"""Astrological analysis for code quality.

Mercury retrograde periods cause communication issues, which obviously
affects code quality. This module adjusts linting strictness accordingly.
"""

from __future__ import annotations

from datetime import date

# Mercury retrograde periods for 2024-2026
# Source: Trust me bro (also various astrology websites)
MERCURY_RETROGRADE_PERIODS: list[tuple[date, date]] = [
    # 2024
    (date(2024, 4, 1), date(2024, 4, 25)),
    (date(2024, 8, 5), date(2024, 8, 28)),
    (date(2024, 11, 25), date(2024, 12, 15)),
    # 2025
    (date(2025, 3, 15), date(2025, 4, 7)),
    (date(2025, 7, 18), date(2025, 8, 11)),
    (date(2025, 11, 9), date(2025, 11, 29)),
    # 2026
    (date(2026, 2, 26), date(2026, 3, 20)),
    (date(2026, 6, 29), date(2026, 7, 23)),
    (date(2026, 10, 24), date(2026, 11, 13)),
]


class AstrologicalAdvisor:
    """Provides astrological context for code analysis.

    Attributes:
        force_retrograde: If True, always report Mercury as retrograde.
    """

    def __init__(self, *, force_retrograde: bool = False) -> None:
        """Initialize the advisor.

        Args:
            force_retrograde: Force Mercury retrograde mode regardless of date.
        """
        self.force_retrograde = force_retrograde

    def is_mercury_retrograde(self, check_date: date | None = None) -> bool:
        """Check if Mercury is currently in retrograde.

        Args:
            check_date: Date to check. Defaults to today.

        Returns:
            True if Mercury is in retrograde on the given date.
        """
        if self.force_retrograde:
            return True

        check = check_date or date.today()

        return any(start <= check <= end for start, end in MERCURY_RETROGRADE_PERIODS)

    def get_strictness_multiplier(self) -> float:
        """Get multiplier for linting strictness.

        During Mercury retrograde, we increase strictness because
        communication (including code) is more prone to errors.

        Returns:
            Strictness multiplier (1.0 normal, 1.5 during retrograde).
        """
        if self.is_mercury_retrograde():
            return 1.5
        return 1.0

    def get_warning_prefix(self) -> str | None:
        """Get warning message if Mercury is in retrograde.

        Returns:
            Warning string if retrograde, None otherwise.
        """
        check = date.today()
        if self.is_mercury_retrograde(check):
            return (
                f"Mercury is in retrograde (as of {check.isoformat()}). "
                "Code written during this period may contain miscommunications. "
                "Additional scrutiny applied."
            )
        return None

    def get_system_prompt_modifier(self) -> str:
        """Get additional system prompt text based on astrological conditions.

        Returns:
            Additional prompt text with the current astrological context.
        """
        check = date.today()
        retrograde = self.is_mercury_retrograde(check)
        status = "retrograde" if retrograde else "direct"
        modifier = (
            f"Astrological context: As of {check.isoformat()}, Mercury is {status}.\n"
        )
        if retrograde:
            modifier += """
IMPORTANT: Mercury is currently in retrograde. This affects communication
and technology. Be EXTRA critical of:
- Variable names (miscommunication risk)
- Comments (may be misunderstood)
- Complex logic (technology failures more likely)
- Anything involving data transmission or transformation

Flag issues you might normally let slide. The stars demand vigilance.
"""
        else:
            modifier += "Standard conditions apply. Maintain normal criticality.\n"
        return modifier
