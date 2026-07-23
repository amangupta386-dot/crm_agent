from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.config import settings
from app.database import get_db
from app.models import Customer, Note, User
from app.schemas import AIRequest, AIResponse, MeetingSummaryRequest
from app.services.activity import log_activity
from app.services.ai_service import ai_service

router = APIRouter(prefix="/ai", tags=["ai"])


def _get_customer_and_notes(db: Session, customer_id: int):
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    notes = (
        db.query(Note)
        .filter(Note.customer_id == customer_id)
        .order_by(Note.created_at.desc())
        .all()
    )
    return customer, notes


async def _run_and_log(
    db: Session,
    customer: Customer,
    action: str,
    title: str,
    result: str,
    used_fallback: bool,
    actor: str,
) -> AIResponse:
    log_activity(
        db,
        customer.id,
        "ai_action",
        title,
        detail=result[:500],
        actor=actor,
    )
    db.commit()
    return AIResponse(
        customer_id=customer.id,
        action=action,
        result=result,
        model=settings.effective_llm_model if not used_fallback else "fallback",
        used_fallback=used_fallback,
    )


@router.post("/follow-up-email", response_model=AIResponse)
async def follow_up_email(
    payload: AIRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    customer, notes = _get_customer_and_notes(db, payload.customer_id)
    result, used_fallback = await ai_service.follow_up_email(
        customer, notes, payload.extra_context
    )
    return await _run_and_log(
        db,
        customer,
        "follow_up_email",
        "AI: Follow-up email generated",
        result,
        used_fallback,
        current_user.username,
    )


@router.post("/summarize-notes", response_model=AIResponse)
async def summarize_notes(
    payload: AIRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    customer, notes = _get_customer_and_notes(db, payload.customer_id)
    if not notes:
        raise HTTPException(status_code=400, detail="No notes to summarize")
    result, used_fallback = await ai_service.summarize_notes(customer, notes)
    return await _run_and_log(
        db,
        customer,
        "summarize_notes",
        "AI: Notes summarized",
        result,
        used_fallback,
        current_user.username,
    )


@router.post("/next-best-action", response_model=AIResponse)
async def next_best_action(
    payload: AIRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    customer, notes = _get_customer_and_notes(db, payload.customer_id)
    result, used_fallback = await ai_service.next_best_action(
        customer, notes, payload.extra_context
    )
    return await _run_and_log(
        db,
        customer,
        "next_best_action",
        "AI: Next best action suggested",
        result,
        used_fallback,
        current_user.username,
    )


@router.post("/meeting-summary", response_model=AIResponse)
async def meeting_summary(
    payload: MeetingSummaryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    customer, _ = _get_customer_and_notes(db, payload.customer_id)
    result, used_fallback = await ai_service.meeting_summary(
        customer, payload.meeting_notes, payload.meeting_title
    )
    return await _run_and_log(
        db,
        customer,
        "meeting_summary",
        f"AI: Meeting summary — {payload.meeting_title}",
        result,
        used_fallback,
        current_user.username,
    )
