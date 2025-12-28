"""vibe8 - AI-powered Python linter and formatter.

Every token deserves individual attention.
"""

from __future__ import annotations

try:
    from vibe8._version import __version__
except ImportError:
    __version__ = "0.0.0.dev0"

from vibe8.client import VibeClient
from vibe8.formatter import VibeFormatter
from vibe8.linter import VibeLinter

__all__ = ["VibeClient", "VibeFormatter", "VibeLinter", "__version__"]
