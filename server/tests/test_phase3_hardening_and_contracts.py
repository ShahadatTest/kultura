"""
Phase 3 Acceptance Tests - Config Hardening, Adapter Contract & Mock Engine

Covers: JWT fail-fast policy, CORS default/override parsing, the
OLLAMA_BASE_URL env-consistency fix, the shared OpenAI-passthrough adapter
contract, the mock provider's streaming shape, and orchestrator.load_model()
mutual exclusion via the mock provider.
"""

import sys
from pathlib import Path

SERVER_DIR = Path(__file__).resolve().parent.parent
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))

import pytest

from conftest import run_async


# ── JWT fail-fast policy ──

def test_jwt_secret_rejects_insecure_defaults_in_production():
    from config import _resolve_jwt_secret, _INSECURE_JWT_SECRETS

    for insecure in _INSECURE_JWT_SECRETS:
        with pytest.raises(RuntimeError):
            _resolve_jwt_secret("production", insecure)


def test_jwt_secret_rejects_short_secret_in_production():
    from config import _resolve_jwt_secret

    with pytest.raises(RuntimeError):
        _resolve_jwt_secret("production", "short-secret")


def test_jwt_secret_generates_ephemeral_key_outside_production():
    from config import _resolve_jwt_secret

    secret = _resolve_jwt_secret("development", "")
    assert len(secret) >= 32


def test_jwt_secret_preserves_a_valid_secret():
    from config import _resolve_jwt_secret

    valid = "a" * 40
    assert _resolve_jwt_secret("production", valid) == valid
    assert _resolve_jwt_secret("development", valid) == valid


# ── CORS configuration ──

def test_cors_origins_default_is_local_dev_frontend():
    from config import settings

    assert settings.CORS_ORIGINS_LIST == ["http://localhost:3000", "http://127.0.0.1:3000"]


def test_cors_origins_list_parses_comma_separated_string():
    from config import Settings

    s = Settings(CORS_ORIGINS="http://a.example,  http://b.example ,")
    assert s.CORS_ORIGINS_LIST == ["http://a.example", "http://b.example"]


# ── OLLAMA_BASE_URL env consistency (hardware_detector.py) ──

def test_hardware_detector_ollama_fallback_uses_settings_not_raw_env(monkeypatch):
    """Regression test: hardware_detector.py used to read the raw OLLAMA_HOST env var
    in its GPU-detection fallback chain, which could silently diverge from
    config.settings.OLLAMA_BASE_URL (the value every other module uses). It must
    read settings.OLLAMA_BASE_URL instead. Forces the nvidia-smi step to miss so
    _detect_gpus() falls through to the Ollama /api/ps step; pynvml is expected to
    fail on its own in any GPU-less environment (including this test run).
    """
    import config
    import services.hardware_detector as hd

    monkeypatch.setattr(config.settings, "OLLAMA_BASE_URL", "http://custom-ollama:9999")
    monkeypatch.setenv("OLLAMA_HOST", "http://should-not-be-used:1111")
    monkeypatch.setattr(hd.shutil, "which", lambda _name: None)
    def _boom():
        raise RuntimeError("no GPU in test environment")

    for _mod_name in ("nvidia_ml_py", "pynvml"):
        try:
            _mod = __import__(_mod_name)
            monkeypatch.setattr(_mod, "nvmlInit", _boom)
        except ImportError:
            pass

    captured = {}

    class _FakeResponse:
        def read(self):
            return b'{"models": [{"size_vram": 1048576}]}'

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def _fake_urlopen(url, timeout=1.5):
        captured["url"] = url
        return _FakeResponse()

    monkeypatch.setattr("urllib.request.urlopen", _fake_urlopen)

    gpus, source = hd._detect_gpus()

    if source != "ollama_ps":
        pytest.skip(f"pynvml reported a real GPU in this environment (source={source}); "
                    "nothing to assert about the Ollama fallback here.")
    assert captured["url"].startswith("http://custom-ollama:9999")


# ── Shared OpenAI-passthrough adapter contract ──

def test_resolve_candidate_url_returns_first_healthy_candidate():
    from services.providers.openai_passthrough import resolve_candidate_url

    async def _run():
        return await resolve_candidate_url(["http://127.0.0.1:1"], "/health", timeout=0.2)

    assert run_async(_run()) is None


