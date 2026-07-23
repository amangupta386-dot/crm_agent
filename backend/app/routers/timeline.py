from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Activity, Customer, User
from app.schemas import ActivityOut

router = APIRouter(tags=["timeline"])


@router.get("/timeline/{customer_id}", response_model=list[ActivityOut])
def get_timeline(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    return (
        db.query(Activity)
        .filter(Activity.customer_id == customer_id)
        .order_by(Activity.created_at.desc())
        .all()
    )
