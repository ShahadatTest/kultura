# Adding an Engine Adapter

Kultura routes every provider through one abstract contract, `BaseProvider`
in `server/services/providers/base.py`. Adding a new inference engine means
implementing that contract and registering it in one place.

## 1. Add the provider's identity to the registry

`server/core/registry.py` is the single source of truth for a provider's
display name, Docker compose service/container name, default port, health
check path, and API style. Add one `ProviderSpec` entry there. Do not define
a display-name map, a container name literal, or a docker-managed-provider
set anywhere else.

## 2. Pick a base: OpenAI-style or something else

Most local engines (vLLM, SGLang, text-generation-webui, and the existing
llama.cpp / KoboldCpp / LM Studio / Jan adapters) speak the same
OpenAI-compatible `/v1/chat/completions` wire format. For those, reuse
`server/services/providers/openai_passthrough.py`:

- `resolve_candidate_url(candidates, health_path, timeout, is_healthy)` --
  probes a list of candidate base URLs and returns the first one that
  answers healthy, or `None`.
- `openai_chat_completion_stream(base_url, payload, engine_label)` --
  streams the raw OpenAI-style SSE response, yielding one `error` chunk
  (labeled with `engine_label`) if the upstream call fails.

See `server/services/providers/llamacpp_provider.py` for the minimal shape:
a module-level `_CANDIDATES` list, `_resolve_url()` / `check_health()` as
one-line wrappers around `resolve_candidate_url`, and
`chat_completion_stream()` as a one-line wrapper around
`openai_chat_completion_stream`.

Ollama is the counter-example: its native `/api/chat` shape and thinking-
token handling are different enough that `ollama_provider.py` does not use
this helper, and a genuinely different engine (not OpenAI-compatible)
should follow that pattern instead of forcing itself into the helper.

## 3. Implement the rest of `BaseProvider`

Beyond URL resolution and streaming, every adapter implements:

- `name` (property) -- must match the registry key.
- `get_base_url()` -- the configured base URL (add the setting to
  `server/config.py`, grouped with the other `*_BASE_URL` fields).
- `list_models()` -- return `ModelInfo` entries; set `size_bytes` when known,
  since `vram_manager.estimate_model_vram_mb()` uses it to plan evictions.
- `unload(model=None)` -- release the loaded model / stop the container.
- `load(model, mmproj=None)` -- an async generator yielding
  `{"step": ..., "message": ...}` progress dicts, ending in `"ready"` or
  `"error"`. Docker-managed engines start/recreate their container here;
  external bridges call their host process; see
  `server/services/providers/mock_provider.py` for the simplest possible
  version of this lifecycle with no real backend at all.

`start_runtime()` / `stop_runtime()` have working defaults on `BaseProvider`
and only need overriding for host-bridge-style providers (see
`lmstudio_provider.py`, `jan_provider.py`).

## 4. Register the adapter

Add the class to `server/services/providers/__init__.py`'s `_providers`
dict, keyed by the same id used in the registry.

## 5. Reference implementation

`server/services/providers/mock_provider.py` is a complete, working adapter
with no external dependencies -- read it end to end to see every method of
the contract filled in with the simplest possible body, including a
simulated reasoning/content SSE stream shaped exactly like what
`server/services/stream_normalizer.py` expects
(`choices[0].delta.reasoning_content` / `.content`, then a final chunk with
`finish_reason` and `usage`, terminated by `data: [DONE]`). It is gated
behind `ENABLE_MOCK_PROVIDER=true` (see `server/config.py` and
`CONTRIBUTING.md`) and has no effect when that flag is unset.