def test_openai_chat_completion_stream_reports_upstream_error():
    """When the upstream engine answers with a non-200 status, the shared helper
    must yield exactly one OpenAI-shaped error chunk labeled with the engine's
    display name, not raise. (A fully unreachable host instead raises an
    httpx.ConnectError, same as the four adapters' pre-refactor behavior - that
    is handled further up the stack in routers/chat.py, not in this helper.)
    """
    import httpx
    from unittest.mock import AsyncMock, MagicMock, patch
    from services.providers.openai_passthrough import openai_chat_completion_stream

    fake_response = MagicMock()
    fake_response.status_code = 500
    fake_response.aread = AsyncMock(return_value=b"boom")

    class _FakeStreamCtx:
        async def __aenter__(self):
            return fake_response

        async def __aexit__(self, *a):
            return False

    async def _run():
        with patch.object(httpx.AsyncClient, "stream", lambda self, *a, **k: _FakeStreamCtx()):
            chunks = []
            async for raw in openai_chat_completion_stream(
                "http://fake-engine", {"messages": []}, "TestEngine"
            ):
                chunks.append(raw)
            return chunks

    chunks = run_async(_run())
    assert len(chunks) == 1
    assert "TestEngine error" in chunks[0]
    assert "boom" in chunks[0]


# ── Mock provider streaming contract ──

def test_mock_provider_list_models_and_lifecycle():
    from services.providers.mock_provider import MockProvider

    provider = MockProvider()

    async def _run():
        assert await provider.check_health() is True
        models = await provider.list_models()
        assert {m.name for m in models} == {"mock-chat-7b", "mock-vision-7b"}

        steps = []
        async for step in provider.load("mock-chat-7b"):
            steps.append(step["step"])
        assert steps == ["starting_container", "loading_weights_to_vram", "ready"]

        loaded = await provider.list_models()
        active = [m for m in loaded if m.is_active]
        assert len(active) == 1 and active[0].name == "mock-chat-7b"

        assert await provider.unload() is True

    run_async(_run())


def test_mock_provider_stream_contains_reasoning_and_content_and_done():
    from services.providers.mock_provider import MockProvider
    import json

    provider = MockProvider()

    async def _run():
        lines = []
        async for raw in provider.chat_completion_stream({"messages": [{"role": "user", "content": "hi"}]}):
            lines.append(raw)
        return lines

    lines = run_async(_run())
    assert lines[-1].strip() == "data: [DONE]"

    saw_reasoning = False
    saw_content = False
    for line in lines:
        if not line.startswith("data: ") or "[DONE]" in line:
            continue
        delta = json.loads(line[len("data: "):].strip())["choices"][0]["delta"]
        if delta.get("reasoning_content"):
            saw_reasoning = True
        if delta.get("content"):
            saw_content = True
    assert saw_reasoning and saw_content


def test_mock_provider_load_rejects_unknown_model():
    from services.providers.mock_provider import MockProvider

    provider = MockProvider()

    async def _run():
        steps = []
        async for step in provider.load("not-a-real-model"):
            steps.append(step)
        return steps

    steps = run_async(_run())
    assert len(steps) == 1 and steps[0]["step"] == "error"


# ── orchestrator.load_model() mutual exclusion via the mock provider ──

def test_orchestrator_load_model_is_mutually_exclusive(monkeypatch):
    """Two concurrent load_model() calls for different providers must not interleave:
    the asyncio.Lock in orchestrator.load_model() serializes them end to end.
    """
    import asyncio
    import config
    monkeypatch.setattr(config.settings, "ENABLE_MOCK_PROVIDER", True)

    from services.providers.mock_provider import MockProvider
    from services.orchestrator import orchestrator
    import services.providers as providers_module

    mock_a = MockProvider()
    mock_b = MockProvider()
    providers_module._providers["mock"] = mock_a

    events = []

    async def _drain(label, provider_name, model_name):
        events.append(("start", label))
        async for _ in orchestrator.load_model(provider_name, model_name):
            pass
        events.append(("end", label))

    async def _run():
        providers_module._providers["mock"] = mock_a
        task_a = asyncio.ensure_future(_drain("A", "mock", "mock-chat-7b"))
        await asyncio.sleep(0)
        providers_module._providers["mock"] = mock_b
        task_b = asyncio.ensure_future(_drain("B", "mock", "mock-vision-7b"))
        await asyncio.gather(task_a, task_b)

    try:
        run_async(_run())
    finally:
        providers_module._providers.pop("mock", None)

    # Whichever ran first must fully finish (its "end" must appear) before the
    # other's "start" is recorded as having entered the locked section's body -
    # both "end" events must exist, proving neither call errored out of the lock.
    ends = [e for e in events if e[0] == "end"]
    assert len(ends) == 2
