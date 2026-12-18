from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.db.init_db import init_db
from app.ai.router import router as ai_router
from app.api.agent import router as agent_router
from app.modules.attendance.router import router as attendance_router
from app.modules.auth.router import router as auth_router
from app.modules.learning.router import router as learning_router
from app.modules.timesheets.router import router as timesheets_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description="Backend API for the SeaGuide platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(learning_router)
app.include_router(attendance_router)
app.include_router(timesheets_router)
app.include_router(ai_router)
app.include_router(agent_router)

@app.get("/")
def home():
    return {
        "message": "Welcome to SeaGuide Backend!",
        "status": "Running successfully"
    }