"""
Face DB Web - Persons Router
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models import Person, FaceEmbedding, VideoAppearance
from app.schemas import (
    PersonCreate,
    PersonUpdate,
    PersonResponse,
    PersonListResponse,
    PersonMergeRequest,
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
    
    return PersonResponse(
        id=person.id,
        name=person.name,
        note=person.note,
        thumbnail_path=convert_thumbnail_path(person.thumbnail_path),
        created_at=person.created_at,
        updated_at=person.updated_at,
        embedding_count=embedding_count,
        appearance_count=appearance_count,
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
