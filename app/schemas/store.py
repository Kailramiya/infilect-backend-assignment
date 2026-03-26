import re
from pydantic import BaseModel, field_validator, model_validator
from typing import Optional


class StoreRowSchema(BaseModel):
    """Validates a single row from stores_master.csv"""

    store_id: str
    store_external_id: Optional[str] = ""
    name: str
    title: str
    store_brand: Optional[str] = ""
    store_type: Optional[str] = ""
    city: Optional[str] = ""
    state: Optional[str] = ""
    country: Optional[str] = ""
    region: Optional[str] = ""
    latitude: Optional[float] = 0.0
    longitude: Optional[float] = 0.0

    @field_validator("store_id")
    @classmethod
    def validate_store_id(cls, v):
        v = v.strip()
        if not v:
            raise ValueError("store_id is required and cannot be empty")
        if len(v) > 255:
            raise ValueError(f"store_id exceeds 255 characters (got {len(v)})")
        return v

    @field_validator("name")
    @classmethod
    def validate_name(cls, v):
        v = v.strip()
        if not v:
            raise ValueError("name is required and cannot be empty")
        if len(v) > 255:
            raise ValueError(f"name exceeds 255 characters (got {len(v)})")
        return v

    @field_validator("title")
    @classmethod
    def validate_title(cls, v):
        v = v.strip()
        if not v:
            raise ValueError("title is required and cannot be empty")
        if len(v) > 255:
            raise ValueError(f"title exceeds 255 characters (got {len(v)})")
        return v

    @field_validator("store_external_id")
    @classmethod
    def validate_store_external_id(cls, v):
        if v is None:
            return ""
        v = v.strip()
        if len(v) > 255:
            raise ValueError(f"store_external_id exceeds 255 characters (got {len(v)})")
        return v

    @field_validator("latitude")
    @classmethod
    def validate_latitude(cls, v):
        if v is None:
            return 0.0
        if not isinstance(v, (int, float)):
            raise ValueError(f"latitude must be a number, got '{v}'")
        if v < -90 or v > 90:
            raise ValueError(f"latitude must be between -90 and 90, got {v}")
        return float(v)

    @field_validator("longitude")
    @classmethod
    def validate_longitude(cls, v):
        if v is None:
            return 0.0
        if not isinstance(v, (int, float)):
            raise ValueError(f"longitude must be a number, got '{v}'")
        if v < -180 or v > 180:
            raise ValueError(f"longitude must be between -180 and 180, got {v}")
        return float(v)

    @field_validator("store_brand", "store_type", "city", "state", "country", "region")
    @classmethod
    def strip_lookup_fields(cls, v):
        if v is None:
            return ""
        return v.strip()


STORE_EXPECTED_COLUMNS = [
    "store_id", "store_external_id", "name", "title", "store_brand",
    "store_type", "city", "state", "country", "region", "latitude", "longitude"
]
