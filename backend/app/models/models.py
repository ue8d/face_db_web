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
