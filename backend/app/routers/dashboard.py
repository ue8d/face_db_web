"""
Face DB Web - Dashboard Router
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models import Video, Person, FaceEmbedding, VideoAppearance
from app.schemas import DashboardStats, PersonResponse
from app.routers.auth import verify_token
from app.routers.persons import convert_thumbnail_path

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("", response_model=DashboardStats)
async def get_dashboard_stats(
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Get dashboard statistics."""
    total_videos = db.query(func.count(Video.id)).scalar()
    processed_videos = db.query(func.count(Video.id)).filter(
        Video.status == "completed"
    ).scalar()
    processing_videos = db.query(func.count(Video.id)).filter(
        Video.status.in_(["pending", "processing"])
    ).scalar()
    total_persons = db.query(func.count(Person.id)).scalar()
    
    # Get recent persons (last 10 updated)
    recent_persons_query = db.query(Person).order_by(
        Person.updated_at.desc()
    ).limit(10).all()
    
    recent_persons = []
    for person in recent_persons_query:
        embedding_count = db.query(func.count(FaceEmbedding.id)).filter(
            FaceEmbedding.person_id == person.id
        ).scalar()
        appearance_count = db.query(func.count(VideoAppearance.id)).filter(
            VideoAppearance.person_id == person.id
        ).scalar()
        
        recent_persons.append(PersonResponse(
            id=person.id,
            name=person.name,
            note=person.note,
            thumbnail_path=convert_thumbnail_path(person.thumbnail_path),
            created_at=person.created_at,
            updated_at=person.updated_at,
            embedding_count=embedding_count,
            appearance_count=appearance_count,
        ))
    
    return DashboardStats(
        total_videos=total_videos,
        processed_videos=processed_videos,
        processing_videos=processing_videos,
        total_persons=total_persons,
        recent_persons=recent_persons,
    )
