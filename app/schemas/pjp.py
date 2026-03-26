import datetime as dt
from pydantic import BaseModel, field_validator
from typing import Optional, Any


class MappingRowSchema(BaseModel):
    """Validates a single row from store_user_mapping.csv"""

    username: str
    store_id: str
    date: Any = None  # Accept any, validate manually
    is_active: Optional[bool] = True

    @field_validator("username")
    @classmethod
    def validate_username(cls, v):
        v = v.strip()
        if not v:
            raise ValueError("username is required and cannot be empty")
        return v

    @field_validator("store_id")
    @classmethod
    def validate_store_id(cls, v):
        v = v.strip()
        if not v:
            raise ValueError("store_id is required and cannot be empty")
        return v

    @field_validator("date", mode="before")
    @classmethod
    def validate_date(cls, v):
        if v is None or (isinstance(v, str) and not v.strip()):
            return None
        if isinstance(v, dt.date):
            return v
        if isinstance(v, str):
            v = v.strip()
            try:
                parsed = dt.datetime.strptime(v, "%Y-%m-%d").date()
            except ValueError:
                raise ValueError(f"invalid date format: '{v}' (expected YYYY-MM-DD)")
            if parsed.year > 2050:
                raise ValueError(f"date '{v}' is suspiciously far in the future (year > 2050)")
            return parsed
        raise ValueError(f"invalid date value: '{v}'")

    @field_validator("is_active", mode="before")
    @classmethod
    def validate_is_active(cls, v):
        if v is None:
            return True
        if isinstance(v, bool):
            return v
        if isinstance(v, str):
            v = v.strip().lower()
            if v in ("true", "1", "yes"):
                return True
            if v in ("false", "0", "no"):
                return False
            raise ValueError(f"is_active must be True or False, got '{v}'")
        return bool(v)


MAPPING_EXPECTED_COLUMNS = ["username", "store_id", "date", "is_active"]
