"""
Face DB Web - Image Search Router
"""
import os
import uuid
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy import func
import cv2
import numpy as np

from app.database import get_db
from app.models import Person, FaceEmbedding
from app.schemas import PersonResponse
from app.routers.auth import verify_token
from app.routers.persons import convert_thumbnail_path
from app.services.face_recognition import get_face_service
from app.config import get_settings

router = APIRouter(prefix="/search", tags=["Search"])
settings = get_settings()

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


@router.post("/image")
async def search_by_image(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """
    Search for persons in an uploaded image.
    Returns list of detected faces with matching person info.
    """
    # Validate file extension
    _, ext = os.path.splitext(file.filename)
    if ext.lower() not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type not allowed. Allowed types: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    
    # Read image
    try:
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError("Failed to decode image")
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to read image: {str(e)}"
        )
    
    # Get face recognition service
    face_service = get_face_service()
    
    # Detect faces in image
    detected_faces = face_service.detect_faces(image)
    
    if not detected_faces:
        return {
            "message": "No faces detected in the image",
            "faces": []
        }
    
    # Load all known embeddings
    all_embeddings = db.query(FaceEmbedding).all()
    known_embeddings = []
    for emb in all_embeddings:
        embedding = face_service.bytes_to_embedding(emb.embedding)
        known_embeddings.append((emb.person_id, embedding))
    
    # Match each detected face
    results = []
    for i, face_data in enumerate(detected_faces):
        embedding = face_data["embedding"]
        bbox = face_data["bbox"]
        det_score = face_data["det_score"]
        
        # Save face image temporarily
        face_img = face_data["face_image"]
        temp_filename = f"search_{uuid.uuid4().hex[:8]}.jpg"
        temp_path = os.path.join(settings.faces_dir, temp_filename)
        cv2.imwrite(temp_path, face_img)
        
        # Find matching person
        match = face_service.find_matching_person(embedding, known_embeddings)
        
        face_result = {
            "face_index": i,
            "bbox": bbox,
            "detection_score": det_score,
            "face_image_url": f"/faces/{temp_filename}",
            "match": None
        }
        
        if match:
            person_id, similarity = match
            person = db.query(Person).filter(Person.id == person_id).first()
            if person:
                face_result["match"] = {
                    "person_id": person.id,
                    "name": person.name,
                    "note": person.note,
                    "thumbnail_path": convert_thumbnail_path(person.thumbnail_path),
                    "similarity": round(similarity * 100, 1)
                }
        
        results.append(face_result)
    
    return {
        "message": f"Detected {len(results)} face(s)",
        "faces": results
    }
