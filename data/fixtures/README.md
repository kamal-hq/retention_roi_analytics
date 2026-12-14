# Test Fixtures (`data/fixtures/`)

This folder holds small, hand-computed synthetic fixtures used by `pytest` and GitHub Actions CI.

## Why This Exists
In earlier portfolio projects, CI failed because unit tests relied on raw datasets stored only on a local machine. Keeping all SQL and Python verification tests anchored to tiny, committed fixtures guarantees:
- CI stays green with zero external downloads.
- Every KPI (repeat-purchase rate, 90-day retention, RFM scores, LTV) can be verified against exact hand-calculated expectations.
