"""
Face DB Web - DeepFaceLab Training Worker
Full DFL integration for SAEHD training
"""
import os
import sys
import shutil
import time
from datetime import datetime
from typing import Optional
from pathlib import Path

from celery import shared_task
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import DFLTrainingJob, DFLModel, Person, FaceEmbedding
from app.config import get_settings

settings = get_settings()

# Training stop flags (in-memory, per-job)
_stop_flags = {}


def get_stop_flag(job_id: int) -> bool:
    """Check if training should stop."""
    return _stop_flags.get(job_id, False)


def set_stop_flag(job_id: int, value: bool):
    """Set stop flag for a job."""
    _stop_flags[job_id] = value


def prepare_workspace(job: DFLTrainingJob, db: Session) -> str:
    """
    Prepare DFL workspace with src and dst facesets.
    
    Workspace structure:
    /data/dfl_workspaces/{job_id}/
        data_src/aligned/
        data_dst/aligned/
        model/
    """
    workspace_dir = f"/data/dfl_workspaces/job_{job.id}"
    
    # Create directories
    src_aligned_dir = os.path.join(workspace_dir, "data_src", "aligned")
    dst_aligned_dir = os.path.join(workspace_dir, "data_dst", "aligned")
    model_dir = os.path.join(workspace_dir, "model")
    
    os.makedirs(src_aligned_dir, exist_ok=True)
    os.makedirs(dst_aligned_dir, exist_ok=True)
    os.makedirs(model_dir, exist_ok=True)
    
    # Copy source person faces
    src_embeddings = db.query(FaceEmbedding).filter(
        FaceEmbedding.person_id == job.src_person_id,
        FaceEmbedding.source_image_path.isnot(None)
    ).all()
    
    for idx, emb in enumerate(src_embeddings):
        if emb.source_image_path and os.path.exists(emb.source_image_path):
            ext = os.path.splitext(emb.source_image_path)[1]
            dst_path = os.path.join(src_aligned_dir, f"{idx:06d}{ext}")
            shutil.copy2(emb.source_image_path, dst_path)
    
    # Copy destination person faces
    dst_embeddings = db.query(FaceEmbedding).filter(
        FaceEmbedding.person_id == job.dst_person_id,
        FaceEmbedding.source_image_path.isnot(None)
    ).all()
    
    for idx, emb in enumerate(dst_embeddings):
        if emb.source_image_path and os.path.exists(emb.source_image_path):
            ext = os.path.splitext(emb.source_image_path)[1]
            dst_path = os.path.join(dst_aligned_dir, f"{idx:06d}{ext}")
            shutil.copy2(emb.source_image_path, dst_path)
    
    # Copy model files if exists
    model = db.query(DFLModel).filter(DFLModel.id == job.model_id).first()
    if model and os.path.exists(model.model_dir):
        for item in os.listdir(model.model_dir):
            src = os.path.join(model.model_dir, item)
            dst = os.path.join(model_dir, item)
            if os.path.isdir(src):
                shutil.copytree(src, dst, dirs_exist_ok=True)
            else:
                shutil.copy2(src, dst)
    
    return workspace_dir


def update_job_status(job_id: int, **kwargs):
    """Update job status in database."""
    db = SessionLocal()
    try:
        job = db.query(DFLTrainingJob).filter(DFLTrainingJob.id == job_id).first()
        if job:
            for key, value in kwargs.items():
                if hasattr(job, key):
                    setattr(job, key, value)
            db.commit()
    finally:
        db.close()


