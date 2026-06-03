from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum


class Platform(str, Enum):
    youtube = "youtube"
    tiktok = "tiktok"


class VideoFormat(str, Enum):
    landscape = "landscape"   # 16:9  – YouTube / Facebook
    portrait = "portrait"     # 9:16  – TikTok / Instagram Reels
    square = "square"         # 1:1   – Instagram feed


class ScriptRequest(BaseModel):
    topic: str = Field(..., description="The marketing/sales topic or product to promote")
    platforms: List[Platform] = Field(default_factory=lambda: list(Platform))
    tone: str = Field(default="engaging and persuasive")
    duration_seconds: int = Field(default=60, ge=15, le=300)
    call_to_action: Optional[str] = None
    extra_context: Optional[str] = None


class PlatformScript(BaseModel):
    platform: Platform
    title: str
    script: str          # spoken avatar script
    hashtags: List[str]
    description: str     # long-form description (YouTube video description)
    caption: str         # short ready-to-post caption (TikTok caption / YouTube Shorts caption)
    duration_hint: str


class ScriptResponse(BaseModel):
    job_id: str
    topic: str
    scripts: List[PlatformScript]


class VideoRequest(BaseModel):
    job_id: str
    platform: Platform
    script: str
    video_format: VideoFormat = VideoFormat.landscape
    avatar_id: Optional[str] = None  # falls back to settings


class VideoStatus(str, Enum):
    pending = "pending"
    processing = "processing"
    completed = "completed"
    failed = "failed"


class VideoJob(BaseModel):
    job_id: str
    platform: Platform
    heygen_video_id: Optional[str] = None
    status: VideoStatus = VideoStatus.pending
    video_url: Optional[str] = None
    thumbnail_url: Optional[str] = None
    error: Optional[str] = None


class PublishRequest(BaseModel):
    job_id: str
    platform: Platform
    video_url: str
    title: str
    description: str
    caption: Optional[str] = None        # short post caption (TikTok / YouTube Shorts)
    hashtags: List[str] = Field(default_factory=list)
    scheduled_time: Optional[str] = None  # ISO-8601, None = publish immediately


class PublishResult(BaseModel):
    job_id: str
    platform: Platform
    success: bool
    post_id: Optional[str] = None
    post_url: Optional[str] = None
    error: Optional[str] = None


class JobRecord(BaseModel):
    job_id: str
    topic: str
    created_at: str
    scripts: Optional[str] = None       # JSON string
    video_jobs: Optional[str] = None    # JSON string
    publish_results: Optional[str] = None  # JSON string
