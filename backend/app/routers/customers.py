from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.auth import get_current_user
from app.database import get_db
from app.models import Customer, User
from app.schemas import CustomerCreate, CustomerOut, CustomerUpdate
from app.services.activity import log_activity

router = APIRouter(tags=["customers"])


@router.post("/customers", response_model=CustomerOut, status_code=201)
def create_customer(
    payload: CustomerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = db.query(Customer).filter(Customer.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    customer = Customer(**payload.model_dump())
    if not customer.owner:
        customer.owner = current_user.username
    db.add(customer)
    db.flush()
    log_activity(
        db,
        customer.id,
        "created",
        f"Customer created: {customer.name}",
        detail=f"Status={customer.status}, Company={customer.company}",
        actor=current_user.username,
    )
    db.commit()
    db.refresh(customer)
    return customer


@router.get("/customers", response_model=list[CustomerOut])
def list_customers(
    q: str | None = Query(None, description="Search name, email, company"),
    status: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Customer)
    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(
                Customer.name.ilike(like),
                Customer.email.ilike(like),
                Customer.company.ilike(like),
            )
        )
    if status:
        query = query.filter(Customer.status == status)
    return query.order_by(Customer.updated_at.desc()).all()


@router.get("/customer/{customer_id}", response_model=CustomerOut)
def get_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    return customer


@router.put("/customer/{customer_id}", response_model=CustomerOut)
def update_customer(
    customer_id: int,
    payload: CustomerUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    data = payload.model_dump(exclude_unset=True)
    if "email" in data and data["email"] != customer.email:
        clash = db.query(Customer).filter(Customer.email == data["email"]).first()
        if clash:
            raise HTTPException(status_code=400, detail="Email already registered")

    old_status = customer.status
    for key, value in data.items():
        setattr(customer, key, value)

    changes = ", ".join(f"{k}={v}" for k, v in data.items())
    log_activity(
        db,
        customer.id,
        "updated",
        f"Customer updated: {customer.name}",
        detail=changes,
        actor=current_user.username,
    )
    if "status" in data and data["status"] != old_status:
        log_activity(
            db,
            customer.id,
            "status_changed",
            f"Status: {old_status} → {data['status']}",
            actor=current_user.username,
        )

    db.commit()
    db.refresh(customer)
    return customer


@router.delete("/customer/{customer_id}", status_code=204)
def delete_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    db.delete(customer)
    db.commit()
    return None
