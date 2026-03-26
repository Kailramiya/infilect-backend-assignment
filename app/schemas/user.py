import re
from pydantic import BaseModel, field_validator
from typing import Optional

VALID_USER_TYPES = {1, 2, 3, 7}
EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
PHONE_REGEX = re.compile(r"^\+?\d{7,15}$")


class UserRowSchema(BaseModel):
    """Validates a single row from users_master.csv"""

    username: str
    first_name: Optional[str] = ""
    last_name: Optional[str] = ""
    email: str
    user_type: int = 1
    phone_number: Optional[str] = ""
    supervisor_username: Optional[str] = ""
    is_active: Optional[bool] = True

    @field_validator("username")
    @classmethod
    def validate_username(cls, v):
        v = v.strip()
        if not v:
            raise ValueError("username is required and cannot be empty")
        if len(v) > 150:
            raise ValueError(f"username exceeds 150 characters (got {len(v)})")
        return v

    @field_validator("first_name", "last_name")
    @classmethod
    def validate_names(cls, v):
        if v is None:
            return ""
        v = v.strip()
        if len(v) > 150:
            raise ValueError(f"name field exceeds 150 characters (got {len(v)})")
        return v

    @field_validator("email")
    @classmethod
    def validate_email(cls, v):
        v = v.strip()
        if not v:
            raise ValueError("email is required and cannot be empty")
        if len(v) > 254:
            raise ValueError(f"email exceeds 254 characters (got {len(v)})")
        if not EMAIL_REGEX.match(v):
            raise ValueError(f"invalid email format: '{v}'")
        return v

    @field_validator("user_type", mode="before")
    @classmethod
    def validate_user_type(cls, v):
        try:
            v = int(v)
        except (ValueError, TypeError):
            raise ValueError(f"user_type must be an integer, got '{v}'")
        if v not in VALID_USER_TYPES:
            raise ValueError(f"user_type must be one of {VALID_USER_TYPES}, got {v}")
        return v

    @field_validator("phone_number")
    @classmethod
    def validate_phone(cls, v):
        if v is None:
            return ""
        v = v.strip()
        if not v:
            return ""
        if not PHONE_REGEX.match(v):
            raise ValueError(f"invalid phone number format: '{v}' (expected digits only, 7-15 chars, optional + prefix)")
        return v

    @field_validator("supervisor_username")
    @classmethod
    def validate_supervisor(cls, v):
        if v is None:
            return ""
        return v.strip()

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


USER_EXPECTED_COLUMNS = [
    "username", "first_name", "last_name", "email", "user_type",
    "phone_number", "supervisor_username", "is_active"
]
