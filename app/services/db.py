import aiosqlite
import json
from app.config import settings


async def init_db():
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                job_id TEXT PRIMARY KEY,
                topic TEXT NOT NULL,
                created_at TEXT NOT NULL,
                scripts TEXT,
                video_jobs TEXT,
                publish_results TEXT
            )
        """)
        await db.commit()


async def save_job(job_id: str, topic: str, created_at: str):
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(
            "INSERT OR IGNORE INTO jobs (job_id, topic, created_at) VALUES (?, ?, ?)",
            (job_id, topic, created_at),
        )
        await db.commit()


async def update_job_scripts(job_id: str, scripts: list):
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(
            "UPDATE jobs SET scripts = ? WHERE job_id = ?",
            (json.dumps(scripts), job_id),
        )
        await db.commit()


async def update_video_jobs(job_id: str, video_jobs: list):
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(
            "UPDATE jobs SET video_jobs = ? WHERE job_id = ?",
            (json.dumps(video_jobs), job_id),
        )
        await db.commit()


async def update_publish_results(job_id: str, results: list):
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(
            "UPDATE jobs SET publish_results = ? WHERE job_id = ?",
            (json.dumps(results), job_id),
        )
        await db.commit()


async def get_job(job_id: str) -> dict | None:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM jobs WHERE job_id = ?", (job_id,)) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None


async def list_jobs() -> list[dict]:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM jobs ORDER BY created_at DESC") as cur:
            rows = await cur.fetchall()
            return [dict(r) for r in rows]
