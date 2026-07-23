from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field


# --- Auth ---
class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str
    full_name: str


class UserOut(BaseModel):
    id: int
    username: str
    full_name: str

    model_config = {"from_attributes": True}


# --- Customers ---
class CustomerCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    email: EmailStr
    phone: str = ""
    company: str = ""
    status: str = "lead"
    deal_value: float = 0.0
    owner: str = "sales"
    tags: str = ""


class CustomerUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=128)
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    company: Optional[str] = None
    status: Optional[str] = None
    deal_value: Optional[float] = None
    owner: Optional[str] = None
    tags: Optional[str] = None


class CustomerOut(BaseModel):
    id: int
    name: str
    email: str
    phone: str
    company: str
    status: str
    deal_value: float
    owner: str
    tags: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# --- Notes ---
class NoteCreate(BaseModel):
    customer_id: int
    title: str = ""
    content: str = Field(..., min_length=1)
    note_type: str = "general"
    author: str = "sales"


class NoteOut(BaseModel):
    id: int
    customer_id: int
    title: str
    content: str
    note_type: str
    author: str
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Activities / Timeline ---
class ActivityOut(BaseModel):
    id: int
    customer_id: int
    event_type: str
    title: str
    detail: str
    actor: str
    created_at: datetime

    model_config = {"from_attributes": True}


# --- AI ---
class AIRequest(BaseModel):
    customer_id: int
    extra_context: str = ""


class MeetingSummaryRequest(BaseModel):
    customer_id: int
    meeting_notes: str = Field(..., min_length=1)
    meeting_title: str = "Sales Meeting"


class AIResponse(BaseModel):
    customer_id: int
    action: str
    result: str
    model: str
    used_fallback: bool = False
