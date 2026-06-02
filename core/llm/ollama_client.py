"""Async Ollama client for local LLM integration."""

from __future__ import annotations

import asyncio
import json
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional


class OllamaClientError(RuntimeError):
    """Raised when Ollama communication fails."""


class OllamaClient:
    """Minimal async wrapper around Ollama HTTP API."""

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: Optional[str] = None,
        timeout: float = 30.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.model = model

    async def is_healthy(self) -> bool:
        """Return True when Ollama responds to /api/tags."""
        try:
            await self._get_json("/api/tags")
            return True
        except OllamaClientError:
            return False

    async def ensure_model(self, model: Optional[str] = None) -> str:
        """Resolve a model name explicitly or from local tags."""
        if model:
            return model
        if self.model:
            return self.model

        tags = await self._get_json("/api/tags")
        models = tags.get("models") or []
        if not models:
            raise OllamaClientError(
                "No local Ollama models found. Run `ollama pull <model>` first."
            )

        first = models[0]
        detected = first.get("name") if isinstance(first, dict) else None
        if not detected:
            raise OllamaClientError("Could not detect model name from Ollama /api/tags.")

        self.model = detected
        return detected

    async def generate_text(
        self,
        prompt: str,
        model: Optional[str] = None,
        max_tokens: int = 256,
        temperature: float = 0.2,
    ) -> str:
        """Generate text with Ollama /api/generate."""
        resolved_model = await self.ensure_model(model)
        payload: Dict[str, Any] = {
            "model": resolved_model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }
        data = await self._post_json("/api/generate", payload)
        response = data.get("response")
        if not isinstance(response, str):
            raise OllamaClientError("Malformed /api/generate response: missing text.")
        return response.strip()

    async def generate_with_context(
        self,
        system: str,
        user_prompt: str,
        model: Optional[str] = None,
        max_tokens: int = 256,
        temperature: float = 0.2,
    ) -> str:
        """Generate chat response with system and user messages."""
        resolved_model = await self.ensure_model(model)
        payload: Dict[str, Any] = {
            "model": resolved_model,
            "stream": False,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user_prompt},
            ],
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }
        data = await self._post_json("/api/chat", payload)
        message = data.get("message")
        if not isinstance(message, dict):
            raise OllamaClientError("Malformed /api/chat response: missing message object.")
        content = message.get("content")
        if not isinstance(content, str):
            raise OllamaClientError("Malformed /api/chat response: missing message content.")
        return content.strip()

    async def _post_json(self, path: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Execute JSON POST in a worker thread."""
        return await asyncio.to_thread(self._post_json_sync, path, payload)

    async def _get_json(self, path: str) -> Dict[str, Any]:
        """Execute JSON GET in a worker thread."""
        return await asyncio.to_thread(self._get_json_sync, path)

    def _post_json_sync(self, path: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        url = f"{self.base_url}{path}"
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise OllamaClientError(
                f"Ollama HTTP {exc.code} on {path}: {detail}"
            ) from exc
        except urllib.error.URLError as exc:
            raise OllamaClientError(
                f"Unable to reach Ollama at {self.base_url}. "
                "Start it with `ollama serve`."
            ) from exc
        except TimeoutError as exc:
            raise OllamaClientError("Request to Ollama timed out.") from exc

        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise OllamaClientError("Ollama returned non-JSON response.") from exc

        if not isinstance(data, dict):
            raise OllamaClientError("Unexpected Ollama response format.")
        return data

    def _get_json_sync(self, path: str) -> Dict[str, Any]:
        url = f"{self.base_url}{path}"
        req = urllib.request.Request(url, headers={"Accept": "application/json"}, method="GET")

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise OllamaClientError(
                f"Ollama HTTP {exc.code} on {path}: {detail}"
            ) from exc
        except urllib.error.URLError as exc:
            raise OllamaClientError(
                f"Unable to reach Ollama at {self.base_url}. "
                "Start it with `ollama serve`."
            ) from exc
        except TimeoutError as exc:
            raise OllamaClientError("Request to Ollama timed out.") from exc

        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise OllamaClientError("Ollama returned non-JSON response.") from exc

        if not isinstance(data, dict):
            raise OllamaClientError("Unexpected Ollama response format.")
        return data
