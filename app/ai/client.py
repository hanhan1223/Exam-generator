"""Dual-protocol AI client supporting Anthropic Claude and OpenAI.

Provides a unified async interface with automatic failover: tries Claude
first, falls back to OpenAI. Includes exponential-backoff retry logic.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from app.config import settings

logger = logging.getLogger(__name__)

# Retry configuration
MAX_RETRIES = 3
INITIAL_BACKOFF_SECONDS = 1.0
BACKOFF_MULTIPLIER = 2.0


class AIClient:
    """Async AI client with dual-provider support and automatic failover.

    Usage::

        client = AIClient()
        response = await client.generate("请出一道小学数学题")
    """

    def __init__(self) -> None:
        self._anthropic_client: Any = None
        self._openai_client: Any = None
        self._init_anthropic()
        self._init_openai()

    # ------------------------------------------------------------------
    # Client initialisation (lazy, non-failing)
    # ------------------------------------------------------------------

    def _init_anthropic(self) -> None:
        if not settings.ANTHROPIC_API_KEY:
            logger.info("ANTHROPIC_API_KEY not set, Claude provider disabled")
            return
        try:
            import anthropic

            self._anthropic_client = anthropic.AsyncAnthropic(
                api_key=settings.ANTHROPIC_API_KEY,
            )
            logger.info("Anthropic client initialized (model=%s)", settings.ANTHROPIC_MODEL)
        except Exception:
            logger.exception("Failed to initialize Anthropic client")

    def _init_openai(self) -> None:
        if not settings.OPENAI_API_KEY:
            logger.info("OPENAI_API_KEY not set, OpenAI provider disabled")
            return
        try:
            import openai

            self._openai_client = openai.AsyncOpenAI(
                api_key=settings.OPENAI_API_KEY,
            )
            logger.info("OpenAI client initialized (model=%s)", settings.OPENAI_MODEL)
        except Exception:
            logger.exception("Failed to initialize OpenAI client")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def generate(
        self,
        prompt: str,
        system: str = "",
        response_format: dict | None = None,
    ) -> str:
        """Generate a text response from the AI.

        Tries Claude first, falls back to OpenAI on failure.

        Args:
            prompt: The user message / prompt text.
            system: Optional system prompt.
            response_format: Optional structured-output hint.
                For OpenAI this is passed directly as ``response_format``.
                For Claude this is ignored (tool_use can be added later).

        Returns:
            The generated text content.

        Raises:
            RuntimeError: If both providers fail or are unavailable.
        """
        errors: list[str] = []

        # --- Try Claude first ---
        if self._anthropic_client is not None:
            try:
                return await self._call_anthropic(prompt, system)
            except Exception as exc:
                msg = f"Claude call failed: {exc}"
                logger.warning(msg)
                errors.append(msg)

        # --- Fall back to OpenAI ---
        if self._openai_client is not None:
            try:
                return await self._call_openai(prompt, system, response_format)
            except Exception as exc:
                msg = f"OpenAI call failed: {exc}"
                logger.warning(msg)
                errors.append(msg)

        # --- Both failed ---
        raise RuntimeError(
            "All AI providers failed. " + "; ".join(errors)
            if errors
            else "No AI provider configured. Set ANTHROPIC_API_KEY or OPENAI_API_KEY."
        )

    # ------------------------------------------------------------------
    # Provider-specific implementations with retry
    # ------------------------------------------------------------------

    async def _call_anthropic(self, prompt: str, system: str) -> str:
        """Call Claude via Anthropic SDK with retry logic."""
        import anthropic

        messages: list[dict[str, Any]] = [{"role": "user", "content": prompt}]
        kwargs: dict[str, Any] = {
            "model": settings.ANTHROPIC_MODEL,
            "max_tokens": 4096,
            "messages": messages,
        }
        if system:
            kwargs["system"] = system

        return await self._retry(
            fn=lambda: self._anthropic_client.messages.create(**kwargs),
            extract=lambda resp: resp.content[0].text,
            provider_name="Anthropic",
            retriable_exceptions=(
                anthropic.APIError,
                anthropic.RateLimitError,
                anthropic.APIStatusError,
                anthropic.APITimeoutError,
                asyncio.TimeoutError,
            ),
        )

    async def _call_openai(
        self,
        prompt: str,
        system: str,
        response_format: dict | None,
    ) -> str:
        """Call OpenAI chat completions with retry logic."""
        import openai

        messages: list[dict[str, Any]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        kwargs: dict[str, Any] = {
            "model": settings.OPENAI_MODEL,
            "messages": messages,
            "max_tokens": 4096,
        }
        if response_format:
            kwargs["response_format"] = response_format

        return await self._retry(
            fn=lambda: self._openai_client.chat.completions.create(**kwargs),
            extract=lambda resp: resp.choices[0].message.content or "",
            provider_name="OpenAI",
            retriable_exceptions=(
                openai.APIError,
                openai.RateLimitError,
                openai.APIStatusError,
                openai.APITimeoutError,
                asyncio.TimeoutError,
            ),
        )

    # ------------------------------------------------------------------
    # Retry helper
    # ------------------------------------------------------------------

    async def _retry(
        self,
        fn,
        extract,
        provider_name: str,
        retriable_exceptions: tuple[type[BaseException], ...],
    ) -> str:
        """Execute *fn* with exponential-backoff retries.

        Args:
            fn: Async callable that returns a raw response.
            extract: Callable that extracts the text string from the response.
            provider_name: Name for logging (e.g. "Anthropic").
            retriable_exceptions: Exception types that trigger a retry.

        Returns:
            Extracted text string.

        Raises:
            The last exception after all retries are exhausted.
        """
        last_exc: BaseException | None = None
        backoff = INITIAL_BACKOFF_SECONDS

        for attempt in range(1, MAX_RETRIES + 1):
            try:
                resp = await fn()
                return extract(resp)
            except retriable_exceptions as exc:
                last_exc = exc
                if attempt < MAX_RETRIES:
                    logger.warning(
                        "%s attempt %d/%d failed: %s. Retrying in %.1fs...",
                        provider_name,
                        attempt,
                        MAX_RETRIES,
                        exc,
                        backoff,
                    )
                    await asyncio.sleep(backoff)
                    backoff *= BACKOFF_MULTIPLIER
                else:
                    logger.error(
                        "%s all %d attempts exhausted: %s",
                        provider_name,
                        MAX_RETRIES,
                        exc,
                    )

        # Re-raise the last captured exception
        assert last_exc is not None
        raise last_exc


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

ai_client = AIClient()
