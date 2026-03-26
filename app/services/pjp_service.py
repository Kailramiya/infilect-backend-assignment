import io
import time
import pandas as pd
from sqlalchemy.orm import Session

from app.config import CHUNK_SIZE
from app.models.store import Store
from app.models.user import User
from app.models.pjp import PermanentJourneyPlan
from app.schemas.pjp import MappingRowSchema, MAPPING_EXPECTED_COLUMNS
from app.services.normalizer import clean_string_field


def process_mapping_csv(db: Session, file_content: bytes) -> dict:
    """
    Process a store-user mapping CSV file.
    Validates FK references against existing stores and users.
    """
    start_time = time.time()
    errors = []
    valid_rows = []
    seen_combos = {}  # (username, store_id, date) -> row_num for duplicate detection
    total_rows = 0

    try:
        content_str = file_content.decode("utf-8-sig")
    except UnicodeDecodeError:
        return {"status": "error", "message": "File encoding error. Please use UTF-8."}

    # Validate headers
    reader = pd.read_csv(io.StringIO(content_str), nrows=0)
    actual_columns = [c.strip().lower() for c in reader.columns.tolist()]
    expected = [c.lower() for c in MAPPING_EXPECTED_COLUMNS]
    if actual_columns != expected:
        missing = set(expected) - set(actual_columns)
        extra = set(actual_columns) - set(expected)
        msg = "CSV header mismatch."
        if missing:
            msg += f" Missing columns: {missing}."
        if extra:
            msg += f" Unexpected columns: {extra}."
        return {"status": "error", "message": msg}

    # Pre-check: stores and users tables must have data
    store_count = db.query(Store.id).count()
    user_count = db.query(User.id).count()
    if store_count == 0 or user_count == 0:
        return {
            "status": "error",
            "message": "Please upload stores and users master data before uploading mappings. "
                       f"Found {store_count} stores and {user_count} users in database.",
        }

    # Pre-load all store_id -> id and username -> id mappings for fast lookup
    store_map = {
        s.store_id: s.id
        for s in db.query(Store.id, Store.store_id).all()
    }
    user_map = {
        u.username: u.id
        for u in db.query(User.id, User.username).all()
    }

    # Pre-load existing PJP combos for duplicate detection against DB
    existing_pjps = set()
    for pjp in db.query(
        PermanentJourneyPlan.user_id,
        PermanentJourneyPlan.store_id,
        PermanentJourneyPlan.date,
    ).all():
        existing_pjps.add((pjp.user_id, pjp.store_id, str(pjp.date)))

    # Process in chunks
    chunks = pd.read_csv(
        io.StringIO(content_str),
        chunksize=CHUNK_SIZE,
        dtype=str,
        keep_default_na=False,
    )

    for chunk in chunks:
        for idx, row in chunk.iterrows():
            row_num = idx + 2
            total_rows += 1

            raw = {col: clean_string_field(row.get(col, "")) for col in MAPPING_EXPECTED_COLUMNS}

            # Pydantic validation
            try:
                validated = MappingRowSchema(**raw)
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

            # Resolve username -> user_id
            if validated.username not in user_map:
                errors.append({
                    "row": row_num,
                    "column": "username",
                    "value": validated.username,
                    "reason": f"User '{validated.username}' does not exist in users table",
                })
                continue

            # Resolve store_id -> stores.id
            if validated.store_id not in store_map:
                errors.append({
                    "row": row_num,
                    "column": "store_id",
                    "value": validated.store_id,
                    "reason": f"Store '{validated.store_id}' does not exist in stores table",
                })
                continue

            user_pk = user_map[validated.username]
            store_pk = store_map[validated.store_id]
            date_str = str(validated.date) if validated.date else None

            # Check duplicate within file
            combo_key = (validated.username, validated.store_id, date_str)
            if combo_key in seen_combos:
                errors.append({
                    "row": row_num,
                    "column": "username+store_id+date",
                    "value": f"{validated.username}, {validated.store_id}, {date_str}",
                    "reason": f"Duplicate mapping (first seen in row {seen_combos[combo_key]})",
                })
                continue
            seen_combos[combo_key] = row_num

            # Check duplicate in DB
            if (user_pk, store_pk, date_str) in existing_pjps:
                errors.append({
                    "row": row_num,
                    "column": "username+store_id+date",
                    "value": f"{validated.username}, {validated.store_id}, {date_str}",
                    "reason": "This mapping already exists in the database",
                })
                continue

            pjp_dict = {
                "user_id": user_pk,
                "store_id": store_pk,
                "date": validated.date,
                "is_active": validated.is_active,
            }
            valid_rows.append(pjp_dict)

        # Bulk insert this chunk
        if valid_rows:
            db.bulk_insert_mappings(PermanentJourneyPlan, valid_rows)
            db.commit()
            valid_rows = []

    if valid_rows:
        db.bulk_insert_mappings(PermanentJourneyPlan, valid_rows)
        db.commit()

    elapsed = round(time.time() - start_time, 3)
    successful = total_rows - len(errors)

    return {
        "status": "completed",
        "file_type": "store_user_mapping",
        "total_rows": total_rows,
        "successful": successful,
        "failed": len(errors),
        "time_taken_seconds": elapsed,
        "errors": errors,
    }
