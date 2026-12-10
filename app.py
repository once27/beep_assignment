"""FastAPI HTTP server exposing the job feed search endpoint."""
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from jobfeed import feed

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "jobs.json"

app = FastAPI(title="Job Feed API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)


@app.get("/jobs")
def get_jobs(
    city: str | None = None,
    q: str | None = None,
    fresher_only: bool = True,
):
    """Return filtered, deduplicated job postings sorted newest first."""
    jobs = feed.load(DATA_PATH)
    return feed.search(jobs, city=city, role_contains=q, fresher_only=fresher_only)
