import json
import anthropic
from app.config import settings
from app.models.schemas import Platform, PlatformScript, ScriptRequest

_client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

PLATFORM_GUIDELINES = {
    Platform.youtube: "YouTube: 60-300 seconds, SEO-optimized title, detailed description with timestamps, relevant tags. Hook in first 5 seconds.",
    Platform.tiktok: "TikTok: 15-60 seconds, punchy opening, trending hooks, 3-5 niche hashtags. Ultra-conversational, fast-paced.",
    Platform.facebook: "Facebook: 60-180 seconds, storytelling approach, community-focused. Encourage shares and comments.",
    Platform.instagram: "Instagram Reels: 15-90 seconds, visually descriptive action cues, lifestyle-aspirational tone, 5-10 hashtags mix of niche + broad.",
}


def _build_prompt(req: ScriptRequest) -> str:
    guidelines = "\n".join(
        f"- {PLATFORM_GUIDELINES[p]}" for p in req.platforms
    )
    cta = f"\nCall to action: {req.call_to_action}" if req.call_to_action else ""
    extra = f"\nExtra context: {req.extra_context}" if req.extra_context else ""
    platforms_str = ", ".join(p.value for p in req.platforms)

    return f"""You are an expert marketing video scriptwriter for avatar-based video content.

Create platform-optimized video scripts for the following:

Topic/Product: {req.topic}
Tone: {req.tone}
Target duration: ~{req.duration_seconds} seconds{cta}{extra}
Platforms: {platforms_str}

Platform guidelines:
{guidelines}

Return a JSON array (no markdown fences) where each element has:
- "platform": one of {[p.value for p in req.platforms]}
- "title": attention-grabbing title for that platform
- "script": full spoken script the avatar will read (include natural pauses with [...])
- "hashtags": array of platform-appropriate hashtags (strings, no #)
- "description": post description/caption for that platform
- "duration_hint": estimated read-time (e.g. "~45 seconds")

Important: the script should feel natural when spoken aloud by an AI avatar presenter.
Make each platform version distinct, not just copy-pasted."""


async def generate_scripts(req: ScriptRequest) -> list[PlatformScript]:
    prompt = _build_prompt(req)

    message = _client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4096,
        system="You are a professional video marketing scriptwriter. Always return valid JSON arrays only, no extra text.",
        messages=[{"role": "user", "content": prompt}],
    )

    raw = message.content[0].text.strip()
    # Strip markdown code fences if the model included them anyway
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    data = json.loads(raw)
    return [PlatformScript(**item) for item in data]
