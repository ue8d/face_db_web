"""
Face DB Web - Persons Router
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models import Person, FaceEmbedding, VideoAppearance, AlignedFace
from app.schemas import (
    PersonCreate,
    PersonUpdate,
    PersonResponse,
    PersonListResponse,
    PersonMergeRequest,
    AlignedFaceResponse,
    AlignedFaceListResponse,
)
from app.routers.auth import verify_token

router = APIRouter(prefix="/persons", tags=["Persons"])


def convert_thumbnail_path(path: str) -> str:
    """Convert internal path to URL path."""
    if path and path.startswith("/data/faces/"):
        return path.replace("/data/faces/", "/faces/")
    return path


def get_person_response(db: Session, person: Person) -> PersonResponse:
    """Convert Person model to PersonResponse with counts."""
    embedding_count = db.query(func.count(FaceEmbedding.id)).filter(
        FaceEmbedding.person_id == person.id
    ).scalar()
    appearance_count = db.query(func.count(VideoAppearance.id)).filter(
        VideoAppearance.person_id == person.id
    ).scalar()
    aligned_face_count = db.query(func.count(AlignedFace.id)).filter(
        AlignedFace.person_id == person.id
    ).scalar()
    
    return PersonResponse(
        id=person.id,
        name=person.name,
        note=person.note,
        thumbnail_path=convert_thumbnail_path(person.thumbnail_path),
        created_at=person.created_at,
        updated_at=person.updated_at,
        embedding_count=embedding_count,
        appearance_count=appearance_count,
        aligned_face_count=aligned_face_count,
    )


@router.get("", response_model=PersonListResponse)
async def list_persons(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """List all persons with pagination and search."""
    query = db.query(Person)
    
    if search:
        query = query.filter(Person.name.ilike(f"%{search}%"))
    
    total = query.count()
    persons = query.order_by(Person.updated_at.desc()).offset(
        (page - 1) * page_size
    ).limit(page_size).all()
    
    items = [get_person_response(db, p) for p in persons]
    
    return PersonListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{person_id}", response_model=PersonResponse)
async def get_person(
    person_id: int,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Get a person by ID."""
    person = db.query(Person).filter(Person.id == person_id).first()
    if not person:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Person not found"
        )
    return get_person_response(db, person)


@router.post("", response_model=PersonResponse, status_code=status.HTTP_201_CREATED)
async def create_person(
    request: PersonCreate,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Create a new person."""
    person = Person(name=request.name, note=request.note)
    db.add(person)
    db.commit()
    db.refresh(person)
    return get_person_response(db, person)


@router.put("/{person_id}", response_model=PersonResponse)
async def update_person(
    person_id: int,
    request: PersonUpdate,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Update a person."""
    person = db.query(Person).filter(Person.id == person_id).first()
    if not person:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Person not found"
        )
    
    if request.name is not None:
        person.name = request.name
    if request.note is not None:
        person.note = request.note
    
    db.commit()
    db.refresh(person)
    return get_person_response(db, person)


@router.delete("/{person_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_person(
    person_id: int,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Delete a person."""
    person = db.query(Person).filter(Person.id == person_id).first()
    if not person:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Person not found"
        )
    
    db.delete(person)
    db.commit()


@router.post("/merge", response_model=PersonResponse)
async def merge_persons(
    request: PersonMergeRequest,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Merge two persons into one. Source person will be deleted."""
    if request.source_id == request.target_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Source and target person cannot be the same"
        )
    
    source = db.query(Person).filter(Person.id == request.source_id).first()
    target = db.query(Person).filter(Person.id == request.target_id).first()
    
    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Source person not found"
        )
    if not target:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Target person not found"
        )
    
    # Move embeddings from source to target
    db.query(FaceEmbedding).filter(
        FaceEmbedding.person_id == request.source_id
    ).update({"person_id": request.target_id})
    
    # Move appearances from source to target
    db.query(VideoAppearance).filter(
        VideoAppearance.person_id == request.source_id
    ).update({"person_id": request.target_id})
    
    # Delete source person
    db.delete(source)
    db.commit()
    db.refresh(target)
    
    return get_person_response(db, target)


def convert_aligned_face_path(path: str) -> str:
    """Convert internal path to URL path for aligned faces."""
    if path and path.startswith("/data/"):
        return path.replace("/data/", "/")
    return path


