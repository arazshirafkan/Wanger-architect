from dataclasses import dataclass
from typing import Protocol

import httpx

from wanger_architect.core.config import Settings


class AIProviderError(Exception):
    """Raised when an upstream AI provider cannot return a valid completion."""


@dataclass(frozen=True)
class Completion:
    text: str
    provider: str
    model: str
    input_tokens: int | None
    output_tokens: int | None


class AIProvider(Protocol):
    async def complete(
        self,
        prompt: str,
        max_output_tokens: int,
        history: list[dict[str, str]] | None = None,
    ) -> Completion: ...


class OpenAICompatibleProvider:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    async def complete(
        self,
        prompt: str,
        max_output_tokens: int,
        history: list[dict[str, str]] | None = None,
    ) -> Completion:
        api_key = self._settings.ai_api_key.get_secret_value()
        if not self._settings.ai_enabled or not api_key or not self._settings.ai_model:
            raise AIProviderError("AI provider is not configured")

        payload = {
            "model": self._settings.ai_model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are Wanger Architect, an architectural information assistant. "
                        "Give educational, preliminary guidance only. Never claim to certify "
                        "structural safety, code compliance, or professional approval. "
                        "State uncertainty and recommend qualified local professionals "
                        "for safety-critical decisions."
                    ),
                },
                *(history or []),
                {"role": "user", "content": prompt},
            ],
            "max_tokens": min(max_output_tokens, self._settings.ai_max_output_tokens),
            "temperature": 0.4,
        }
        url = f"{self._settings.ai_base_url.rstrip('/')}/chat/completions"
        timeout = httpx.Timeout(self._settings.ai_timeout_seconds)
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    url,
                    json=payload,
                    headers={"Authorization": f"Bearer {api_key}"},
                )
                response.raise_for_status()
                data = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise AIProviderError("AI provider request failed") from exc

        try:
            choice = data["choices"][0]["message"]["content"]
            usage = data.get("usage") or {}
            if not isinstance(choice, str) or not choice.strip():
                raise ValueError("empty completion")
            input_tokens = usage.get("prompt_tokens")
            output_tokens = usage.get("completion_tokens")
            if input_tokens is not None and (type(input_tokens) is not int or input_tokens < 0):
                raise ValueError("invalid input token count")
            if output_tokens is not None and (
                type(output_tokens) is not int or output_tokens < 0
            ):
                raise ValueError("invalid output token count")
            model = data.get("model", self._settings.ai_model)
            if not isinstance(model, str) or not model:
                model = self._settings.ai_model
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise AIProviderError("AI provider returned an invalid response") from exc

        return Completion(
            text=choice.strip(),
            provider="openai_compatible",
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )
