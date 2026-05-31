import httpx
import tempfile
import os
from app.config import settings

TIKTOK_API_BASE = "https://open.tiktokapis.com/v2"


async def upload_video(
    video_url: str,
    title: str,
    description: str,
    hashtags: list[str],
) -> dict:
    access_token = settings.tiktok_access_token
    caption = f"{description}\n" + " ".join(f"#{h}" for h in hashtags[:20])
    caption = caption[:2200]

    # Download video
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
            # Step 1: Init upload
            init_resp = await client.post(
                f"{TIKTOK_API_BASE}/post/publish/video/init/",
                headers=headers,
                json={
                    "post_info": {
                        "title": caption,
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

        # Step 2: Upload file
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

        return {
            "post_id": publish_id,
            "post_url": f"https://www.tiktok.com/",
        }
    finally:
        os.unlink(tmp_path)