@router.get("/{person_id}/faces", response_model=AlignedFaceListResponse)
async def get_person_faces(
    person_id: int,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Get all aligned faces for a person (for FaceDB and DFL)."""
    person = db.query(Person).filter(Person.id == person_id).first()
    if not person:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Person not found"
        )
    
    # Get faces from AlignedFace table
    aligned_faces = db.query(AlignedFace).filter(
        AlignedFace.person_id == person_id
    ).order_by(AlignedFace.quality_score.desc().nullslast()).all()
    
    # Also include faces from FaceEmbedding table (legacy)
    if len(aligned_faces) == 0:
        # Fall back to face embeddings if no aligned faces
        embeddings = db.query(FaceEmbedding).filter(
            FaceEmbedding.person_id == person_id,
            FaceEmbedding.source_image_path.isnot(None)
        ).all()
        
        items = []
        for emb in embeddings:
            items.append(AlignedFaceResponse(
                id=emb.id * -1,  # Negative ID to distinguish from aligned_faces
                person_id=emb.person_id,
                image_path=convert_aligned_face_path(emb.source_image_path),
                source_type="embedding",
                source_id=None,
                quality_score=None,
                is_primary=0,
                created_at=emb.created_at
            ))
        
        return AlignedFaceListResponse(items=items, total=len(items))
    
    items = []
    for face in aligned_faces:
        items.append(AlignedFaceResponse(
            id=face.id,
            person_id=face.person_id,
            image_path=convert_aligned_face_path(face.image_path),
            source_type=face.source_type,
            source_id=face.source_id,
            quality_score=face.quality_score,
            is_primary=face.is_primary,
            created_at=face.created_at
        ))
    
    return AlignedFaceListResponse(items=items, total=len(items))


@router.get("/{person_id}/appearances")
async def get_person_appearances(
    person_id: int,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Get list of videos this person appears in."""
    from app.models import Video
    
    # Verify person exists
    person = db.query(Person).filter(Person.id == person_id).first()
    if not person:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Person not found"
        )
    
    # Get appearances with video info
    appearances = db.query(VideoAppearance).filter(
        VideoAppearance.person_id == person_id
    ).all()
    
    items = []
    for app in appearances:
        video = db.query(Video).filter(Video.id == app.video_id).first()
        if video:
            items.append({
                "appearance_id": app.id,
                "video_id": video.id,
                "video_name": video.original_name,
                "timestamp_start": app.timestamp_start,
                "confidence": app.confidence,
                "face_image_path": convert_thumbnail_path(app.face_image_path) if app.face_image_path else None,
            })
    
    return {"items": items, "total": len(items)}


@router.delete("/{person_id}/appearances/{appearance_id}")
async def delete_person_appearance(
    person_id: int,
    appearance_id: int,
    reassign: bool = True,  # Re-analyze faces and reassign to other/new person
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """
    Remove a video appearance record (unlink person from video).
    If reassign=True, re-analyzes associated face images and assigns them to
    other matching persons or creates a new person.
    """
    from app.services.face_recognition import get_face_service
    
    appearance = db.query(VideoAppearance).filter(
        VideoAppearance.id == appearance_id,
        VideoAppearance.person_id == person_id
    ).first()
    
    if not appearance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Appearance not found"
        )
    
    video_id = appearance.video_id
    reassigned_to = None
    new_person_created = False
    
    if reassign:
        # Get aligned faces from this video for this person that have embeddings
        related_faces = db.query(AlignedFace).filter(
            AlignedFace.person_id == person_id,
            AlignedFace.source_id == video_id,
            AlignedFace.embedding != None
        ).all()
        
        if related_faces:
            face_service = get_face_service()
            
            # Get all known embeddings EXCEPT from the current person
            known_embeddings = []
            embeddings_query = db.query(FaceEmbedding).filter(
                FaceEmbedding.person_id != person_id
            ).all()
            for emb in embeddings_query:
                known_embeddings.append((
                    emb.person_id,
                    face_service.bytes_to_embedding(emb.embedding)
                ))
            
            # Try to match first face with existing persons
            first_face = related_faces[0]
            embedding = face_service.bytes_to_embedding(first_face.embedding)
            match = face_service.find_matching_person(embedding, known_embeddings)
            
            if match:
                # Found a match - reassign all faces to this person
                target_person_id, similarity = match
                for face in related_faces:
                    face.person_id = target_person_id
                reassigned_to = target_person_id
            else:
                # No match - create new person
                new_person = Person(name=f"新規人物_{appearance_id}")
                db.add(new_person)
                db.flush()  # Get the new ID
                
                # Reassign faces to new person
                for face in related_faces:
                    face.person_id = new_person.id
                
                # Set first face as thumbnail
                if related_faces[0].image_path:
                    new_person.thumbnail_path = related_faces[0].image_path
                
                # Create embedding for new person using first face
                embedding_record = FaceEmbedding(
                    person_id=new_person.id,
                    embedding=first_face.embedding,
                    source_image_path=first_face.image_path
                )
                db.add(embedding_record)
                
                reassigned_to = new_person.id
                new_person_created = True
    
    db.delete(appearance)
    db.commit()
    
    return {
        "status": "deleted",
        "appearance_id": appearance_id,
        "reassigned_to": reassigned_to,
        "new_person_created": new_person_created
    }


