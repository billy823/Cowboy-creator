import json
import anthropic
from app.config import settings
from app.models.schemas import Platform, PlatformScript, ScriptRequest

_client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

PLATFORM_GUIDELINES = {
    Platform.youtube: (
        "YouTube: 60-300 seconds, SEO-optimized title, detailed description with timestamps and keywords. "
        "Hook in first 5 seconds. Conversational but authoritative tone."
    ),
    Platform.tiktok: (
        "TikTok: 15-60 seconds, punchy opening line, trending hooks, ultra-conversational and fast-paced. "
        "Caption must grab attention in the first line since most users see it collapsed."
    ),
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
- "title": attention-grabbing title optimized for that platform
- "script": full spoken script the avatar will read (include natural pauses with [...])
- "hashtags": array of platform-appropriate hashtags (strings, no #)
- "description": long-form post description — for YouTube this is the full video description with keywords; for TikTok this is a 2-3 sentence expansion of the caption
- "caption": short punchy ready-to-post caption (1-3 lines max) — for TikTok this is what appears as the post text; for YouTube this is a Shorts-style hook caption. Start with a strong first line that works when collapsed.
- "duration_hint": estimated read-time (e.g. "~45 seconds")

Important:
- The script should feel natural when spoken aloud by an AI avatar presenter
- Make each platform version distinct in tone and structure
- The caption must be copy-paste ready — include relevant emoji where natural"""


async def generate_scripts(req: ScriptRequest) -> list[PlatformScript]:
    prompt = _build_prompt(req)

    message = _client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4096,
        system="You are a professional video marketing scriptwriter. Always return valid JSON arrays only, no extra text.",
        messages=[{"role": "user", "content": prompt}],
    )

    raw = message.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    data = json.loads(raw)
    return [PlatformScript(**item) for item in data]
