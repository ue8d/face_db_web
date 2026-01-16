"""
Face DB Web - Video Processing Worker
"""
import os
import uuid
from datetime import datetime
from typing import List, Tuple

import cv2
import numpy as np

from app.workers.celery_app import celery_app
from app.database import SessionLocal
from app.models import Video, Person, FaceEmbedding, VideoAppearance, ProcessingJob, AlignedFace
from app.services.face_recognition import get_face_service
from app.config import get_settings

settings = get_settings()


def get_video_duration(video_path: str) -> int:
    """Get video duration in seconds."""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return 0
    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    cap.release()
    if fps > 0:
        return int(frame_count / fps)
    return 0


def save_face_image(face_image: np.ndarray, person_id: int) -> str:
    """Save face image and return the file path."""
    os.makedirs(settings.faces_dir, exist_ok=True)
    filename = f"{person_id}_{uuid.uuid4().hex[:8]}.jpg"
    filepath = os.path.join(settings.faces_dir, filename)
    cv2.imwrite(filepath, face_image)
    return filepath


def save_aligned_face(db, face_image: np.ndarray, person_id: int, video_id: int, embedding: np.ndarray = None) -> str:
    """
    Save aligned face image (512x512) for unified face database.
    Both FaceDB and DFL can use these images.
    Also stores the embedding for later use in recognition.
    """
    from app.services.face_recognition import get_face_service
    
    # Create aligned faces directory
    aligned_dir = os.path.join(settings.faces_dir, "aligned")
    os.makedirs(aligned_dir, exist_ok=True)
    
    # Resize to 512x512 for DFL compatibility
    aligned_image = cv2.resize(face_image, (512, 512), interpolation=cv2.INTER_LANCZOS4)
    
    # Save image
    filename = f"{person_id}_{uuid.uuid4().hex[:8]}_aligned.png"
    filepath = os.path.join(aligned_dir, filename)
    cv2.imwrite(filepath, aligned_image)
    
    # Calculate simple quality score (based on Laplacian variance)
    gray = cv2.cvtColor(aligned_image, cv2.COLOR_BGR2GRAY)
    quality_score = cv2.Laplacian(gray, cv2.CV_64F).var() / 1000.0
    quality_score = min(1.0, max(0.0, quality_score))  # Normalize to 0-1
    
    # Convert embedding to bytes if provided
    embedding_bytes = None
    if embedding is not None:
        face_service = get_face_service()
        embedding_bytes = face_service.embedding_to_bytes(embedding)
    
    # Register in AlignedFace table
    aligned_face = AlignedFace(
        person_id=person_id,
        image_path=filepath,
        embedding=embedding_bytes,
        source_type="video",
        source_id=video_id,
        quality_score=quality_score,
        is_primary=0
    )
    db.add(aligned_face)
    
    return filepath


