# Contributing to Kultura

Thanks for considering a contribution. This document covers the practical
setup; for the actual code of conduct, see `CODE_OF_CONDUCT.md`.

## Getting a working stack without a GPU

You do not need CUDA, Ollama, or any downloaded model to contribute. Set
`ENABLE_MOCK_PROVIDER=true` in your `.env` and restart the gateway: a
simulated `mock` provider appears in the UI that boots instantly and streams
a fake-but-correctly-shaped response. See the "Zero-GPU Contributor Mode"
section of `README.md` and `docs/adding-an-engine-adapter.md`. Postgres is
still required (`docker compose up -d db` is enough on its own).

## Project layout

- `server/` - FastAPI gateway (Python). `core/registry.py` is the single
  source of truth for provider identity; `server/config.py` is the single
  source of truth for environment configuration.
- `client/` - Next.js 16 / React 19 web UI.
- `docs/` - developer-facing docs, including how to add an engine adapter.

## Code style

- Python: keep new or substantially-rewritten modules under roughly 150
  lines; split into a cohesive helper module when a file grows past that
  naturally, rather than cramming more in. All imports at the top of the
  file (module-level), except where avoiding a genuine circular import
  requires a local import - comment why when you do that.
- No new hardcoded provider name/port/container maps outside
  `server/core/registry.py`.
- No new hardcoded environment variable lookups scattered through
  `services/` - add the setting to `server/config.py` and import `settings`.
- Do not add emojis to code, comments, docs, commit messages, or templates.
- Do not fabricate benchmark numbers, latency claims, or compatibility
  guarantees in docs or commit messages; if something is untested, say so.

## Tests

```bash
cd server
pip install -r requirements.txt pytest pytest-asyncio httpx
pytest tests/ -v
```

Most of `server/tests/` requires a reachable Postgres (`tests/conftest.py`
calls `init_db()` at session scope); `docker compose up -d db` is enough.
A handful of standalone scripts under `server/scripts/test_*_qa.py` instead
run against a live gateway process and are meant to be run manually, not
under pytest.

Frontend:

```bash
cd client
npm install
npm run lint
npx tsc --noEmit
npm run build
```

## Submitting a change

1. Open an issue first for anything larger than a small fix, so the
   approach can be agreed before you invest time in it.
2. Keep the diff scoped to the issue; unrelated cleanup belongs in its own PR.
3. Fill in the pull request template, including what you tested and what
   you could not test (e.g. "not tested against a real GPU").
4. Reference the issue number in the PR description.
