import os
from dotenv import load_dotenv

load_dotenv()

# Default: SQLite (zero setup). Set DATABASE_URL in .env for PostgreSQL.
# PostgreSQL example: postgresql://data_ingest:ingest123@localhost:5432/data_ingestion
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./data_ingestion.db"
)

# Chunking config for large file processing
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "5000"))

# Max file size in bytes (100 MB)
MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", str(100 * 1024 * 1024)))
