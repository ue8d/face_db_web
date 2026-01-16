"""
Face DB Web - Celery Application Configuration
"""
from celery import Celery

from app.config import get_settings

settings = get_settings()

celery_app = Celery(
    "face_db_web",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=[
        "app.workers.video_processor",
        "app.workers.dfl_processor",
        "app.workers.dfl_trainer",
    ]
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600 * 6,  # 6 hours max per task
    worker_prefetch_multiplier=1,  # Process one task at a time (GPU constraint)
)
