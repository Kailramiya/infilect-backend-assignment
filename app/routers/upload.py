import time
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from uuid import uuid4

from app.database import get_db
from app.config import MAX_FILE_SIZE, CHUNK_SIZE
from app.services.store_service import process_stores_csv
from app.services.user_service import process_users_csv
from app.services.pjp_service import process_mapping_csv

router = APIRouter(prefix="/api/upload", tags=["Upload"])

# In-memory task status store (for async large-file processing)
task_store: dict[str, dict] = {}


async def _read_and_validate_file(file: UploadFile) -> bytes:
    """Read uploaded file and perform basic checks."""
    if not file.filename or not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted.")

    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Max size: {MAX_FILE_SIZE // (1024*1024)} MB.",
        )
    return content


@router.post("/stores")
async def upload_stores(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = None,
    db: Session = Depends(get_db),
):
    """
    Upload stores master CSV file.
    - Small files (< 50K rows): processed synchronously, result returned immediately.
    - Large files (>= 50K rows): processed in background, returns task_id for polling.
    """
    content = await _read_and_validate_file(file)

    # Estimate row count (rough: count newlines)
    estimated_rows = content.count(b"\n") - 1

    if estimated_rows >= 50000 and background_tasks is not None:
        # Async processing for large files
        task_id = str(uuid4())
        task_store[task_id] = {"status": "processing", "file_type": "stores_master"}

        def _bg_task(content_bytes, tid):
            from app.database import SessionLocal
            bg_db = SessionLocal()
            try:
                result = process_stores_csv(bg_db, content_bytes)
                task_store[tid] = result
            except Exception as e:
                task_store[tid] = {"status": "error", "message": str(e)}
            finally:
                bg_db.close()

        background_tasks.add_task(_bg_task, content, task_id)
        return {
            "status": "processing",
            "task_id": task_id,
            "estimated_rows": estimated_rows,
            "message": f"Large file detected (~{estimated_rows} rows). Processing in background. "
                       f"Poll GET /api/upload/status/{task_id} for results.",
        }

    # Synchronous processing
    return process_stores_csv(db, content)


@router.post("/users")
async def upload_users(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Upload users master CSV file. Processed synchronously (typically small files)."""
    content = await _read_and_validate_file(file)
    return process_users_csv(db, content)


@router.post("/mapping")
async def upload_mapping(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """
    Upload store-user mapping CSV file.
    Requires stores and users to be uploaded first.
    """
    content = await _read_and_validate_file(file)
    return process_mapping_csv(db, content)


@router.get("/status/{task_id}")
async def get_task_status(task_id: str):
    """Poll for async task status (used for large file uploads)."""
    if task_id not in task_store:
        raise HTTPException(status_code=404, detail="Task not found.")
    return task_store[task_id]
