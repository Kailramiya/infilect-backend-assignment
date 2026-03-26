import io
import time
import pandas as pd
from sqlalchemy.orm import Session

from app.config import CHUNK_SIZE
from app.models.user import User
from app.schemas.user import UserRowSchema, USER_EXPECTED_COLUMNS
from app.services.normalizer import clean_string_field


def process_users_csv(db: Session, file_content: bytes) -> dict:
    """
    Process a users master CSV file.
    Two-pass approach:
      Pass 1: Validate and insert all users WITHOUT supervisor_id.
      Pass 2: Resolve supervisor_username -> supervisor_id and update.
    """
    start_time = time.time()
    errors = []
    valid_rows = []
    supervisor_map = {}  # username -> supervisor_username (to resolve in pass 2)
    seen_usernames = {}  # track duplicates within file: username -> first row number
    total_rows = 0

    try:
        content_str = file_content.decode("utf-8-sig")
    except UnicodeDecodeError:
        return {"status": "error", "message": "File encoding error. Please use UTF-8."}

    # Validate headers
    reader = pd.read_csv(io.StringIO(content_str), nrows=0)
    actual_columns = [c.strip().lower() for c in reader.columns.tolist()]
    expected = [c.lower() for c in USER_EXPECTED_COLUMNS]
    if actual_columns != expected:
        missing = set(expected) - set(actual_columns)
        extra = set(actual_columns) - set(expected)
        msg = "CSV header mismatch."
        if missing:
            msg += f" Missing columns: {missing}."
        if extra:
            msg += f" Unexpected columns: {extra}."
        return {"status": "error", "message": msg}

    # Read full CSV (users file is small, ~30 rows)
    df = pd.read_csv(io.StringIO(content_str), dtype=str, keep_default_na=False)

    for idx, row in df.iterrows():
        row_num = idx + 2
        total_rows += 1

        raw = {col: clean_string_field(row.get(col, "")) for col in USER_EXPECTED_COLUMNS}

        # Parse user_type to int before validation
        try:
            if raw["user_type"]:
                raw["user_type"] = int(raw["user_type"])
            else:
                raw["user_type"] = 1
        except (ValueError, TypeError):
            errors.append({
                "row": row_num,
                "column": "user_type",
                "value": raw["user_type"],
                "reason": f"user_type must be an integer, got '{raw['user_type']}'",
            })
            continue

        # Pydantic validation
        try:
            validated = UserRowSchema(**raw)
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

        # Check duplicate username within file
        uname = validated.username
        if uname in seen_usernames:
            errors.append({
                "row": row_num,
                "column": "username",
                "value": uname,
                "reason": f"Duplicate username (first seen in row {seen_usernames[uname]})",
            })
            continue
        seen_usernames[uname] = row_num

        # Check duplicate username in DB
        existing = db.query(User.id).filter(User.username == uname).first()
        if existing:
            errors.append({
                "row": row_num,
                "column": "username",
                "value": uname,
                "reason": "username already exists in database",
            })
            continue

        # Store supervisor info for pass 2
        if validated.supervisor_username:
            supervisor_map[uname] = {
                "supervisor_username": validated.supervisor_username,
                "row": row_num,
            }

        # Build user record (no supervisor_id yet)
        user_dict = {
            "username": validated.username,
            "first_name": validated.first_name,
            "last_name": validated.last_name,
            "email": validated.email,
            "user_type": validated.user_type,
            "phone_number": validated.phone_number,
            "supervisor_id": None,
            "is_active": validated.is_active,
        }
        valid_rows.append(user_dict)

    # PASS 1: Bulk insert all valid users without supervisor
    if valid_rows:
        db.bulk_insert_mappings(User, valid_rows)
        db.commit()

    # PASS 2: Resolve supervisor references
    supervisor_errors = []
    if supervisor_map:
        # Build username -> id mapping from DB
        all_users = db.query(User.id, User.username).all()
        username_to_id = {u.username: u.id for u in all_users}

        for username, info in supervisor_map.items():
            sup_username = info["supervisor_username"]
            row_num = info["row"]

            if sup_username not in username_to_id:
                supervisor_errors.append({
                    "row": row_num,
                    "column": "supervisor_username",
                    "value": sup_username,
                    "reason": f"Supervisor '{sup_username}' does not exist in users table",
                })
                continue

            # Update the user's supervisor_id
            user = db.query(User).filter(User.username == username).first()
            if user:
                user.supervisor_id = username_to_id[sup_username]

        db.commit()

    all_errors = errors + supervisor_errors
    elapsed = round(time.time() - start_time, 3)
    successful = total_rows - len(errors)  # supervisor errors are warnings, user was still created

    return {
        "status": "completed",
        "file_type": "users_master",
        "total_rows": total_rows,
        "successful": successful,
        "failed": len(errors),
        "supervisor_warnings": len(supervisor_errors),
        "time_taken_seconds": elapsed,
        "errors": all_errors,
    }
