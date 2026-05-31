from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
from app.services.db import init_db
from app.routers import scripts, videos, publish, jobs


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title="Cowboy Creator",
    description="AI Avatar · Multi-Platform Marketing Video Pipeline",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(scripts.router)
app.include_router(videos.router)
app.include_router(publish.router)
app.include_router(jobs.router)

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
async def dashboard():
    return FileResponse("static/index.html")


@app.get("/health")
async def health():
    return {"status": "ok"}
