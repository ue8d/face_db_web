"""
Face DB Web - Pydantic Schemas
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel


# ===========================================
# Authentication Schemas
# ===========================================
class LoginRequest(BaseModel):
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ===========================================
# Person Schemas
# ===========================================
class PersonBase(BaseModel):
    name: str = "未登録"
    note: Optional[str] = None


class PersonCreate(PersonBase):
    pass


class PersonUpdate(BaseModel):
    name: Optional[str] = None
    note: Optional[str] = None


class PersonResponse(PersonBase):
    id: int
    thumbnail_path: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    embedding_count: int = 0
    appearance_count: int = 0

    class Config:
        from_attributes = True


class PersonListResponse(BaseModel):
    items: List[PersonResponse]
    total: int
    page: int
    page_size: int


class PersonMergeRequest(BaseModel):
    source_id: int  # Person to be merged (will be deleted)
    target_id: int  # Person to keep


# ===========================================
# Video Schemas
# ===========================================
class VideoBase(BaseModel):
    original_name: str


class VideoResponse(VideoBase):
    id: int
    filename: str
    file_path: str
    duration_seconds: Optional[int] = None
    status: str
    uploaded_at: datetime
    processed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class VideoListResponse(BaseModel):
    items: List[VideoResponse]
    total: int
    page: int
    page_size: int


# ===========================================
# Processing Job Schemas
# ===========================================
class JobResponse(BaseModel):
    id: int
    video_id: int
    status: str
    progress_percent: int
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class JobListResponse(BaseModel):
    items: List[JobResponse]
    total: int


# ===========================================
# Video Appearance Schemas
# ===========================================
class AppearanceResponse(BaseModel):
    id: int
    video_id: int
    person_id: int
    timestamp_start: Optional[float] = None
    timestamp_end: Optional[float] = None
    confidence: Optional[float] = None
    face_image_path: Optional[str] = None
    person_name: Optional[str] = None
    video_name: Optional[str] = None

    class Config:
        from_attributes = True


# ===========================================
# Dashboard Schemas
# ===========================================
class DashboardStats(BaseModel):
    total_videos: int
    processed_videos: int
    processing_videos: int
    total_persons: int
    recent_persons: List[PersonResponse]
