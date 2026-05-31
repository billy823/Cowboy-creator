import os
import httpx
import tempfile
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from app.config import settings

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def _get_credentials() -> Credentials:
    token_file = settings.youtube_token_file
    if os.path.exists(token_file):
        creds = Credentials.from_authorized_user_file(token_file, SCOPES)
        if creds and creds.valid:
            return creds

    client_config = {
        "installed": {
            "client_id": settings.youtube_client_id,
            "client_secret": settings.youtube_client_secret,
            "redirect_uris": ["urn:ietf:wg:oauth:2.0:oob", "http://localhost"],
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
        }
    }
    flow = InstalledAppFlow.from_client_config(client_config, SCOPES)
    creds = flow.run_local_server(port=0)
    with open(token_file, "w") as f:
        f.write(creds.to_json())
    return creds


async def upload_video(
    video_url: str,
    title: str,
    description: str,
    hashtags: list[str],
) -> dict:
    # Download video to temp file
    async with httpx.AsyncClient(timeout=120) as client:
        resp = await client.get(video_url)
        resp.raise_for_status()

    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
        tmp.write(resp.content)
        tmp_path = tmp.name

    try:
        creds = _get_credentials()
        youtube = build("youtube", "v3", credentials=creds)

        tags = hashtags[:500]  # YouTube tag limit
        full_description = description + "\n\n" + " ".join(f"#{h}" for h in hashtags)

        body = {
            "snippet": {
                "title": title[:100],
                "description": full_description[:5000],
                "tags": tags,
                "categoryId": "22",  # People & Blogs
            },
            "status": {"privacyStatus": "public"},
        }

        media = MediaFileUpload(tmp_path, mimetype="video/mp4", resumable=True)
        request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

        response = None
        while response is None:
            _, response = request.next_chunk()

        video_id = response["id"]
        return {
            "post_id": video_id,
            "post_url": f"https://www.youtube.com/watch?v={video_id}",
        }
    finally:
        os.unlink(tmp_path)
