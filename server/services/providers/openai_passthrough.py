"""
Shared OpenAI-compatible passthrough helpers for engine adapters.

llama.cpp, KoboldCpp, LM Studio and Jan each expose the same OpenAI-style
/v1/chat/completions wire format and the same "try a list of candidate base
URLs until one answers" bootstrap problem; this module is the one place that
logic lives. Each adapter still owns its own candidate URL list and health
predicate, since those genuinely differ per engine.

Ollama is intentionally excluded: its native API and response shape are
different enough that forcing it through this helper would not simplify it.
"""

from typing import AsyncGenerator, Callable, Dict, List, Optional
import httpx

HealthPredicate = Callable[[httpx.Response], bool]


def default_health_ok(resp: httpx.Response) -> bool:
    return resp.status_code == 200


async def resolve_candidate_url(
    candidates: List[str],
    health_path: str,
    timeout: float = 1.0,
    is_healthy: HealthPredicate = default_health_ok,
) -> Optional[str]:
    """Return the first candidate base URL that answers `health_path` as healthy, or None."""
    for url in candidates:
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.get(f"{url}{health_path}")
                if is_healthy(resp):
                    return url
        except Exception:
            pass
    return None


async def openai_chat_completion_stream(
    base_url: str,
    payload: Dict,
    engine_label: str,
) -> AsyncGenerator[str, None]:
    """Stream an OpenAI-style /v1/chat/completions passthrough, yielding raw SSE lines."""
    url = f"{base_url}/v1/chat/completions"
    stream_timeout = httpx.Timeout(connect=10.0, read=60.0, write=10.0, pool=10.0)
    async with httpx.AsyncClient(timeout=stream_timeout) as client:
        async with client.stream("POST", url, json=payload) as response:
            if response.status_code != 200:
                err_body = await response.aread()
                detail = err_body.decode("utf-8", errors="ignore")
                yield f"data: {{\"error\": \"{engine_label} error: {detail}\"}}\n\n"
                return
            async for line in response.aiter_lines():
                if line:
                    yield f"{line}\n"
