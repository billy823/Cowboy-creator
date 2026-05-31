"""Facebook + Instagram publishing via Meta Graph API."""
import httpx
from app.config import settings

GRAPH_BASE = "https://graph.facebook.com/v21.0"


async def upload_to_facebook(
    video_url: str,
    title: str,
    description: str,
    hashtags: list[str],
) -> dict:
    page_id = settings.facebook_page_id
    token = settings.meta_access_token
    caption = f"{description}\n" + " ".join(f"#{h}" for h in hashtags[:30])

    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            f"{GRAPH_BASE}/{page_id}/videos",
            data={
                "file_url": video_url,
                "title": title[:255],
                "description": caption[:63206],
                "access_token": token,
                "published": "true",
            },
        )
        resp.raise_for_status()
        data = resp.json()

    video_id = data.get("id")
    return {
        "post_id": video_id,
        "post_url": f"https://www.facebook.com/{page_id}/videos/{video_id}",
    }


async def upload_to_instagram(
    video_url: str,
    title: str,
    description: str,
    hashtags: list[str],
) -> dict:
    ig_account_id = settings.instagram_account_id
    token = settings.meta_access_token
    caption = f"{description}\n" + " ".join(f"#{h}" for h in hashtags[:30])

    async with httpx.AsyncClient(timeout=60) as client:
        # Step 1: Create media container
        container_resp = await client.post(
            f"{GRAPH_BASE}/{ig_account_id}/media",
            data={
                "media_type": "REELS",
                "video_url": video_url,
                "caption": caption[:2200],
                "share_to_feed": "true",
                "access_token": token,
            },
        )
        container_resp.raise_for_status()
        container_id = container_resp.json()["id"]

        # Step 2: Publish container
        publish_resp = await client.post(
            f"{GRAPH_BASE}/{ig_account_id}/media_publish",
            data={
                "creation_id": container_id,
                "access_token": token,
            },
        )
        publish_resp.raise_for_status()
        media_id = publish_resp.json()["id"]

    return {
        "post_id": media_id,
        "post_url": f"https://www.instagram.com/p/{media_id}/",
    }
