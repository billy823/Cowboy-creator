import httpx
import asyncio
import tempfile
import os
from app.config import settings

TIKTOK_API_BASE = "https://open.tiktokapis.com/v2"


def _build_caption(caption: str, description: str, hashtags: list[str]) -> str:
    """Build the TikTok post caption (maps to their 'title' field, max 2200 chars)."""
    tags = " ".join(f"#{h}" for h in hashtags[:20])
    # Prefer the dedicated short caption; fall back to description
    text = caption or description
    full = f"{text}\n\n{tags}".strip()
    return full[:2200]


async def _poll_publish_status(publish_id: str, access_token: str, max_wait: int = 60) -> str | None:
    """Poll TikTok publish status to get the share URL once processing is done."""
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json; charset=UTF-8",
    }
    interval = 5
    elapsed = 0
    async with httpx.AsyncClient(timeout=15) as client:
        while elapsed < max_wait:
            await asyncio.sleep(interval)
            elapsed += interval
            try:
                resp = await client.post(
                    f"{TIKTOK_API_BASE}/post/publish/status/fetch/",
                    headers=headers,
                    json={"publish_id": publish_id},
                )
                if resp.status_code != 200:
                    continue
                data = resp.json().get("data", {})
                status = data.get("status", "")
                if status == "PUBLISH_COMPLETE":
                    # share_url is returned when available
                    return data.get("share_url") or data.get("publicaly_available_post_id")
                if status in ("FAILED", "CANCELLED"):
                    return None
            except Exception:
                continue
    return None


async def upload_video(
    video_url: str,
    title: str,
    caption: str,
    description: str,
    hashtags: list[str],
) -> dict:
    access_token = settings.tiktok_access_token
    post_caption = _build_caption(caption, description, hashtags)

    # Download the video
    async with httpx.AsyncClient(timeout=120) as client:
        dl = await client.get(video_url)
        dl.raise_for_status()

    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
        tmp.write(dl.content)
        tmp_path = tmp.name

    file_size = os.path.getsize(tmp_path)

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json; charset=UTF-8",
    }

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            init_resp = await client.post(
                f"{TIKTOK_API_BASE}/post/publish/video/init/",
                headers=headers,
                json={
                    "post_info": {
                        "title": post_caption,
                        "privacy_level": "PUBLIC_TO_EVERYONE",
                        "disable_duet": False,
                        "disable_comment": False,
                        "disable_stitch": False,
                        "video_cover_timestamp_ms": 1000,
                    },
                    "source_info": {
                        "source": "FILE_UPLOAD",
                        "video_size": file_size,
                        "chunk_size": file_size,
                        "total_chunk_count": 1,
                    },
                },
            )
            init_resp.raise_for_status()
            init_data = init_resp.json()["data"]
            publish_id = init_data["publish_id"]
            upload_url = init_data["upload_url"]

        with open(tmp_path, "rb") as f:
            video_bytes = f.read()

        async with httpx.AsyncClient(timeout=120) as client:
            upload_resp = await client.put(
                upload_url,
                content=video_bytes,
                headers={
                    "Content-Range": f"bytes 0-{file_size - 1}/{file_size}",
                    "Content-Type": "video/mp4",
                },
            )
            upload_resp.raise_for_status()

        # Try to get the actual post URL (TikTok processes asynchronously)
        share_url = await _poll_publish_status(publish_id, access_token)
        post_url = share_url or f"https://www.tiktok.com/creator-center/upload?publish_id={publish_id}"

        return {
            "post_id": publish_id,
            "post_url": post_url,
        }
    finally:
        os.unlink(tmp_path)
