from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.database import create_tables
from app.routers.upload import router as upload_router

app = FastAPI(
    title="Data Ingestion API",
    description="Retail platform data ingestion service — CSV upload, validation, and ingestion.",
    version="1.0.0",
)

app.include_router(upload_router)

# Serve static files (frontend)
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.on_event("startup")
def on_startup():
    """Create all database tables on startup."""
    create_tables()


@app.get("/")
def root():
    """Serve the frontend UI."""
    return FileResponse(str(STATIC_DIR / "index.html"))
