import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException
from app.models.schemas import ScriptRequest, ScriptResponse
from app.services import claude_service, db

router = APIRouter(prefix="/scripts", tags=["scripts"])


@router.post("/generate", response_model=ScriptResponse)
async def generate_scripts(req: ScriptRequest):
    job_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc).isoformat()

    try:
        scripts = await claude_service.generate_scripts(req)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Script generation failed: {e}")

    await db.save_job(job_id, req.topic, created_at)
    await db.update_job_scripts(job_id, [s.model_dump() for s in scripts])

    return ScriptResponse(job_id=job_id, topic=req.topic, scripts=scripts)
