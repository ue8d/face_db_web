"""
Face DB Web - Jobs Router
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ProcessingJob
from app.schemas import JobResponse, JobListResponse
from app.routers.auth import verify_token

router = APIRouter(prefix="/jobs", tags=["Jobs"])


@router.get("", response_model=JobListResponse)
async def list_jobs(
    status_filter: Optional[str] = None,
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """List processing jobs."""
    query = db.query(ProcessingJob)
    
    if status_filter:
        query = query.filter(ProcessingJob.status == status_filter)
    
    total = query.count()
    jobs = query.order_by(ProcessingJob.id.desc()).limit(limit).all()
    
    return JobListResponse(
        items=[JobResponse.model_validate(j) for j in jobs],
        total=total,
    )


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(
    job_id: int,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Get a job by ID."""
    job = db.query(ProcessingJob).filter(ProcessingJob.id == job_id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found"
        )
    return JobResponse.model_validate(job)


@router.get("/active/count")
async def get_active_job_count(
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Get count of active (queued or processing) jobs."""
    count = db.query(ProcessingJob).filter(
        ProcessingJob.status.in_(["queued", "processing"])
    ).count()
    return {"count": count}
