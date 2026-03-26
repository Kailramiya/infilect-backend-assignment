# Data Ingestion API

Backend service for uploading, validating, and ingesting retail CSV data into a SQL database.

## Quick Start

```bash
# 1. Create virtual environment
python3 -m venv venv
source venv/bin/activate    # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the server
uvicorn app.main:app --reload --port 8000
```

The API is now live at **http://localhost:8000**. Interactive docs at **http://localhost:8000/docs**.

## Using PostgreSQL (Optional)

By default, the app uses SQLite (zero setup). To use PostgreSQL:

```bash
# Create .env file
echo 'DATABASE_URL=postgresql://user:password@localhost:5432/data_ingestion' > .env
```

## API Endpoints

### Upload Stores
```bash
curl -X POST http://localhost:8000/api/upload/stores \
  -F "file=@../data/stores_master.csv"
```

### Upload Users
```bash
curl -X POST http://localhost:8000/api/upload/users \
  -F "file=@../data/users_master.csv"
```

### Upload Mapping (after stores + users)
```bash
curl -X POST http://localhost:8000/api/upload/mapping \
  -F "file=@../data/store_user_mapping.csv"
```

### Upload 500K Stores (async)
```bash
# Returns task_id immediately
curl -X POST http://localhost:8000/api/upload/stores \
  -F "file=@../data/stores_master_500k.csv"

# Poll for results
curl http://localhost:8000/api/upload/status/{task_id}
```

## Upload Order

1. **First:** `stores_master.csv` and `users_master.csv` (in any order)
2. **Then:** `store_user_mapping.csv` (requires both stores and users to exist)

## Response Format

```json
{
  "status": "completed",
  "file_type": "stores_master",
  "total_rows": 100,
  "successful": 87,
  "failed": 13,
  "time_taken_seconds": 0.42,
  "errors": [
    {
      "row": 7,
      "column": "store_id",
      "value": "STR-0004",
      "reason": "Duplicate store_id (first seen in row 5)"
    }
  ]
}
```

## Project Structure

```
data_ingestion/
├── app/
│   ├── main.py              # FastAPI app + startup
│   ├── config.py            # Settings (DB URL, chunk size)
│   ├── database.py          # SQLAlchemy engine + session
│   ├── models/              # ORM models (lookups, store, user, pjp)
│   ├── schemas/             # Pydantic validation schemas
│   ├── services/            # Business logic (ingestion, normalization)
│   └── routers/             # API endpoints
├── tests/
├── requirements.txt
├── APPROACH.md              # Written approach document
└── README.md
```
