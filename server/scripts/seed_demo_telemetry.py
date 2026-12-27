#!/usr/bin/env python3
"""
Opt-in demo telemetry seed script.

Inserts a small, clearly-labeled set of synthetic request traces and usage
ledger rows so a fresh checkout has something to look at in the
observability/ledger views without waiting on real traffic. Purely additive:
it never reads, modifies, or deletes any existing row, and every row it
creates is tagged provider="mock" / model="mock-chat-7b" so it is trivial to
find and delete later (`DELETE FROM request_traces WHERE provider='mock'`,
same for usage_ledger).

Usage:
    cd server && python scripts/seed_demo_telemetry.py --confirm

Requires a reachable Postgres (same DATABASE_URL as the gateway). Safe to
run more than once; each run inserts a fresh batch with new ids.
"""

import argparse
import asyncio
import sys
import uuid
from datetime import datetime, timedelta

sys.path.insert(0, ".")

from database import async_session_factory, init_db  # noqa: E402
from models.db_models import RequestTraceModel, UsageLedgerModel  # noqa: E402

DEMO_PROVIDER = "mock"
DEMO_MODEL = "mock-chat-7b"
DEMO_BATCH_SIZE = 12


async def seed() -> None:
    await init_db()
    now = datetime.utcnow()
    async with async_session_factory() as session:
        for i in range(DEMO_BATCH_SIZE):
            created_at = now - timedelta(minutes=DEMO_BATCH_SIZE - i)
            prompt_tokens = 40 + i * 3
            completion_tokens = 80 + i * 5
            request_id = str(uuid.uuid4())
            session.add(
                RequestTraceModel(
                    trace_id=request_id,
                    provider=DEMO_PROVIDER,
                    model=DEMO_MODEL,
                    intent="chat",
                    status="ok",
                    latency_ms=600.0 + i * 20,
                    ttft_ms=120.0 + i * 5,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    thinking_tokens=15,
                    total_tokens=prompt_tokens + completion_tokens,
                    estimated_cost_usd=0.0004 * (prompt_tokens + completion_tokens),
                    created_at=created_at,
                )
            )
            session.add(
                UsageLedgerModel(
                    request_id=request_id,
                    provider=DEMO_PROVIDER,
                    model=DEMO_MODEL,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    total_tokens=prompt_tokens + completion_tokens,
                    duration_ms=600.0 + i * 20,
                    energy_j=5.0 + i * 0.5,
                    idle_share_j=0.8,
                    cost=0.0004 * (prompt_tokens + completion_tokens),
                    tariff_snapshot=0.15,
                    method="estimated",
                    created_at=created_at,
                )
            )
        await session.commit()
    print(f"Inserted {DEMO_BATCH_SIZE} demo request traces + usage ledger rows "
          f"(provider='{DEMO_PROVIDER}'). Delete them any time with:\n"
          f"  DELETE FROM request_traces WHERE provider = '{DEMO_PROVIDER}';\n"
          f"  DELETE FROM usage_ledger WHERE provider = '{DEMO_PROVIDER}';")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--confirm", action="store_true",
        help="Required. Confirms you want to write demo rows to the configured database.",
    )
    args = parser.parse_args()
    if not args.confirm:
        parser.error("Refusing to write without --confirm (this writes to your configured DATABASE_URL).")
    asyncio.run(seed())


if __name__ == "__main__":
    main()
