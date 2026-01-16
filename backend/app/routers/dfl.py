"""
Face DB Web - DeepFaceLab Router
"""
import os
import zipfile
import tempfile
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models import Person, FaceEmbedding, Video, DFLExportJob
from app.schemas import DFLExtractRequest, DFLJobResponse, DFLJobListResponse
from app.routers.auth import verify_token
from app.workers.dfl_processor import extract_faces_for_dfl
from app.config import get_settings

settings = get_settings()
router = APIRouter(prefix="/dfl", tags=["DeepFaceLab"])


def get_dfl_job_response(db: Session, job: DFLExportJob) -> DFLJobResponse:
    """Convert DFLExportJob model to response with related names."""
    video = db.query(Video).filter(Video.id == job.video_id).first()
    person = db.query(Person).filter(Person.id == job.person_id).first()
    
    return DFLJobResponse(
        id=job.id,
        video_id=job.video_id,
        person_id=job.person_id,
        status=job.status,
        progress_percent=job.progress_percent,
        output_path=job.output_path,
        face_count=job.face_count,
        error_message=job.error_message,
        created_at=job.created_at,
        started_at=job.started_at,
        completed_at=job.completed_at,
        video_name=video.original_name if video else None,
        person_name=person.name if person else None,
    )


@router.get("/persons/{person_id}/export")
async def export_person_faces(
    person_id: int,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """
    Export all face images for a person as a ZIP file.
    
    This exports the existing face images (thumbnails and embeddings) 
    in a format suitable for DeepFaceLab.
    """
    person = db.query(Person).filter(Person.id == person_id).first()
    if not person:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Person not found"
        )
    
    # Get all face embeddings with source images
    embeddings = db.query(FaceEmbedding).filter(
        FaceEmbedding.person_id == person_id,
        FaceEmbedding.source_image_path.isnot(None)
    ).all()
    
    if not embeddings:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No face images found for this person"
        )
    
    # Create ZIP file with face images
    with tempfile.NamedTemporaryFile(delete=False, suffix='.zip') as tmp_file:
        zip_path = tmp_file.name
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for idx, emb in enumerate(embeddings):
            if emb.source_image_path and os.path.exists(emb.source_image_path):
                # Get original filename or create numbered one
                ext = os.path.splitext(emb.source_image_path)[1]
                arcname = f"{idx:06d}{ext}"
                zipf.write(emb.source_image_path, arcname)
    
    # Return the ZIP file
    return FileResponse(
        zip_path,
        media_type="application/zip",
        filename=f"dfl_faceset_{person.name}.zip",
        background=None
    )