def run_dfl_training_internal(job_id: int, workspace_dir: str, target_iterations: int, batch_size: int):
    """
    Run actual DFL training using DFL's internal modules.
    """
    import numpy as np
    
    # Add DFL to path
    dfl_path = Path("/opt/DeepFaceLab")
    if str(dfl_path) not in sys.path:
        sys.path.insert(0, str(dfl_path))
    
    # Set environment variables for DFL
    os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'  # Suppress TF warnings
    os.environ['DFL_NO_PREVIEW'] = '1'
    
    workspace_path = Path(workspace_dir)
    saved_models_path = workspace_path / "model"
    training_data_src_path = workspace_path / "data_src" / "aligned"
    training_data_dst_path = workspace_path / "data_dst" / "aligned"
    
    try:
        # Initialize DFL environment first
        from core import osex
        from core.leras import nn
        
        # Initialize the main environment for GPU support
        osex.set_process_lowest_prio()
        nn.initialize_main_env()
        
        # Import DFL modules
        import models
        from core.interact import interact as io
        
        # Load SAEHD model
        model = models.import_model('SAEHD')(
            is_training=True,
            saved_models_path=saved_models_path,
            training_data_src_path=training_data_src_path,
            training_data_dst_path=training_data_dst_path,
            pretraining_data_path=None,
            pretrained_model_path=None,
            no_preview=True,
            force_model_name=None,
            force_gpu_idxs=[0],  # Use first GPU
            cpu_only=False,
            silent_start=True,
            debug=False
        )
        
        # Set target iteration
        model.set_iter_goal(target_iterations)
        
        # Update status to running
        update_job_status(job_id, status="running", started_at=datetime.utcnow())
        
        # Training loop
        current_iter = model.get_iter()
        save_interval = 1000  # Save every 1000 iterations
        last_save_iter = current_iter
        
        while current_iter < target_iterations:
            # Check stop flag
            if get_stop_flag(job_id):
                # Save model before stopping
                model.save()
                update_job_status(
                    job_id,
                    status="stopped",
                    stopped_at=datetime.utcnow(),
                    current_iteration=current_iter
                )
                set_stop_flag(job_id, False)
                model.finalize()
                return {"status": "stopped", "iteration": current_iter}
            
            # Train one iteration
            iter_num, iter_time = model.train_one_iter()
            current_iter = iter_num
            
            # Get loss values
            loss_history = model.get_loss_history()
            if len(loss_history) > 0:
                last_loss = loss_history[-1]
                loss_src = float(last_loss[0]) if len(last_loss) > 0 else None
                loss_dst = float(last_loss[1]) if len(last_loss) > 1 else None
            else:
                loss_src = None
                loss_dst = None
            
            # Update progress every 10 iterations
            if current_iter % 10 == 0:
                update_job_status(
                    job_id,
                    current_iteration=current_iter,
                    loss_src=loss_src,
                    loss_dst=loss_dst
                )
            
            # Save checkpoint periodically
            if current_iter - last_save_iter >= save_interval:
                model.save()
                last_save_iter = current_iter
        
        # Final save
        model.save()
        model.finalize()
        
        return {"status": "completed", "iteration": current_iter}
        
    except ImportError as e:
        raise RuntimeError(f"Failed to import DFL modules: {e}. Make sure DeepFaceLab is properly installed.")
    except Exception as e:
        raise RuntimeError(f"DFL training error: {e}")


@shared_task(bind=True)
def run_dfl_training(self, job_id: int):
    """
    Run DeepFaceLab training for a job.
    """
    db = SessionLocal()
    
    try:
        job = db.query(DFLTrainingJob).filter(DFLTrainingJob.id == job_id).first()
        if not job:
            return {"error": "Job not found"}
        
        # Update status
        job.status = "running"
        job.started_at = datetime.utcnow()
        db.commit()
        
        # Prepare workspace
        workspace_dir = prepare_workspace(job, db)
        job.workspace_dir = workspace_dir
        db.commit()
        
        # Copy job attributes before closing session
        target_iterations = job.target_iterations
        batch_size = job.batch_size
        
        db.close()  # Close DB connection before long-running operation
        
        # Run actual training
        result = run_dfl_training_internal(
            job_id=job_id,
            workspace_dir=workspace_dir,
            target_iterations=target_iterations,
            batch_size=batch_size
        )
        
        # Update final status
        update_job_status(
            job_id,
            status=result.get("status", "completed"),
            current_iteration=result.get("iteration", 0),
            stopped_at=datetime.utcnow()
        )
        
        return result
        
    except Exception as e:
        update_job_status(
            job_id,
            status="failed",
            error_message=str(e),
            stopped_at=datetime.utcnow()
        )
        raise
    finally:
        if db.is_active:
            db.close()


@shared_task
def stop_dfl_training(job_id: int):
    """Signal a training job to stop."""
    set_stop_flag(job_id, True)
    return {"status": "stop_requested", "job_id": job_id}