@router.delete("/{person_id}/faces/{face_id}")
async def delete_person_face(
    person_id: int,
    face_id: int,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Delete a face image from the gallery."""
    import os
    
    face = db.query(AlignedFace).filter(
        AlignedFace.id == face_id,
        AlignedFace.person_id == person_id
    ).first()
    
    if not face:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Face not found"
        )
    
    # Delete file
    if face.image_path and os.path.exists(face.image_path):
        try:
            os.remove(face.image_path)
        except Exception:
            pass
    
    # Delete from database
    db.delete(face)
    db.commit()
    
    return {"status": "deleted", "face_id": face_id}


from pydantic import BaseModel as PydanticBaseModel

class BulkDeleteRequest(PydanticBaseModel):
    face_ids: List[int]


@router.post("/{person_id}/faces/bulk-delete")
async def bulk_delete_faces(
    person_id: int,
    request: BulkDeleteRequest,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Delete multiple face images at once."""
    import os
    
    face_ids = request.face_ids
    if not face_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No face IDs provided"
        )
    
    # Get all faces to delete
    faces = db.query(AlignedFace).filter(
        AlignedFace.id.in_(face_ids),
        AlignedFace.person_id == person_id
    ).all()
    
    deleted_count = 0
    for face in faces:
        # Delete file
        if face.image_path and os.path.exists(face.image_path):
            try:
                os.remove(face.image_path)
            except Exception:
                pass
        
        # Delete from database
        db.delete(face)
        deleted_count += 1
    
    db.commit()
    
    return {"status": "deleted", "deleted_count": deleted_count}


@router.post("/{person_id}/faces/{face_id}/set-primary")
async def set_primary_face(
    person_id: int,
    face_id: int,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """Set a face image as the primary/thumbnail for the person."""
    
    face = db.query(AlignedFace).filter(
        AlignedFace.id == face_id,
        AlignedFace.person_id == person_id
    ).first()
    
    if not face:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Face not found"
        )
    
    # Reset all other faces to non-primary
    db.query(AlignedFace).filter(
        AlignedFace.person_id == person_id
    ).update({"is_primary": 0})
    
    # Set this face as primary
    face.is_primary = 1
    
    # Update person's thumbnail
    person = db.query(Person).filter(Person.id == person_id).first()
    if person:
        person.thumbnail_path = face.image_path
    
    db.commit()
    
    return {"status": "updated", "face_id": face_id}


@router.post("/{person_id}/faces/{face_id}/register-embedding")
async def register_face_embedding(
    person_id: int,
    face_id: int,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_token),
):
    """
    Register a face image as an embedding for improved recognition.
    This allows selecting high-quality faces to improve matching accuracy.
    Uses stored embedding if available, otherwise tries to detect.
    """
    import cv2
    from app.services.face_recognition import get_face_service
    
    face = db.query(AlignedFace).filter(
        AlignedFace.id == face_id,
        AlignedFace.person_id == person_id
    ).first()
    
    if not face:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Face not found"
        )
    
    face_service = get_face_service()
    embedding = None
    
    # Try to use stored embedding first
    if face.embedding:
        embedding = face_service.bytes_to_embedding(face.embedding)
    else:
        # Fall back to re-detection
        import os
        if not face.image_path or not os.path.exists(face.image_path):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Face image file not found"
            )
        
        image = cv2.imread(face.image_path)
        if image is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to load face image"
            )
        
        detected_faces = face_service.detect_faces(image)
        
        if not detected_faces:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No face detected in the image. This face was saved without embedding data."
            )
        
        embedding = detected_faces[0]["embedding"]
    
    # Create new embedding record
    embedding_record = FaceEmbedding(
        person_id=person_id,
        embedding=face_service.embedding_to_bytes(embedding),
        source_image_path=face.image_path
    )
    db.add(embedding_record)
    db.commit()
    
    # Count total embeddings for this person
    embedding_count = db.query(FaceEmbedding).filter(
        FaceEmbedding.person_id == person_id
    ).count()
    
    return {
        "status": "registered",
        "face_id": face_id,
        "embedding_id": embedding_record.id,
        "total_embeddings": embedding_count
    }
