"""
Face DB Web - Schemas Package
"""
from app.schemas.schemas import (
    LoginRequest,
    TokenResponse,
    PersonBase,
    PersonCreate,
    PersonUpdate,
    PersonResponse,
    PersonListResponse,
    PersonMergeRequest,
    VideoBase,
    VideoResponse,
    VideoListResponse,
    JobResponse,
    JobListResponse,
    AppearanceResponse,
    DashboardStats,
)

__all__ = [
    "LoginRequest",
    "TokenResponse",
    "PersonBase",
    "PersonCreate",
    "PersonUpdate",
    "PersonResponse",
    "PersonListResponse",
    "PersonMergeRequest",
    "VideoBase",
    "VideoResponse",
    "VideoListResponse",
    "JobResponse",
    "JobListResponse",
    "AppearanceResponse",
    "DashboardStats",
]
