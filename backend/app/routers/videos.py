"""
Face DB Web - Videos Router
"""
import os
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Video, ProcessingJob
from app.schemas import VideoResponse, VideoListResponse, JobResponse, JobListResponse
from app.routers.auth import verify_token
from app.config import get_settings

router = APIRouter(prefix="/videos", tags=["Videos"])
settings = get_settings()

ALLOWED_EXTENSIONS = {".mp4", ".mkv"}


@router.get("", response_model=VideoListResponse)
async def list_videos(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """List all videos with pagination."""
    query = db.query(Video)
    
    if status_filter:
        query = query.filter(Video.status == status_filter)
    
    total = query.count()
    videos = query.order_by(Video.uploaded_at.desc()).offset(
        (page - 1) * page_size
    ).limit(page_size).all()
    
    return VideoListResponse(
        items=[VideoResponse.model_validate(v) for v in videos],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{video_id}", response_model=VideoResponse)
async def get_video(
    video_id: int,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Get a video by ID."""
    video = db.query(Video).filter(Video.id == video_id).first()
    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found"
        )
    return VideoResponse.model_validate(video)


@router.post("/upload", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
async def upload_video(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Upload a video file and start processing."""
    # Validate file extension
    _, ext = os.path.splitext(file.filename)
    if ext.lower() not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type not allowed. Allowed types: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    
    # Generate unique filename
    unique_filename = f"{uuid.uuid4()}{ext}"
    file_path = os.path.join(settings.videos_dir, unique_filename)
    
    # Ensure directory exists
    os.makedirs(settings.videos_dir, exist_ok=True)
    
    # Save file
    try:
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save file: {str(e)}"
        )
    
    # Create video record
    video = Video(
        filename=unique_filename,
        original_name=file.filename,
        file_path=file_path,
        status="pending"
    )
    db.add(video)
    db.commit()
    db.refresh(video)
    
    # Create processing job
    job = ProcessingJob(video_id=video.id, status="queued")
    db.add(job)
    db.commit()
    db.refresh(job)
    
    # Queue the processing task
    from app.workers.video_processor import process_video_task
    process_video_task.delay(video.id)
    
    return JobResponse.model_validate(job)


@router.delete("/{video_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_video(
    video_id: int,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Delete a video and its associated data."""
    video = db.query(Video).filter(Video.id == video_id).first()
    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found"
        )
    
    # Delete file from disk
    if os.path.exists(video.file_path):
        os.remove(video.file_path)
    
    # Delete from database (cascades to appearances and jobs)
    db.delete(video)
    db.commit()


@router.get("/{video_id}/jobs", response_model=JobListResponse)
async def get_video_jobs(
    video_id: int,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Get processing jobs for a video."""
    video = db.query(Video).filter(Video.id == video_id).first()
    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found"
        )
    
    jobs = db.query(ProcessingJob).filter(
        ProcessingJob.video_id == video_id
    ).order_by(ProcessingJob.id.desc()).all()
    
    return JobListResponse(
        items=[JobResponse.model_validate(j) for j in jobs],
        total=len(jobs),
    )
