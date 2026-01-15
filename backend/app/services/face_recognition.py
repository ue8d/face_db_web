"""
Face DB Web - Face Recognition Service
"""
import os
import numpy as np
from typing import List, Tuple, Optional
import cv2
from insightface.app import FaceAnalysis

from app.config import get_settings

settings = get_settings()


class FaceRecognitionService:
    """Service for face detection and recognition using InsightFace."""
    
    _instance = None
    
    def __new__(cls):
        """Singleton pattern to avoid loading model multiple times."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        # Initialize InsightFace
        self.app = FaceAnalysis(
            name="buffalo_l",
            root=settings.models_dir,
            providers=["CUDAExecutionProvider", "CPUExecutionProvider"]
        )
        self.app.prepare(ctx_id=0, det_size=(640, 640))
        self._initialized = True
    
    def detect_faces(self, image: np.ndarray) -> List[dict]:
        """
        Detect faces in an image.
        
        Args:
            image: BGR image as numpy array
            
        Returns:
            List of face dictionaries with bbox, embedding, and face image
        """
        faces = self.app.get(image)
        results = []
        
        for face in faces:
            bbox = face.bbox.astype(int)
            x1, y1, x2, y2 = bbox
            
            # Expand bbox slightly for better face crop
            h, w = image.shape[:2]
            padding = int((x2 - x1) * 0.1)
            x1 = max(0, x1 - padding)
            y1 = max(0, y1 - padding)
            x2 = min(w, x2 + padding)
            y2 = min(h, y2 + padding)
            
            face_img = image[y1:y2, x1:x2]
            
            results.append({
                "bbox": (x1, y1, x2, y2),
                "embedding": face.embedding,
                "face_image": face_img,
                "det_score": float(face.det_score),
            })
        
        return results
    
    def compute_similarity(self, embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """
        Compute cosine similarity between two face embeddings.
        
        Args:
            embedding1: First face embedding (512-dim)
            embedding2: Second face embedding (512-dim)
            
        Returns:
            Similarity score between 0 and 1
        """
        embedding1 = embedding1 / np.linalg.norm(embedding1)
        embedding2 = embedding2 / np.linalg.norm(embedding2)
        similarity = np.dot(embedding1, embedding2)
        # Convert from [-1, 1] to [0, 1]
        return float((similarity + 1) / 2)
    
    def find_matching_person(
        self,
        embedding: np.ndarray,
        known_embeddings: List[Tuple[int, np.ndarray]],
        threshold: float = None
    ) -> Optional[Tuple[int, float]]:
        """
        Find the best matching person for a face embedding.
        Uses average embedding per person for better accuracy.
        
        Args:
            embedding: Face embedding to match
            known_embeddings: List of (person_id, embedding) tuples
            threshold: Minimum similarity threshold (default from settings)
            
        Returns:
            Tuple of (person_id, similarity) or None if no match
        """
        if threshold is None:
            threshold = settings.face_similarity_threshold
        
        if not known_embeddings:
            return None
        
        # Group embeddings by person_id and compute average
        person_embeddings = {}
        for person_id, emb in known_embeddings:
            if person_id not in person_embeddings:
                person_embeddings[person_id] = []
            person_embeddings[person_id].append(emb)
        
        # Compute average embedding for each person
        person_avg_embeddings = {}
        for person_id, embeddings in person_embeddings.items():
            avg_embedding = np.mean(embeddings, axis=0)
            # Normalize the average embedding
            avg_embedding = avg_embedding / np.linalg.norm(avg_embedding)
            person_avg_embeddings[person_id] = avg_embedding
        
        best_match = None
        best_similarity = 0.0
        
        # Compare against average embeddings
        for person_id, avg_embedding in person_avg_embeddings.items():
            similarity = self.compute_similarity(embedding, avg_embedding)
            if similarity > best_similarity and similarity >= threshold:
                best_similarity = similarity
                best_match = person_id
        
        if best_match is not None:
            return (best_match, best_similarity)
        return None
    
    def embedding_to_bytes(self, embedding: np.ndarray) -> bytes:
        """Convert embedding array to bytes for database storage."""
        return embedding.astype(np.float32).tobytes()
    
    def bytes_to_embedding(self, data: bytes) -> np.ndarray:
        """Convert bytes from database to embedding array."""
        return np.frombuffer(data, dtype=np.float32)


def get_face_service() -> FaceRecognitionService:
    """Get the singleton face recognition service instance."""
    return FaceRecognitionService()
