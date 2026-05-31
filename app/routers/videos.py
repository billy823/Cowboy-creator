import asyncio
from fastapi import APIRouter, HTTPException, BackgroundTasks
from app.models.schemas import VideoRequest, VideoJob, VideoStatus
from app.services import heygen_service, db

router = APIRouter(prefix="/videos", tags=["videos"])


@router.post("/create", response_model=VideoJob)
async def create_video(req: VideoRequest, background_tasks: BackgroundTasks):
    try:
        job = await heygen_service.create_video(
            job_id=req.job_id,
            platform=req.platform,
            script=req.script,
            video_format=req.video_format,
            avatar_id=req.avatar_id,
            voice_id=req.voice_id,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"HeyGen video creation failed: {e}")

    # Persist initial state
    existing = await db.get_job(req.job_id)
    video_jobs = []
    if existing and existing.get("video_jobs"):
        import json
        video_jobs = json.loads(existing["video_jobs"])
    video_jobs.append(job.model_dump())
    await db.update_video_jobs(req.job_id, video_jobs)

    # Poll in background
    background_tasks.add_task(_poll_and_update, req.job_id, job)
    return job


async def _poll_and_update(job_id: str, job: VideoJob):
    if not job.heygen_video_id:
        return
    result = await heygen_service.poll_video_status(job.heygen_video_id)
    result.job_id = job_id
    result.platform = job.platform

    import json
    existing = await db.get_job(job_id)
    video_jobs = []
    if existing and existing.get("video_jobs"):
        video_jobs = json.loads(existing["video_jobs"])

    updated = []
    for vj in video_jobs:
        if vj.get("heygen_video_id") == job.heygen_video_id:
            updated.append(result.model_dump())
        else:
            updated.append(vj)
    await db.update_video_jobs(job_id, updated)


@router.get("/status/{heygen_video_id}", response_model=VideoJob)
async def check_video_status(heygen_video_id: str):
    try:
        result = await heygen_service.poll_video_status(heygen_video_id, max_wait=0)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    return result