@router.post("/extract", response_model=DFLJobResponse, status_code=status.HTTP_201_CREATED)
async def start_face_extraction(
    request: DFLExtractRequest,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """
    Start a face extraction job for DeepFaceLab.
    
    Extracts faces of the specified person from the specified video,
    resizes them to 512x512, and packages them into a downloadable ZIP.
    """
    # Verify video exists
    video = db.query(Video).filter(Video.id == request.video_id).first()
    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found"
        )
    
    # Verify person exists
    person = db.query(Person).filter(Person.id == request.person_id).first()
    if not person:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Person not found"
        )
    
    # Verify person has embeddings
    embedding_count = db.query(func.count(FaceEmbedding.id)).filter(
        FaceEmbedding.person_id == request.person_id
    ).scalar()
    
    if embedding_count == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Person has no registered face embeddings"
        )
    
    # Create job
    job = DFLExportJob(
        video_id=request.video_id,
        person_id=request.person_id,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    
    # Start Celery task
    extract_faces_for_dfl.delay(job.id)
    
    return get_dfl_job_response(db, job)


@router.get("/jobs", response_model=DFLJobListResponse)
async def list_dfl_jobs(
    status_filter: Optional[str] = None,
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """List all DFL export jobs."""
    query = db.query(DFLExportJob)
    
    if status_filter:
        query = query.filter(DFLExportJob.status == status_filter)
    
    total = query.count()
    jobs = query.order_by(DFLExportJob.created_at.desc()).limit(limit).all()
    
    items = [get_dfl_job_response(db, job) for job in jobs]
    
    return DFLJobListResponse(items=items, total=total)


@router.get("/jobs/{job_id}", response_model=DFLJobResponse)
async def get_dfl_job(
    job_id: int,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Get a DFL export job by ID."""
    job = db.query(DFLExportJob).filter(DFLExportJob.id == job_id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found"
        )
    return get_dfl_job_response(db, job)


@router.get("/jobs/{job_id}/download")
async def download_dfl_export(
    job_id: int,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Download the exported faces ZIP file."""
    job = db.query(DFLExportJob).filter(DFLExportJob.id == job_id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found"
        )
    
    if job.status != "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Job is not completed. Current status: {job.status}"
        )
    
    if not job.output_path or not os.path.exists(job.output_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Output file not found"
        )
    
    return FileResponse(
        job.output_path,
        media_type="application/zip",
        filename=os.path.basename(job.output_path),
    )


@router.delete("/jobs/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_dfl_job(
    job_id: int,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Delete a DFL export job and its output file."""
    job = db.query(DFLExportJob).filter(DFLExportJob.id == job_id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found"
        )
    
    # Delete output file if exists
    if job.output_path and os.path.exists(job.output_path):
        os.remove(job.output_path)
    
    db.delete(job)
    db.commit()


# ===========================================
# Model Management Endpoints
# ===========================================
from fastapi import UploadFile, File, Form
import shutil
import uuid

from app.models import DFLModel
from app.schemas import DFLModelCreate, DFLModelResponse, DFLModelListResponse

# DFL Models directory
DFL_MODELS_DIR = "/data/dfl_models"


def ensure_models_dir():
    """Ensure DFL models directory exists."""
    os.makedirs(DFL_MODELS_DIR, exist_ok=True)


@router.post("/models/upload", response_model=DFLModelResponse, status_code=status.HTTP_201_CREATED)
async def upload_dfl_model(
    file: UploadFile = File(...),
    name: str = Form(...),
    description: str = Form(None),
    model_type: str = Form("SAEHD"),
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """
    Upload a DeepFaceLab model (ZIP file containing model files).
    
    The ZIP should contain the model files (.dat, .npy, etc.) from DFL's model folder.
    """
    ensure_models_dir()
    
    # Validate file type
    if not file.filename.endswith('.zip'):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Model must be uploaded as a ZIP file"
        )
    
    # Create unique directory for this model
    model_id = uuid.uuid4().hex[:12]
    model_dir = os.path.join(DFL_MODELS_DIR, model_id)
    os.makedirs(model_dir, exist_ok=True)
    
    # Save and extract ZIP
    zip_path = os.path.join(model_dir, "model.zip")
    try:
        with open(zip_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Extract ZIP contents
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(model_dir)
        
        # Remove the ZIP file after extraction
        os.remove(zip_path)
        
        # Count files and total size
        file_count = 0
        total_size = 0
        for root, dirs, files in os.walk(model_dir):
            for f in files:
                file_path = os.path.join(root, f)
                file_count += 1
                total_size += os.path.getsize(file_path)
        
        # Create database record
        model = DFLModel(
            name=name,
            description=description,
            model_type=model_type,
            model_dir=model_dir,
            file_count=file_count,
            total_size_bytes=total_size,
        )
        db.add(model)
        db.commit()
        db.refresh(model)
        
        return DFLModelResponse.model_validate(model)
        
    except zipfile.BadZipFile:
        # Clean up on error
        shutil.rmtree(model_dir, ignore_errors=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid ZIP file"
        )
    except Exception as e:
        # Clean up on error
        shutil.rmtree(model_dir, ignore_errors=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process model: {str(e)}"
        )


@router.post("/models/create", response_model=DFLModelResponse, status_code=status.HTTP_201_CREATED)
async def create_model_from_scratch(
    name: str = Form(...),
    description: Optional[str] = Form(None),
    model_type: str = Form("SAEHD"),
    resolution: int = Form(224),
    face_type: str = Form("wf"),
    architecture: str = Form("df"),
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Create a new SAEHD model from scratch without a pretrained model."""
    
    # Validate resolution
    valid_resolutions = [64, 128, 224, 256, 320, 384, 448, 512]
    if resolution not in valid_resolutions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid resolution. Must be one of: {valid_resolutions}"
        )
    
    # Validate face_type
    valid_face_types = ["wf", "f", "head"]
    if face_type not in valid_face_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid face_type. Must be one of: {valid_face_types}"
        )
    
    # Validate architecture
    valid_architectures = ["df", "liae", "df-ud", "liae-ud"]
    if architecture not in valid_architectures:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid architecture. Must be one of: {valid_architectures}"
        )
    
    # Check if model with same name exists
    existing = db.query(DFLModel).filter(DFLModel.name == name).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Model with name '{name}' already exists"
        )
    
    # Create model directory
    model_id = str(uuid.uuid4())
    model_dir = os.path.join("/data/dfl_models", model_id)
    os.makedirs(model_dir, exist_ok=True)
    
    # Create model config file
    config = {
        "model_type": model_type,
        "resolution": resolution,
        "face_type": face_type,
        "architecture": architecture,
        "status": "new",
        "created_from_scratch": True
    }
    
    import json
    config_path = os.path.join(model_dir, "model_config.json")
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)
    
    # Create README
    readme_path = os.path.join(model_dir, "README.txt")
    with open(readme_path, "w", encoding="utf-8") as f:
        f.write(f"""SAEHD Model: {name}
====================
Model Type: {model_type}
Resolution: {resolution}
Face Type: {face_type}
Architecture: {architecture}

This model was created from scratch.
Start training to generate model weights.
""")
    
    # Save to database
    model = DFLModel(
        name=name,
        description=description or f"New {model_type} model ({resolution}px, {face_type}, {architecture})",
        model_type=model_type,
        model_dir=model_dir,
        file_count=2,
        total_size_bytes=os.path.getsize(config_path) + os.path.getsize(readme_path),
    )
    db.add(model)
    db.commit()
    db.refresh(model)
    
    return DFLModelResponse.model_validate(model)


