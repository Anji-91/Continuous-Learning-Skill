"""Provider-neutral LLM access for hosted APIs and local Ollama."""

from __future__ import annotations

import asyncio
import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from .ollama_client import OllamaClient, OllamaClientError


class LLMProviderError(RuntimeError):
    """Raised when the configured LLM provider cannot complete a request."""


@dataclass(frozen=True)
class LLMSettings:
    """Environment-driven LLM configuration."""

    provider: str = "ollama"
    model: Optional[str] = None
    base_url: Optional[str] = None
    api_key: Optional[str] = None
    timeout: float = 30.0

    @classmethod
    def from_env(cls) -> "LLMSettings":
        _load_dotenv()
        provider = os.getenv("COS_LLM_PROVIDER", "ollama").strip().lower()
        model = os.getenv("COS_LLM_MODEL") or None
        default_base = "http://localhost:11434" if provider == "ollama" else "https://api.openai.com/v1"
        timeout_raw = os.getenv("COS_LLM_TIMEOUT", "30")
        try:
            timeout = float(timeout_raw)
        except ValueError:
            timeout = 30.0

        return cls(
            provider=provider,
            model=model,
            base_url=(os.getenv("COS_LLM_BASE_URL") or default_base).rstrip("/"),
            api_key=os.getenv("COS_LLM_API_KEY") or os.getenv("OPENAI_API_KEY") or None,
            timeout=timeout,
        )


class BaseLLMProvider:
    """Shared interface for LLM providers."""

    name = "base"

    async def is_healthy(self) -> bool:
        raise NotImplementedError

    async def generate(
        self,
        prompt: str,
        system: Optional[str] = None,
        model: Optional[str] = None,
        max_tokens: int = 256,
        temperature: float = 0.2,
    ) -> str:
        raise NotImplementedError

    def describe(self) -> Dict[str, Any]:
        raise NotImplementedError


class OllamaProvider(BaseLLMProvider):
    """Provider adapter for local Ollama."""

    name = "ollama"

    def __init__(self, settings: LLMSettings) -> None:
        self.settings = settings
        self.client = OllamaClient(
            base_url=settings.base_url or "http://localhost:11434",
            model=settings.model,
            timeout=settings.timeout,
        )

    async def is_healthy(self) -> bool:
        return await self.client.is_healthy()

    async def generate(
        self,
        prompt: str,
        system: Optional[str] = None,
        model: Optional[str] = None,
        max_tokens: int = 256,
        temperature: float = 0.2,
    ) -> str:
        try:
            if system:
                return await self.client.generate_with_context(
                    system=system,
                    user_prompt=prompt,
                    model=model,
                    max_tokens=max_tokens,
                    temperature=temperature,
                )
            return await self.client.generate_text(
                prompt=prompt,
                model=model,
                max_tokens=max_tokens,
                temperature=temperature,
            )
        except OllamaClientError as exc:
            raise LLMProviderError(str(exc)) from exc

    def describe(self) -> Dict[str, Any]:
        return {
            "provider": self.name,
            "model": self.settings.model or "auto-detect first local model",
            "base_url": self.settings.base_url,
            "requires_api_key": False,
        }


class OpenAICompatibleProvider(BaseLLMProvider):
    """Provider for OpenAI and OpenAI-compatible chat completion APIs."""

    name = "openai"

    def __init__(self, settings: LLMSettings) -> None:
        self.settings = settings
        self.model = settings.model or "gpt-4.1-mini"
        self.base_url = settings.base_url or "https://api.openai.com/v1"

    async def is_healthy(self) -> bool:
        return bool(self.settings.api_key)

    async def generate(
        self,
        prompt: str,
        system: Optional[str] = None,
        model: Optional[str] = None,
        max_tokens: int = 256,
        temperature: float = 0.2,
    ) -> str:
        if not self.settings.api_key:
            raise LLMProviderError(
                "COS_LLM_API_KEY or OPENAI_API_KEY is required for hosted LLM providers."
            )

        messages: List[Dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": model or self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        data = await asyncio.to_thread(self._post_chat_completion, payload)
        choices = data.get("choices")
        if not isinstance(choices, list) or not choices:
            raise LLMProviderError("Hosted LLM response did not include choices.")
        message = choices[0].get("message") if isinstance(choices[0], dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str):
            raise LLMProviderError("Hosted LLM response did not include message content.")
        return content.strip()

    def describe(self) -> Dict[str, Any]:
        return {
            "provider": self.name,
            "model": self.model,
            "base_url": self.base_url,
            "requires_api_key": True,
            "api_key_configured": bool(self.settings.api_key),
        }

    def _post_chat_completion(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        url = f"{self.base_url}/chat/completions"
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=body,
            headers={
                "Authorization": f"Bearer {self.settings.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=self.settings.timeout) as resp:
                raw = resp.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise LLMProviderError(f"Hosted LLM HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise LLMProviderError(f"Unable to reach hosted LLM at {self.base_url}.") from exc
        except TimeoutError as exc:
            raise LLMProviderError("Hosted LLM request timed out.") from exc

        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise LLMProviderError("Hosted LLM returned non-JSON response.") from exc
        if not isinstance(data, dict):
            raise LLMProviderError("Unexpected hosted LLM response format.")
        return data


def create_llm_provider(settings: Optional[LLMSettings] = None) -> BaseLLMProvider:
    """Create the configured LLM provider."""
    resolved = settings or LLMSettings.from_env()
    if resolved.provider == "ollama":
        return OllamaProvider(resolved)
    if resolved.provider in {"openai", "openai-compatible", "compatible"}:
        return OpenAICompatibleProvider(resolved)
    raise LLMProviderError(
        f"Unsupported COS_LLM_PROVIDER '{resolved.provider}'. Use 'ollama' or 'openai'."
    )


def _load_dotenv(path: str = ".env") -> None:
    """Load simple KEY=VALUE pairs without requiring python-dotenv."""
    if not os.path.exists(path):
        return

    with open(path, "r", encoding="utf-8") as env_file:
        for raw_line in env_file:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            os.environ.setdefault(key, value)
