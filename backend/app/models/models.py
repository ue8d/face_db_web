"""
Face DB Web - SQLAlchemy Models
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, Text, ForeignKey, LargeBinary
from sqlalchemy.orm import relationship

from app.database import Base


class Person(Base):
    """Registered person model."""
    __tablename__ = "persons"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, default="未登録")
    note = Column(Text, nullable=True)
    thumbnail_path = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    embeddings = relationship("FaceEmbedding", back_populates="person", cascade="all, delete-orphan")
    appearances = relationship("VideoAppearance", back_populates="person", cascade="all, delete-orphan")


class FaceEmbedding(Base):
    """Face embedding (feature vector) model."""
    __tablename__ = "face_embeddings"
    
    id = Column(Integer, primary_key=True, index=True)
    person_id = Column(Integer, ForeignKey("persons.id", ondelete="CASCADE"), nullable=False)
    embedding = Column(LargeBinary, nullable=False)  # 512-dimensional vector as bytes
    source_image_path = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    person = relationship("Person", back_populates="embeddings")


class Video(Base):
    """Uploaded video model."""
    __tablename__ = "videos"
    
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    original_name = Column(String(500), nullable=False)
    file_path = Column(String(500), nullable=False)
    duration_seconds = Column(Integer, nullable=True)
    status = Column(String(50), default="pending")  # pending, processing, completed, failed
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime, nullable=True)
    
    # Relationships
    appearances = relationship("VideoAppearance", back_populates="video", cascade="all, delete-orphan")
    jobs = relationship("ProcessingJob", back_populates="video", cascade="all, delete-orphan")


class VideoAppearance(Base):
    """Person appearance in video model."""
    __tablename__ = "video_appearances"
    
    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(Integer, ForeignKey("videos.id", ondelete="CASCADE"), nullable=False)
    person_id = Column(Integer, ForeignKey("persons.id", ondelete="CASCADE"), nullable=False)
    timestamp_start = Column(Float, nullable=True)
    timestamp_end = Column(Float, nullable=True)
    confidence = Column(Float, nullable=True)
    face_image_path = Column(String(500), nullable=True)
    
    # Relationships
    video = relationship("Video", back_populates="appearances")
    person = relationship("Person", back_populates="appearances")


class ProcessingJob(Base):
    """Video processing job model."""
    __tablename__ = "processing_jobs"
    
    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(Integer, ForeignKey("videos.id", ondelete="CASCADE"), nullable=False)
    status = Column(String(50), default="queued")  # queued, processing, completed, failed
    progress_percent = Column(Integer, default=0)
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    # Relationships
    video = relationship("Video", back_populates="jobs")


class DFLExportJob(Base):
    """DeepFaceLab export job model."""
    __tablename__ = "dfl_export_jobs"
    
    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(Integer, ForeignKey("videos.id", ondelete="CASCADE"), nullable=False)
    person_id = Column(Integer, ForeignKey("persons.id", ondelete="CASCADE"), nullable=False)
    status = Column(String(50), default="queued")  # queued, processing, completed, failed
    progress_percent = Column(Integer, default=0)
    output_path = Column(String(500), nullable=True)  # Path to generated ZIP file
    face_count = Column(Integer, default=0)  # Number of extracted faces
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    # Relationships
    video = relationship("Video")
    person = relationship("Person")


class DFLModel(Base):
    """DeepFaceLab model storage."""
    __tablename__ = "dfl_models"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    model_type = Column(String(50), default="SAEHD")  # SAEHD, Quick96, etc.
    model_dir = Column(String(500), nullable=False)  # Directory containing model files
    file_count = Column(Integer, default=0)  # Number of files in the model
    total_size_bytes = Column(Integer, default=0)  # Total size of model files
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class DFLTrainingJob(Base):
    """DeepFaceLab training job model."""
    __tablename__ = "dfl_training_jobs"
    
    id = Column(Integer, primary_key=True, index=True)
    model_id = Column(Integer, ForeignKey("dfl_models.id", ondelete="CASCADE"), nullable=False)
    src_person_id = Column(Integer, ForeignKey("persons.id", ondelete="CASCADE"), nullable=False)
    dst_person_id = Column(Integer, ForeignKey("persons.id", ondelete="CASCADE"), nullable=False)
    
    # Training parameters
    batch_size = Column(Integer, default=8)
    target_iterations = Column(Integer, default=100000)
    
    # Status and progress
    status = Column(String(50), default="queued")  # queued, running, paused, completed, failed, stopped
    current_iteration = Column(Integer, default=0)
    loss_src = Column(Float, nullable=True)
    loss_dst = Column(Float, nullable=True)
    
    # Workspace path
    workspace_dir = Column(String(500), nullable=True)
    preview_image_path = Column(String(500), nullable=True)
    
    # Error handling
    error_message = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    stopped_at = Column(DateTime, nullable=True)
    
    # Relationships
    model = relationship("DFLModel")
    src_person = relationship("Person", foreign_keys=[src_person_id])
    dst_person = relationship("Person", foreign_keys=[dst_person_id])


class AlignedFace(Base):
    """Aligned face image for both FaceDB and DFL.
    
    Stores 512x512 aligned face images that can be used for:
    - FaceDB: Face recognition and search
    - DFL: Model training (src/dst facesets)
    """
    __tablename__ = "aligned_faces"
    
    id = Column(Integer, primary_key=True, index=True)
    person_id = Column(Integer, ForeignKey("persons.id", ondelete="CASCADE"), nullable=False)
    image_path = Column(String(500), nullable=False)  # Path to 512x512 aligned image
    embedding = Column(LargeBinary, nullable=True)  # Face embedding stored with face
    source_type = Column(String(50), default="video")  # video, upload, import
    source_id = Column(Integer, nullable=True)  # Reference to source (video_id, etc.)
    quality_score = Column(Float, nullable=True)  # Face quality score (0-1)
    is_primary = Column(Integer, default=0)  # 1 if this is the person's primary/best face
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    person = relationship("Person", backref="aligned_faces")