@router.get("/models", response_model=DFLModelListResponse)
async def list_dfl_models(
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """List all uploaded DFL models."""
    models = db.query(DFLModel).order_by(DFLModel.created_at.desc()).all()
    items = [DFLModelResponse.model_validate(m) for m in models]
    return DFLModelListResponse(items=items, total=len(items))


@router.get("/models/{model_id}", response_model=DFLModelResponse)
async def get_dfl_model(
    model_id: int,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Get a DFL model by ID."""
    model = db.query(DFLModel).filter(DFLModel.id == model_id).first()
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Model not found"
        )
    return DFLModelResponse.model_validate(model)


@router.get("/models/{model_id}/download")
async def download_dfl_model(
    model_id: int,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Download a DFL model as a ZIP file."""
    model = db.query(DFLModel).filter(DFLModel.id == model_id).first()
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Model not found"
        )
    
    if not os.path.exists(model.model_dir):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Model files not found"
        )
    
    # Create ZIP file
    with tempfile.NamedTemporaryFile(delete=False, suffix='.zip') as tmp_file:
        zip_path = tmp_file.name
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(model.model_dir):
            for file in files:
                file_path = os.path.join(root, file)
                arcname = os.path.relpath(file_path, model.model_dir)
                zipf.write(file_path, arcname)
    
    return FileResponse(
        zip_path,
        media_type="application/zip",
        filename=f"dfl_model_{model.name}.zip",
    )


