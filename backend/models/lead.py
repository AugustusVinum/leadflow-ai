from pydantic import BaseModel, EmailStr
from typing import Optional


class Lead(BaseModel):
    id: Optional[int] = None
    name: str
    email: str
    company: str
    role: str
    industry: str


class ScoreResult(BaseModel):
    score: int
    category: str  # "hot" | "warm" | "cold"
    reason: str


class MessageResult(BaseModel):
    subject: str
    body: str


class LeadResult(BaseModel):
    id: Optional[int] = None
    lead_id: int
    score: int
    category: str
    reason: str
    subject: str
    body: str


class LeadWithResult(BaseModel):
    lead: Lead
    result: Optional[LeadResult] = None
