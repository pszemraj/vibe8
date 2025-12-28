"""OpenAI-compatible client wrapper.

Supports any provider that implements the OpenAI API format.
"""

from __future__ import annotations

import os
import threading
from concurrent.futures import ThreadPoolExecutor

from openai import OpenAI


class VibeClient:
    """Wrapper for OpenAI-compatible API clients.

    Attributes:
        api_key: The API key for authentication.
        base_url: Optional custom base URL for the API.
        model: The model identifier to use for completions.
        temperature: Sampling temperature for generation.
    """

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str = "gpt-4o-mini",
        temperature: float = 0.9,
    ) -> None:
        """Initialize the client.

        Args:
            api_key: API key. Falls back to OPENAI_API_KEY env var.
            base_url: Base URL for API. Falls back to OPENAI_BASE_URL env var.
            model: Model identifier to use.
            temperature: Sampling temperature (0.0-2.0).

        Raises:
            ValueError: If no API key is provided or found in environment.
        """
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY")
        self.base_url = base_url or os.environ.get("OPENAI_BASE_URL")
        self.model = model
        self.temperature = temperature
        self._call_count = 0
        self._lock = threading.Lock()

        if not self.api_key:
            msg = "No API key provided. Set OPENAI_API_KEY or pass api_key parameter."
            raise ValueError(msg)

        client_kwargs: dict[str, str] = {"api_key": self.api_key}
        if self.base_url:
            client_kwargs["base_url"] = self.base_url

        self.client = OpenAI(**client_kwargs)

    def complete(
        self,
        system: str,
        user: str,
        temperature: float | None = None,
    ) -> str:
        """Make a single completion request.

        Args:
            system: System prompt content.
            user: User message content.
            temperature: Override temperature for this request.

        Returns:
            The model's response text.
        """
        with self._lock:
            self._call_count += 1

        response = self.client.chat.completions.create(
            model=self.model,
            temperature=self.temperature if temperature is None else temperature,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )

        return response.choices[0].message.content or ""

    def complete_consensus(
        self,
        system: str,
        user: str,
        n: int = 3,
        temperature: float | None = None,
    ) -> list[str]:
        """Make N parallel requests for consensus voting.

        Args:
            system: System prompt content.
            user: User message content.
            n: Number of parallel requests to make.
            temperature: Override temperature for these requests.

        Returns:
            List of response texts from each request.
        """
        if n <= 0:
            return []
        if n == 1:
            return [self.complete(system, user, temperature)]

        with ThreadPoolExecutor(max_workers=n) as executor:
            futures = [
                executor.submit(self.complete, system, user, temperature)
                for _ in range(n)
            ]
            return [future.result() for future in futures]

    @property
    def call_count(self) -> int:
        """Total API calls made by this client instance."""
        return self._call_count

    def reset_count(self) -> None:
        """Reset the API call counter to zero."""
        with self._lock:
            self._call_count = 0
