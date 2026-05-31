import httpx
import asyncio
from app.config import settings
from app.models.schemas import VideoFormat, VideoStatus, VideoJob, Platform

HEYGEN_API_BASE = "https://api.heygen.com"

# HeyGen aspect ratio codes
FORMAT_MAP = {
    VideoFormat.landscape: "16:9",
    VideoFormat.portrait: "9:16",
    VideoFormat.square: "1:1",
}


async def create_video(
    job_id: str,
    platform: Platform,
    script: str,
    video_format: VideoFormat = VideoFormat.landscape,
    avatar_id: str | None = None,
    voice_id: str | None = None,
) -> VideoJob:
    avatar = avatar_id or settings.heygen_avatar_id
    voice = voice_id or settings.heygen_voice_id
    headers = {
        "X-Api-Key": settings.heygen_api_key,
        "Content-Type": "application/json",
    }

    payload: dict = {
        "video_inputs": [
            {
                "character": {
                    "type": "avatar",
                    "avatar_id": avatar,
                    "avatar_style": "normal",
                },
                "voice": {
                    "type": "text",
                    "input_text": script,
                    "speed": 1.0,
                },
            }
        ],
        "dimension": {"width": _width(video_format), "height": _height(video_format)},
        "aspect_ratio": FORMAT_MAP[video_format],
        "test": False,
    }

    if voice:
        payload["video_inputs"][0]["voice"]["voice_id"] = voice

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            f"{HEYGEN_API_BASE}/v2/video/generate",
            headers=headers,
            json=payload,
        )
        resp.raise_for_status()
        data = resp.json()

    heygen_video_id = data.get("data", {}).get("video_id") or data.get("video_id")
    return VideoJob(
        job_id=job_id,
        platform=platform,
        heygen_video_id=heygen_video_id,
        status=VideoStatus.processing,
    )


async def poll_video_status(heygen_video_id: str, max_wait: int = 600) -> VideoJob:
    """Poll HeyGen until the video is ready (or failed), up to max_wait seconds."""
    headers = {"X-Api-Key": settings.heygen_api_key}
    interval = 10
    elapsed = 0

    async with httpx.AsyncClient(timeout=15) as client:
        while elapsed < max_wait:
            resp = await client.get(
                f"{HEYGEN_API_BASE}/v1/video_status.get",
                headers=headers,
                params={"video_id": heygen_video_id},
            )
            resp.raise_for_status()
            data = resp.json().get("data", {})
            status = data.get("status", "").lower()

            if status == "completed":
                return VideoJob(
                    job_id="",
                    platform=Platform.youtube,  # caller patches this
                    heygen_video_id=heygen_video_id,
                    status=VideoStatus.completed,
                    video_url=data.get("video_url"),
                    thumbnail_url=data.get("thumbnail_url"),
                )
            if status in ("failed", "error"):
                return VideoJob(
                    job_id="",
                    platform=Platform.youtube,
                    heygen_video_id=heygen_video_id,
                    status=VideoStatus.failed,
                    error=data.get("error", "HeyGen render failed"),
                )

            await asyncio.sleep(interval)
            elapsed += interval

    return VideoJob(
        job_id="",
        platform=Platform.youtube,
        heygen_video_id=heygen_video_id,
        status=VideoStatus.failed,
        error="Timeout waiting for HeyGen video",
    )


def _width(fmt: VideoFormat) -> int:
    return {VideoFormat.landscape: 1920, VideoFormat.portrait: 1080, VideoFormat.square: 1080}[fmt]


def _height(fmt: VideoFormat) -> int:
    return {VideoFormat.landscape: 1080, VideoFormat.portrait: 1920, VideoFormat.square: 1080}[fmt]
