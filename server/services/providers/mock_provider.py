"""
Zero-GPU contributor mode: an in-process simulated engine.

Lets a contributor without CUDA, Ollama, or any local model boot the full
stack and exercise the real orchestrator/provider_manager code paths --
load/unload, VRAM accounting, mutual-exclusion lock contention, and SSE
streaming with simulated thinking tokens -- without any real inference
backend. Disabled by default; enable with ENABLE_MOCK_PROVIDER=true.
"""

import asyncio
import json
import logging
import time
from typing import List, Optional, AsyncGenerator, Dict, Any

from schemas.provider_schemas import ModelInfo
from services.providers.base import BaseProvider

logger = logging.getLogger("kultura.provider.mock")

_MOCK_MODELS = [
    ModelInfo(
        id="mock-chat-7b",
        name="mock-chat-7b",
        provider="mock",
        size_bytes=4_200_000_000,
        format="gguf",
        is_active=False,
        supports_vision=False,
        context_length=8192,
        architecture="mock",
        parameter_size="7B",
    ),
    ModelInfo(
        id="mock-vision-7b",
        name="mock-vision-7b",
        provider="mock",
        size_bytes=4_800_000_000,
        format="gguf",
        is_active=False,
        supports_vision=True,
        context_length=8192,
        architecture="mock",
        parameter_size="7B",
    ),
]

_LOAD_STEP_DELAY_S = 0.3
_TOKEN_DELAY_S = 0.02


class MockProvider(BaseProvider):
    def __init__(self) -> None:
        self._loaded_model: Optional[str] = None

    @property
    def name(self) -> str:
        return "mock"

    def get_base_url(self) -> str:
        return "mock://in-process"

    async def check_health(self) -> bool:
        return True

    async def list_models(self) -> List[ModelInfo]:
        for m in _MOCK_MODELS:
            m.is_active = m.name == self._loaded_model
        return list(_MOCK_MODELS)

    async def unload(self, model: Optional[str] = None) -> bool:
        await asyncio.sleep(_LOAD_STEP_DELAY_S)
        self._loaded_model = None
        return True

    async def load(self, model: str, mmproj: Optional[str] = None) -> AsyncGenerator[Dict[str, str], None]:
        known = {m.name for m in _MOCK_MODELS}
        if model not in known:
            yield {"step": "error", "message": f"Mock engine has no model '{model}'. Known: {sorted(known)}"}
            return

        yield {"step": "starting_container", "message": f"Mock engine warming up for {model}..."}
        await asyncio.sleep(_LOAD_STEP_DELAY_S)
        yield {"step": "loading_weights_to_vram", "message": f"Simulating VRAM allocation for {model}..."}
        await asyncio.sleep(_LOAD_STEP_DELAY_S)
        self._loaded_model = model
        yield {"step": "ready", "message": f"Mock engine loaded {model} successfully"}

    async def chat_completion_stream(self, payload: Dict[str, Any]) -> AsyncGenerator[str, None]:
        """Streams a simulated OpenAI-style SSE response, including a reasoning phase,
        so the UI's thinking-trace rendering and stream normalizer can be exercised
        without a real inference backend.
        """
        created = int(time.time())
        chunk_id = f"mock-{created}"
        model = self._loaded_model or "mock-chat-7b"
        last_user_text = ""
        for msg in reversed(payload.get("messages") or []):
            if msg.get("role") == "user":
                last_user_text = str(msg.get("content") or "")[:60]
                break

        thinking_tokens = ["Let", " me", " think", " about", " this", " for", " a", " moment", "."]
        answer_tokens = ["This", " is", " a", " simulated", " response", " from", " the", " mock", " engine."]
        if last_user_text:
            answer_tokens = ["Echoing", ":", f" {last_user_text}"] + answer_tokens

        def _chunk(delta: Dict[str, Any], finish_reason: Optional[str] = None) -> str:
            body = {
                "id": chunk_id,
                "object": "chat.completion.chunk",
                "created": created,
                "model": model,
                "choices": [{"index": 0, "delta": delta, "finish_reason": finish_reason}],
            }
            return f"data: {json.dumps(body)}\n\n"

        for tok in thinking_tokens:
            await asyncio.sleep(_TOKEN_DELAY_S)
            yield _chunk({"reasoning_content": tok})

        for tok in answer_tokens:
            await asyncio.sleep(_TOKEN_DELAY_S)
            yield _chunk({"content": tok})

        prompt_tokens = sum(len(str(m.get("content") or "")) // 4 for m in (payload.get("messages") or []))
        usage_body = {
            "id": chunk_id,
            "object": "chat.completion.chunk",
            "created": created,
            "model": model,
            "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
            "usage": {
                "prompt_tokens": max(1, prompt_tokens),
                "completion_tokens": len(answer_tokens),
                "total_tokens": max(1, prompt_tokens) + len(answer_tokens),
            },
        }
        yield f"data: {json.dumps(usage_body)}\n\n"
        yield "data: [DONE]\n\n"
