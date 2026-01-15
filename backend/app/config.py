"""
Face DB Web - Configuration Management
"""
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Application
    app_password: str = "changeme"
    secret_key: str = "your-secret-key-here-min-32-chars"
    
    # Database
    database_url: str = "postgresql://facedb:facedb_password@postgres:5432/facedb"
    
    # Redis
    redis_url: str = "redis://redis:6379/0"
    
    # Face Recognition
    face_similarity_threshold: float = 0.6
    
    # Video Processing
    frame_sample_interval: float = 1.0
    
    # Paths
    data_dir: str = "/data"
    videos_dir: str = "/data/videos"
    faces_dir: str = "/data/faces"
    models_dir: str = "/data/models"
    
    # JWT
    access_token_expire_minutes: int = 60 * 24 * 7  # 1 week
    
    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
