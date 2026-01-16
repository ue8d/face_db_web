"""
Face DB Web - DeepFaceLab Export Processor
"""
import os
import uuid
import zipfile
from datetime import datetime
from typing import List, Tuple

import cv2
import numpy as np

from app.workers.celery_app import celery_app
from app.database import SessionLocal
from app.models import Video, Person, FaceEmbedding, DFLExportJob
from app.services.face_recognition import get_face_service
from app.config import get_settings

settings = get_settings()

# DFL output directory
DFL_OUTPUT_DIR = "/data/dfl_exports"


def ensure_dfl_dir():
    """Ensure DFL output directory exists."""
    os.makedirs(DFL_OUTPUT_DIR, exist_ok=True)


def save_dfl_face(face_image: np.ndarray, output_dir: str, frame_num: int, face_idx: int) -> str:
    """
    Save face image in DeepFaceLab format.
    
    DeepFaceLab expects faces to be 512x512 pixels.
    File naming: {frame_number}_{face_index}.jpg
    """
    # Resize to 512x512 for DFL
    face_resized = cv2.resize(face_image, (512, 512), interpolation=cv2.INTER_LANCZOS4)
    
    filename = f"{frame_num:06d}_{face_idx}.jpg"
    filepath = os.path.join(output_dir, filename)
    cv2.imwrite(filepath, face_resized, [cv2.IMWRITE_JPEG_QUALITY, 95])
    
    return filepath


@celery_app.task(bind=True)
def extract_faces_for_dfl(self, job_id: int):
    """
    Extract faces from a video for a specific person, formatted for DeepFaceLab.
    
    This task:
    1. Opens the video
    2. Detects faces in each frame
    3. Matches faces against the target person
    4. Saves matching faces in DFL format (512x512)
    5. Creates a ZIP file with all extracted faces
    """
    db = SessionLocal()
    ensure_dfl_dir()
    
    try:
        # Get job record
        job = db.query(DFLExportJob).filter(DFLExportJob.id == job_id).first()
        if not job:
            raise ValueError(f"DFL job {job_id} not found")
        
        video = db.query(Video).filter(Video.id == job.video_id).first()
        if not video:
            raise ValueError(f"Video {job.video_id} not found")
        
        person = db.query(Person).filter(Person.id == job.person_id).first()
        if not person:
            raise ValueError(f"Person {job.person_id} not found")
        
        # Update status
        job.status = "processing"
        job.started_at = datetime.utcnow()
        db.commit()
        
        # Initialize face recognition service
        face_service = get_face_service()
        
        # Load target person's embeddings
        person_embeddings = db.query(FaceEmbedding).filter(
            FaceEmbedding.person_id == job.person_id
        ).all()
        
        if not person_embeddings:
            raise ValueError(f"No embeddings found for person {job.person_id}")
        
        # Compute average embedding for the person
        embeddings_list = [
            face_service.bytes_to_embedding(emb.embedding) 
            for emb in person_embeddings
        ]
        avg_embedding = np.mean(embeddings_list, axis=0)
        avg_embedding = avg_embedding / np.linalg.norm(avg_embedding)
        
        # Create temporary output directory
        temp_dir = os.path.join(DFL_OUTPUT_DIR, f"temp_{job_id}")
        os.makedirs(temp_dir, exist_ok=True)
        
        # Open video
        cap = cv2.VideoCapture(video.file_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video: {video.file_path}")
        
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        # Sample every N frames (default: every frame for DFL quality)
        frame_interval = max(1, int(fps / 10))  # ~10 faces per second
        
        extracted_count = 0
        frame_number = 0
        processed_frames = 0
        total_frames_to_process = total_frames // frame_interval
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            if frame_number % frame_interval == 0:
                # Detect faces
                faces = face_service.detect_faces(frame)
                
                for face_idx, face_data in enumerate(faces):
                    embedding = face_data["embedding"]
                    face_image = face_data["face_image"]
                    
                    # Check if this face matches the target person
                    similarity = face_service.compute_similarity(embedding, avg_embedding)
                    
                    if similarity >= settings.face_similarity_threshold:
                        # Save face for DFL
                        save_dfl_face(face_image, temp_dir, frame_number, face_idx)
                        extracted_count += 1
                
                # Update progress
                processed_frames += 1
                if total_frames_to_process > 0:
                    progress = int((processed_frames / total_frames_to_process) * 100)
                    job.progress_percent = min(progress, 99)
                    job.face_count = extracted_count
                    db.commit()
            
            frame_number += 1
        
        cap.release()
        
        # Create ZIP file
        zip_filename = f"dfl_{person.name}_{video.original_name}_{uuid.uuid4().hex[:8]}.zip"
        zip_path = os.path.join(DFL_OUTPUT_DIR, zip_filename)
        
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, dirs, files in os.walk(temp_dir):
                for file in files:
                    file_path = os.path.join(root, file)
                    arcname = file  # Just the filename in the ZIP
                    zipf.write(file_path, arcname)
        
        # Clean up temp directory
        for file in os.listdir(temp_dir):
            os.remove(os.path.join(temp_dir, file))
        os.rmdir(temp_dir)
        
        # Mark as completed
        job.status = "completed"
        job.progress_percent = 100
        job.face_count = extracted_count
        job.output_path = zip_path
        job.completed_at = datetime.utcnow()
        db.commit()
        
        return {
            "job_id": job_id,
            "faces_extracted": extracted_count,
            "output_path": zip_path
        }
        
    except Exception as e:
        # Mark as failed
        job = db.query(DFLExportJob).filter(DFLExportJob.id == job_id).first()
        if job:
            job.status = "failed"
            job.error_message = str(e)
            job.completed_at = datetime.utcnow()
            db.commit()
        raise
    
    finally:
        db.close()
