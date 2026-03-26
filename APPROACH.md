# Written Approach — Data Ingestion Assignment

## High-Level Approach

I built a **FastAPI** service with **SQLAlchemy ORM** and **SQLite** (swappable to PostgreSQL via env var). The architecture follows separated concerns: models, schemas (Pydantic validators), services (business logic), and routers (API layer). Three upload endpoints handle the three CSV types, each following the same pipeline: **parse → validate → normalize → resolve lookups → bulk insert → return error report**.

## Validation Strategy

Every row goes through three validation layers:

1. **Structural:** CSV headers must match expected columns exactly.
2. **Field-level (Pydantic):** Each field is validated for type, format, length, and constraints:
   - `email` → regex pattern check
   - `phone_number` → digits only, 7-15 chars
   - `user_type` → must be 1, 2, 3, or 7
   - `latitude` → float, range [-90, 90]
   - `longitude` → float, range [-180, 180]
   - `date` → valid YYYY-MM-DD, not absurdly far future
   - Required fields → non-empty after whitespace trimming
   - String lengths → match VARCHAR limits from schema
3. **Referential:** Uniqueness within file + DB, FK existence (supervisor, store, user).

## Data Normalization (Key Decision)

Before every get-or-create lookup, values are normalized: **strip whitespace → collapse double spaces → title-case**. This prevents "Reliance  Fresh", "reliance fresh", and " Reliance Fresh " from creating three separate lookup entries — which would be silent data corruption.

## Performance Strategy for 500K Rows

Four optimizations working together:

1. **Chunked CSV reading** (`pandas.read_csv(chunksize=5000)`) — never loads 500K rows into memory at once.
2. **In-memory lookup cache** — lookup tables have ~50-100 unique values. Cache them in a dict; avoid DB roundtrip for every row.
3. **Bulk insert** (`bulk_insert_mappings`) — one DB call per 5000-row chunk instead of 5000 individual INSERTs.
4. **Background processing** — files over 50K rows are processed asynchronously. The API returns a `task_id` immediately; the client polls a status endpoint.

**Expected result:** 500K rows in ~30-90 seconds instead of 30-60 minutes with row-by-row `.save()`.

## Failure Policy: Skip Bad Rows

**Decision:** Skip invalid rows, ingest valid ones, return a detailed error report.

**Why:** In retail data with 500K stores, rejecting the entire file because of 50 bad rows is impractical. The client gets their valid data immediately and can fix/re-upload only the failed rows. Every skipped row is explicitly reported with row number, column, and reason — so this is not "silent" data corruption.

## Tradeoffs

| Decision | Tradeoff |
|---|---|
| SQLite default (PostgreSQL optional) | Simpler setup for review, but SQLite lacks true concurrency — switch to PG in production |
| In-memory task store for async | Simple but not persistent across restarts — would use Redis/Celery in production |
| Two-pass user import (insert, then update supervisors) | Extra DB pass, but cleanly handles forward-references without complex dependency ordering |
| Title-case normalization | Could lose intentional casing (e.g., "iOS") — acceptable for retail location data where values are city/state/brand names |
