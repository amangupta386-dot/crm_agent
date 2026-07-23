from sqlalchemy.orm import Session

from app.models import Activity


def log_activity(
    db: Session,
    customer_id: int,
    event_type: str,
    title: str,
    detail: str = "",
    actor: str = "system",
) -> Activity:
    activity = Activity(
        customer_id=customer_id,
        event_type=event_type,
        title=title,
        detail=detail,
        actor=actor,
    )
    db.add(activity)
    db.flush()
    return activity
