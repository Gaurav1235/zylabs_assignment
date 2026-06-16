from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db
from app.logging_config import configure_logging
from app.routers import chat, sessions, workflow


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    init_db()
    await workflow.resume_interrupted_runs()
    yield


app = FastAPI(title="AI Research Copilot API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(sessions.router, prefix="/api/sessions", tags=["sessions"])
app.include_router(workflow.router, prefix="/api/sessions", tags=["workflow"])
app.include_router(chat.router, prefix="/api/sessions", tags=["chat"])


@app.get("/api/health", tags=["health"])
def health_check():
    return {"status": "ok"}
