import json
from fastapi import APIRouter, HTTPException
from app.models.schemas import PublishRequest, PublishResult, Platform
from app.services import youtube_service, tiktok_service, meta_service, db

router = APIRouter(prefix="/publish", tags=["publish"])


@router.post("/", response_model=PublishResult)
async def publish_video(req: PublishRequest):
    try:
        if req.platform == Platform.youtube:
            result = await youtube_service.upload_video(
                req.video_url, req.title, req.description, req.hashtags
            )
        elif req.platform == Platform.tiktok:
            result = await tiktok_service.upload_video(
                req.video_url, req.title, req.description, req.hashtags
            )
        elif req.platform == Platform.facebook:
            result = await meta_service.upload_to_facebook(
                req.video_url, req.title, req.description, req.hashtags
            )
        elif req.platform == Platform.instagram:
            result = await meta_service.upload_to_instagram(
                req.video_url, req.title, req.description, req.hashtags
            )
        else:
            raise ValueError(f"Unknown platform: {req.platform}")

        publish_result = PublishResult(
            job_id=req.job_id,
            platform=req.platform,
            success=True,
            post_id=result["post_id"],
            post_url=result["post_url"],
        )
    except Exception as e:
        publish_result = PublishResult(
            job_id=req.job_id,
            platform=req.platform,
            success=False,
            error=str(e),
        )

    # Persist result
    existing = await db.get_job(req.job_id)
    results = []
    if existing and existing.get("publish_results"):
        results = json.loads(existing["publish_results"])
    results.append(publish_result.model_dump())
    await db.update_publish_results(req.job_id, results)

    if not publish_result.success:
        raise HTTPException(status_code=500, detail=publish_result.error)

    return publish_result