@celery_app.task(bind=True)
def process_video_task(self, video_id: int):
    """
    Process a video to detect and identify faces.
    
    This task:
    1. Extracts frames from the video at regular intervals
    2. Detects faces in each frame
    3. Matches detected faces against known persons
    4. Creates new person records for unknown faces
    5. Records appearances in the video
    """
    db = SessionLocal()
    
    try:
        # Get video and job records
        video = db.query(Video).filter(Video.id == video_id).first()
        if not video:
            raise ValueError(f"Video {video_id} not found")
        
        job = db.query(ProcessingJob).filter(
            ProcessingJob.video_id == video_id,
            ProcessingJob.status.in_(["queued", "processing"])
        ).first()
        
        if not job:
            raise ValueError(f"No pending job for video {video_id}")
        
        # Update status to processing
        job.status = "processing"
        job.started_at = datetime.utcnow()
        video.status = "processing"
        db.commit()
        
        # Get video duration
        duration = get_video_duration(video.file_path)
        video.duration_seconds = duration
        db.commit()
        
        # Initialize face recognition service
        face_service = get_face_service()
        
        # Load all known embeddings
        known_embeddings: List[Tuple[int, np.ndarray]] = []
        all_embeddings = db.query(FaceEmbedding).all()
        for emb in all_embeddings:
            embedding = face_service.bytes_to_embedding(emb.embedding)
            known_embeddings.append((emb.person_id, embedding))
        
        # Open video
        cap = cv2.VideoCapture(video.file_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video: {video.file_path}")
        
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        # Auto-adjust sample interval based on video duration
        # Target: ~100-500 frames extracted per video
        TARGET_FRAMES_MIN = 100
        TARGET_FRAMES_MAX = 500
        
        if duration <= 0:
            # Fallback to default
            sample_interval = settings.frame_sample_interval
        elif duration <= 30:
            # Short video (≤30s): sample every 0.3 seconds (high frequency)
            sample_interval = 0.3
        elif duration <= 120:
            # Medium video (30s-2min): sample every 0.5 seconds
            sample_interval = 0.5
        elif duration <= 300:
            # Long video (2-5min): sample every 1 second
            sample_interval = 1.0
        elif duration <= 600:
            # Very long video (5-10min): sample every 2 seconds
            sample_interval = 2.0
        else:
            # Extra long video (>10min): calculate to get ~300 frames
            sample_interval = duration / 300.0
        
        frame_interval = int(fps * sample_interval)
        
        if frame_interval < 1:
            frame_interval = 1
        
        # Track detected persons in this video
        detected_persons = set()
        frame_number = 0
        processed_frames = 0
        total_frames_to_process = total_frames // frame_interval

        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Process at intervals
            if frame_number % frame_interval == 0:
                timestamp = frame_number / fps if fps > 0 else 0
                
                # Detect faces
                faces = face_service.detect_faces(frame)
                
                for face_data in faces:
                    embedding = face_data["embedding"]
                    face_image = face_data["face_image"]
                    confidence = face_data["det_score"]
                    
                    # Try to match with known persons
                    match = face_service.find_matching_person(embedding, known_embeddings)
                    
                    if match:
                        person_id, similarity = match
                    else:
                        # Create new person
                        person = Person(name="未登録")
                        db.add(person)
                        db.commit()
                        db.refresh(person)
                        person_id = person.id
                        
                        # Save face image and set as thumbnail
                        face_path = save_face_image(face_image, person_id)
                        person.thumbnail_path = face_path
                        
                        # Save embedding
                        embedding_record = FaceEmbedding(
                            person_id=person_id,
                            embedding=face_service.embedding_to_bytes(embedding),
                            source_image_path=face_path
                        )
                        db.add(embedding_record)
                        db.commit()
                        
                        # Add to known embeddings for future matching
                        known_embeddings.append((person_id, embedding))
                        
                        similarity = 1.0
                    
                    # Always save aligned face for every detected frame (for DFL training)
                    # This creates multiple face images per person from different angles/expressions
                    save_aligned_face(db, face_image, person_id, video_id, embedding)
                    
                    # Record video appearance only once per person per video
                    if person_id not in detected_persons:
                        detected_persons.add(person_id)
                        
                        face_path = save_face_image(face_image, person_id)
                        
                        appearance = VideoAppearance(
                            video_id=video_id,
                            person_id=person_id,
                            timestamp_start=timestamp,
                            confidence=similarity,
                            face_image_path=face_path
                        )
                        db.add(appearance)
                        
                    db.commit()
                
                # Update progress
                processed_frames += 1
                if total_frames_to_process > 0:
                    progress = int((processed_frames / total_frames_to_process) * 100)
                    job.progress_percent = min(progress, 99)
                    db.commit()
            
            frame_number += 1
        
        cap.release()
        
        # Mark as completed
        job.status = "completed"
        job.progress_percent = 100
        job.completed_at = datetime.utcnow()
        video.status = "completed"
        video.processed_at = datetime.utcnow()
        db.commit()
        
        return {
            "video_id": video_id,
            "persons_detected": len(detected_persons),
            "frames_processed": processed_frames
        }
        
    except Exception as e:
        # Mark as failed
        if job:
            job.status = "failed"
            job.error_message = str(e)
            job.completed_at = datetime.utcnow()
        if video:
            video.status = "failed"
        db.commit()
        raise
    
    finally:
        db.close()
