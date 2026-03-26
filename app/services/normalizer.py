import re


def normalize_lookup_value(value: str) -> str:
    """
    Normalize a lookup field value before get-or-create.

    Steps:
    1. Strip leading/trailing whitespace
    2. Collapse multiple internal spaces to a single space
    3. Title-case the result

    This prevents duplicates like:
    - "Reliance  Fresh" vs "Reliance Fresh"
    - "india" vs "INDIA" vs "India"
    - " India " vs "India"
    """
    if not value:
        return value
    value = value.strip()
    value = re.sub(r"\s+", " ", value)
    value = value.title()
    return value


def clean_string_field(value) -> str:
    """Strip whitespace from a string field. Handle NaN/None."""
    if value is None:
        return ""
    value = str(value).strip()
    if value.lower() == "nan":
        return ""
    return value


def parse_float_safe(value, field_name: str):
    """Parse a value to float, returning (value, error) tuple."""
    if value is None or (isinstance(value, str) and value.strip() == ""):
        return 0.0, None
    try:
        return float(value), None
    except (ValueError, TypeError):
        return None, f"{field_name} must be a number, got '{value}'"
