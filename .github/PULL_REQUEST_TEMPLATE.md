## Summary

What does this change do, and why?

Closes #

## Changes

-

## Testing

What did you run, and what were the results? Be specific about what you
could not test (e.g. no GPU available, no live Postgres).

- [ ] `pytest server/tests/` (or specific test files)
- [ ] `npm run lint` / `npx tsc --noEmit` / `npm run build` (client changes)
- [ ] Manually exercised in the UI (describe how)

## Checklist

- [ ] No new hardcoded provider/port/container maps outside `server/core/registry.py`
- [ ] No new scattered `os.getenv()` calls outside `server/config.py`
- [ ] No emojis added to code, comments, or docs
- [ ] No fabricated benchmark/latency/compatibility claims added
