"""Simple smoke test for local Ollama integration."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.llm.ollama_client import OllamaClient, OllamaClientError


async def main() -> int:
    client = OllamaClient()
    try:
        model = await client.ensure_model()
        response = await client.generate_text("Return exactly: COS_OK", max_tokens=20)
    except OllamaClientError as exc:
        print(f"[FAIL] Ollama smoke test failed: {exc}")
        return 1

    print(f"[PASS] Model: {model}")
    print(f"[PASS] Response: {response}")
    if "COS_OK" not in response:
        print("[FAIL] Response did not include COS_OK")
        return 2

    print("[PASS] Ollama smoke test succeeded")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
