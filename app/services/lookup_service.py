from sqlalchemy.orm import Session
from app.models.lookups import LOOKUP_MODELS
from app.services.normalizer import normalize_lookup_value


class LookupCache:
    """
    In-memory cache for lookup tables. Minimizes DB hits during ingestion.

    On first use, loads all existing values from DB.
    On get_or_create, checks cache first, then DB, then creates.
    """

    def __init__(self):
        self._cache: dict[str, dict[str, int]] = {}
        self._loaded: set[str] = set()

    def _load_table(self, db: Session, field_name: str):
        """Pre-load all existing values for a lookup table."""
        if field_name in self._loaded:
            return
        model = LOOKUP_MODELS[field_name]
        rows = db.query(model.id, model.name).all()
        self._cache[field_name] = {row.name: row.id for row in rows}
        self._loaded.add(field_name)

    def get_or_create(self, db: Session, field_name: str, raw_value: str) -> int | None:
        """
        Look up or create a value in a lookup table.
        Returns the ID, or None if the value is empty.
        """
        if not raw_value or not raw_value.strip():
            return None

        normalized = normalize_lookup_value(raw_value)
        if not normalized:
            return None

        # Ensure cache is loaded
        self._load_table(db, field_name)

        # Check cache
        if normalized in self._cache.get(field_name, {}):
            return self._cache[field_name][normalized]

        # Create new entry
        model = LOOKUP_MODELS[field_name]
        instance = model(name=normalized)
        db.add(instance)
        db.flush()

        self._cache.setdefault(field_name, {})[normalized] = instance.id
        return instance.id

    def reset(self):
        """Clear cache (useful between test runs)."""
        self._cache.clear()
        self._loaded.clear()
