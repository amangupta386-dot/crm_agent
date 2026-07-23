from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Customer, Note, User
from app.schemas import NoteCreate, NoteOut
from app.services.activity import log_activity

router = APIRouter(tags=["notes"])


@router.post("/notes", response_model=NoteOut, status_code=201)
def create_note(
    payload: NoteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    customer = db.query(Customer).filter(Customer.id == payload.customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    note = Note(**payload.model_dump())
    if not note.author:
        note.author = current_user.username
    db.add(note)
    db.flush()
    log_activity(
        db,
        customer.id,
        "note_added",
        f"Note added: {note.title or note.note_type}",
        detail=note.content[:300],
        actor=current_user.username,
    )
    db.commit()
    db.refresh(note)
    return note


@router.get("/notes/{customer_id}", response_model=list[NoteOut])
def get_notes(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    return (
        db.query(Note)
        .filter(Note.customer_id == customer_id)
        .order_by(Note.created_at.desc())
        .all()
    )


@router.delete("/notes/{note_id}", status_code=204)
def delete_note(
    note_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    note = db.query(Note).filter(Note.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    db.delete(note)
    db.commit()
    return None
