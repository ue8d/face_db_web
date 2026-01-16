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
    aligned_face_count: int = 0  # DFL training face count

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


class VideoCastMember(BaseModel):
    person_id: int
    person_name: str
    thumbnail_path: Optional[str] = None
    confidence: Optional[float] = None


class VideoResponse(VideoBase):
    id: int
    filename: str
    file_path: str
    duration_seconds: Optional[int] = None
    status: str
    uploaded_at: datetime
    processed_at: Optional[datetime] = None
    cast: List[VideoCastMember] = []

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


# ===========================================
# DeepFaceLab Schemas
# ===========================================
class DFLExtractRequest(BaseModel):
    video_id: int
    person_id: int


class DFLJobResponse(BaseModel):
    id: int
    video_id: int
    person_id: int
    status: str
    progress_percent: int
    output_path: Optional[str] = None
    face_count: int = 0
    error_message: Optional[str] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    video_name: Optional[str] = None
    person_name: Optional[str] = None

    class Config:
        from_attributes = True


class DFLJobListResponse(BaseModel):
    items: List[DFLJobResponse]
    total: int


class DFLModelCreate(BaseModel):
    name: str
    description: Optional[str] = None
    model_type: str = "SAEHD"


class DFLModelResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    model_type: str
    file_count: int = 0
    total_size_bytes: int = 0
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class DFLModelListResponse(BaseModel):
    items: List[DFLModelResponse]
    total: int


class DFLTrainingStartRequest(BaseModel):
    model_id: int
    src_person_id: int
    dst_person_id: int
    batch_size: int = 8
    target_iterations: int = 100000


class DFLTrainingJobResponse(BaseModel):
    id: int
    model_id: int
    src_person_id: int
    dst_person_id: int
    batch_size: int
    target_iterations: int
    status: str
    current_iteration: int
    loss_src: Optional[float] = None
    loss_dst: Optional[float] = None
    preview_image_path: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    stopped_at: Optional[datetime] = None
    model_name: Optional[str] = None
    src_person_name: Optional[str] = None
    dst_person_name: Optional[str] = None
    progress_percent: float = 0.0

    class Config:
        from_attributes = True


class DFLTrainingJobListResponse(BaseModel):
    items: List[DFLTrainingJobResponse]
    total: int


class DFLModelCreateFromScratch(BaseModel):
    """Request schema for creating a new SAEHD model from scratch."""
    name: str
    description: Optional[str] = None
    model_type: str = "SAEHD"
    resolution: int = 224  # 64, 128, 224, 256, 320, 384, 448, 512
    face_type: str = "wf"  # wf, f, head
    architecture: str = "df"  # df, liae


# ===========================================
# Aligned Face (Unified Face Database)
# ===========================================
class AlignedFaceResponse(BaseModel):
    """Response schema for aligned face."""
    id: int
    person_id: int
    image_path: str
    source_type: str
    source_id: Optional[int] = None
    quality_score: Optional[float] = None
    is_primary: int = 0
    created_at: datetime
    
    class Config:
        from_attributes = True


class AlignedFaceListResponse(BaseModel):
    """Response schema for list of aligned faces."""
    items: List[AlignedFaceResponse]
    total: int