@router.delete("/models/{model_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_dfl_model(
    model_id: int,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Delete a DFL model and its files."""
    model = db.query(DFLModel).filter(DFLModel.id == model_id).first()
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Model not found"
        )
    
    # Delete model files
    if model.model_dir and os.path.exists(model.model_dir):
        shutil.rmtree(model.model_dir, ignore_errors=True)
    
    db.delete(model)
    db.commit()


# ===========================================
# Training Endpoints
# ===========================================
from app.models import DFLTrainingJob
from app.schemas import DFLTrainingStartRequest, DFLTrainingJobResponse, DFLTrainingJobListResponse
from app.workers.dfl_trainer import run_dfl_training, stop_dfl_training


def get_training_job_response(db: Session, job: DFLTrainingJob) -> DFLTrainingJobResponse:
    """Convert DFLTrainingJob model to response with related names."""
    model = db.query(DFLModel).filter(DFLModel.id == job.model_id).first()
    src_person = db.query(Person).filter(Person.id == job.src_person_id).first()
    dst_person = db.query(Person).filter(Person.id == job.dst_person_id).first()
    
    progress = 0.0
    if job.target_iterations > 0:
        progress = (job.current_iteration / job.target_iterations) * 100
    
    return DFLTrainingJobResponse(
        id=job.id,
        model_id=job.model_id,
        src_person_id=job.src_person_id,
        dst_person_id=job.dst_person_id,
        batch_size=job.batch_size,
        target_iterations=job.target_iterations,
        status=job.status,
        current_iteration=job.current_iteration,
        loss_src=job.loss_src,
        loss_dst=job.loss_dst,
        preview_image_path=job.preview_image_path,
        error_message=job.error_message,
        created_at=job.created_at,
        started_at=job.started_at,
        stopped_at=job.stopped_at,
        model_name=model.name if model else None,
        src_person_name=src_person.name if src_person else None,
        dst_person_name=dst_person.name if dst_person else None,
        progress_percent=progress,
    )


@router.post("/training/start", response_model=DFLTrainingJobResponse, status_code=status.HTTP_201_CREATED)
async def start_training(
    request: DFLTrainingStartRequest,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Start a new DFL training job."""
    # Verify model exists
    model = db.query(DFLModel).filter(DFLModel.id == request.model_id).first()
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Model not found"
        )
    
    # Verify source person exists and has embeddings
    src_person = db.query(Person).filter(Person.id == request.src_person_id).first()
    if not src_person:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Source person not found"
        )
    
    src_embedding_count = db.query(func.count(FaceEmbedding.id)).filter(
        FaceEmbedding.person_id == request.src_person_id
    ).scalar()
    if src_embedding_count == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Source person has no face images"
        )
    
    # Verify destination person exists and has embeddings
    dst_person = db.query(Person).filter(Person.id == request.dst_person_id).first()
    if not dst_person:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Destination person not found"
        )
    
    dst_embedding_count = db.query(func.count(FaceEmbedding.id)).filter(
        FaceEmbedding.person_id == request.dst_person_id
    ).scalar()
    if dst_embedding_count == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Destination person has no face images"
        )
    
    # Create job
    job = DFLTrainingJob(
        model_id=request.model_id,
        src_person_id=request.src_person_id,
        dst_person_id=request.dst_person_id,
        batch_size=request.batch_size,
        target_iterations=request.target_iterations,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    
    # Start Celery task
    run_dfl_training.delay(job.id)
    
    return get_training_job_response(db, job)


@router.post("/training/{job_id}/stop", status_code=status.HTTP_200_OK)
async def stop_training(
    job_id: int,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Stop a running training job."""
    job = db.query(DFLTrainingJob).filter(DFLTrainingJob.id == job_id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Training job not found"
        )
    
    if job.status != "running":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot stop job with status: {job.status}"
        )
    
    # Send stop signal
    stop_dfl_training.delay(job_id)
    
    return {"message": "Stop signal sent", "job_id": job_id}


@router.get("/training/jobs", response_model=DFLTrainingJobListResponse)
async def list_training_jobs(
    status_filter: Optional[str] = None,
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """List all training jobs."""
    query = db.query(DFLTrainingJob)
    
    if status_filter:
        query = query.filter(DFLTrainingJob.status == status_filter)
    
    total = query.count()
    jobs = query.order_by(DFLTrainingJob.created_at.desc()).limit(limit).all()
    
    items = [get_training_job_response(db, job) for job in jobs]
    
    return DFLTrainingJobListResponse(items=items, total=total)


@router.get("/training/{job_id}", response_model=DFLTrainingJobResponse)
async def get_training_job(
    job_id: int,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Get a training job by ID."""
    job = db.query(DFLTrainingJob).filter(DFLTrainingJob.id == job_id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Training job not found"
        )
    return get_training_job_response(db, job)


@router.get("/training/{job_id}/preview")
async def get_training_preview(
    job_id: int,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Get the preview image for a training job."""
    job = db.query(DFLTrainingJob).filter(DFLTrainingJob.id == job_id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Training job not found"
        )
    
    if not job.preview_image_path or not os.path.exists(job.preview_image_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Preview image not available"
        )
    
    return FileResponse(job.preview_image_path, media_type="image/png")


@router.delete("/training/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_training_job(
    job_id: int,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Delete a training job and its workspace."""
    job = db.query(DFLTrainingJob).filter(DFLTrainingJob.id == job_id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Training job not found"
        )
    
    if job.status == "running":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete a running job. Stop it first."
        )
    
    # Delete workspace
    if job.workspace_dir and os.path.exists(job.workspace_dir):
        shutil.rmtree(job.workspace_dir, ignore_errors=True)
    
    db.delete(job)
    db.commit()
