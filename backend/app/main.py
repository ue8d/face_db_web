"""
Face DB Web - FastAPI Application Entry Point
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from app.config import get_settings
from app.database import engine, Base
from app.routers import auth_router, persons_router, videos_router, jobs_router, dashboard_router, search_router, dfl_router

settings = get_settings()

# Ensure data directories exist before app starts
os.makedirs(settings.videos_dir, exist_ok=True)
os.makedirs(settings.faces_dir, exist_ok=True)
os.makedirs(settings.models_dir, exist_ok=True)
os.makedirs("/data/dfl_exports", exist_ok=True)  # DFL export directory
os.makedirs("/data/dfl_models", exist_ok=True)  # DFL models directory
os.makedirs("/data/dfl_workspaces", exist_ok=True)  # DFL training workspaces


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup: Create database tables
    Base.metadata.create_all(bind=engine)
    
    # Setup pretrained model if needed
    try:
        from scripts.setup_pretrained_model import main as setup_pretrained
        setup_pretrained()
    except Exception as e:
        print(f"Warning: Could not setup pretrained model: {e}")
    
    yield
    
    # Shutdown: Cleanup if needed
    pass


# Create FastAPI application
app = FastAPI(
    title="Face DB Web",
    description="動画から人物の顔を自動検出・認識し、タグ付けを行うWebアプリケーション",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for faces
app.mount("/faces", StaticFiles(directory=settings.faces_dir), name="faces")

# Include routers
app.include_router(auth_router, prefix="/api")
app.include_router(persons_router, prefix="/api")
app.include_router(videos_router, prefix="/api")
app.include_router(jobs_router, prefix="/api")
app.include_router(dashboard_router, prefix="/api")
app.include_router(search_router, prefix="/api")
app.include_router(dfl_router, prefix="/api")


@app.get("/")
async def root():
    """Root endpoint."""
    return {"message": "Face DB Web API", "version": "1.0.0"}


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}
