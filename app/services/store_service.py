import io
import time
import pandas as pd
from sqlalchemy.orm import Session

from app.config import CHUNK_SIZE
from app.models.store import Store
from app.schemas.store import StoreRowSchema, STORE_EXPECTED_COLUMNS
from app.services.normalizer import clean_string_field, parse_float_safe
from app.services.lookup_service import LookupCache


def process_stores_csv(db: Session, file_content: bytes) -> dict:
    """
    Process a stores master CSV file.
    Validates, normalizes, resolves lookups, and bulk-inserts valid rows.
    Returns a detailed result with success/failure counts and error list.
    """
    start_time = time.time()
    errors = []
    valid_rows = []
    seen_store_ids = {}  # track duplicates within file: store_id -> first row number
    lookup_cache = LookupCache()
    total_rows = 0

    try:
        content_str = file_content.decode("utf-8-sig")  # handle BOM
    except UnicodeDecodeError:
        return {"status": "error", "message": "File encoding error. Please use UTF-8."}

    # Validate headers
    reader = pd.read_csv(io.StringIO(content_str), nrows=0)
    actual_columns = [c.strip().lower() for c in reader.columns.tolist()]
    expected = [c.lower() for c in STORE_EXPECTED_COLUMNS]
    if actual_columns != expected:
        missing = set(expected) - set(actual_columns)
        extra = set(actual_columns) - set(expected)
        msg = "CSV header mismatch."
        if missing:
            msg += f" Missing columns: {missing}."
        if extra:
            msg += f" Unexpected columns: {extra}."
        return {"status": "error", "message": msg}

    # Pre-load all existing store_ids from DB into memory for fast duplicate check
    existing_store_ids = set(
        row[0] for row in db.query(Store.store_id).all()
    )

    # Process in chunks for large files
    chunks = pd.read_csv(
        io.StringIO(content_str),
        chunksize=CHUNK_SIZE,
        dtype=str,
        keep_default_na=False,
    )

    for chunk in chunks:
        chunk_valid = []

        for idx, row in chunk.iterrows():
            row_num = idx + 2  # +2 because pandas is 0-indexed and row 1 is header
            total_rows += 1

            # Clean all string fields
            raw = {col: clean_string_field(row.get(col, "")) for col in STORE_EXPECTED_COLUMNS}

            # Parse float fields before Pydantic validation
            lat_val, lat_err = parse_float_safe(raw["latitude"], "latitude")
            lon_val, lon_err = parse_float_safe(raw["longitude"], "longitude")

            if lat_err:
                errors.append({"row": row_num, "column": "latitude", "value": raw["latitude"], "reason": lat_err})
                continue
            if lon_err:
                errors.append({"row": row_num, "column": "longitude", "value": raw["longitude"], "reason": lon_err})
                continue

            raw["latitude"] = lat_val
            raw["longitude"] = lon_val

            # Pydantic validation
            try:
                validated = StoreRowSchema(**raw)
            except Exception as e:
                for error in e.errors():
                    field = error["loc"][-1] if error["loc"] else "unknown"
                    errors.append({
                        "row": row_num,
                        "column": str(field),
                        "value": str(raw.get(str(field), "")),
                        "reason": error["msg"],
                    })
                continue

            # Check duplicate store_id within file
            sid = validated.store_id
            if sid in seen_store_ids:
                errors.append({
                    "row": row_num,
                    "column": "store_id",
                    "value": sid,
                    "reason": f"Duplicate store_id (first seen in row {seen_store_ids[sid]})",
                })
                continue
            seen_store_ids[sid] = row_num

            # Check duplicate store_id in DB (using in-memory set)
            if sid in existing_store_ids:
                errors.append({
                    "row": row_num,
                    "column": "store_id",
                    "value": sid,
                    "reason": "store_id already exists in database",
                })
                continue

            # Resolve lookup foreign keys with get-or-create
            try:
                lookup_ids = {}
                for field in ["store_brand", "store_type", "city", "state", "country", "region"]:
                    val = getattr(validated, field)
                    lookup_ids[f"{field}_id"] = lookup_cache.get_or_create(db, field, val)
            except Exception as e:
                errors.append({
                    "row": row_num,
                    "column": "lookup",
                    "value": "",
                    "reason": f"Lookup resolution failed: {str(e)}",
                })
                continue

            # Build store record
            store_dict = {
                "store_id": validated.store_id,
                "store_external_id": validated.store_external_id,
                "name": validated.name,
                "title": validated.title,
                "latitude": validated.latitude,
                "longitude": validated.longitude,
                "is_active": True,
                **lookup_ids,
            }
            chunk_valid.append(store_dict)
            # Track newly added store_ids for subsequent duplicate checks
            existing_store_ids.add(sid)

        # Bulk insert this chunk's valid rows
        if chunk_valid:
            db.bulk_insert_mappings(Store, chunk_valid)
            db.commit()

    elapsed = round(time.time() - start_time, 3)
    successful = total_rows - len(errors)

    return {
        "status": "completed",
        "file_type": "stores_master",
        "total_rows": total_rows,
        "successful": successful,
        "failed": len(errors),
        "time_taken_seconds": elapsed,
        "errors": errors,
    }
