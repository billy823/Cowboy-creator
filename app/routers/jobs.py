import json
from fastapi import APIRouter, HTTPException
from app.services import db

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("/")
async def list_jobs():
    jobs = await db.list_jobs()
    return _parse_jobs(jobs)


@router.get("/{job_id}")
async def get_job(job_id: str):
    job = await db.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return _parse_jobs([job])[0]


def _parse_jobs(jobs: list[dict]) -> list[dict]:
    parsed = []
    for j in jobs:
        entry = dict(j)
        for field in ("scripts", "video_jobs", "publish_results"):
            if entry.get(field):
                entry[field] = json.loads(entry[field])
        parsed.append(entry)
    return parsed
