"""
Face DB Web - Routers Package
"""
from app.routers.auth import router as auth_router
from app.routers.persons import router as persons_router
from app.routers.videos import router as videos_router
from app.routers.jobs import router as jobs_router
from app.routers.dashboard import router as dashboard_router
from app.routers.search import router as search_router
from app.routers.dfl import router as dfl_router

__all__ = [
    "auth_router",
    "persons_router",
    "videos_router",
    "jobs_router",
    "dashboard_router",
    "search_router",
    "dfl_router",
]
