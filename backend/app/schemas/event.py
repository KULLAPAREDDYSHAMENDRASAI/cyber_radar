"""Pydantic schemas for events, AI analysis, resources, and filters."""
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator


CYBERSECURITY_CATEGORIES = [
    "Ethical Hacking",
    "Penetration Testing",
    "Network Security",
    "Web Application Security",
    "Application Security",
    "Cloud Security",
    "Digital Forensics",
    "Malware Analysis",
    "Reverse Engineering",
    "Cryptography",
    "Vulnerability Assessment",
    "Bug Bounty Hunting",
    "Capture The Flag competitions",
    "Security Operations Centre",
    "SIEM and Threat Intelligence",
    "Incident Response",
    "Red Teaming",
    "Blue Teaming",
    "Purple Teaming",
    "OSINT",
    "Cybersecurity Research",
    "AI Security",
    "IoT Security",
    "Blockchain Security",
    "Security Awareness",
    "Cybersecurity Hackathons",
    "Cybersecurity Internships and Student Competitions",
]

EVENT_TYPES = [
    "Conferences",
    "Summits",
    "Workshops",
    "Seminars",
    "Webinars",
    "Hackathons",
    "CTF competitions",
    "Community meetups",
    "Training sessions",
    "University events",
    "Industry networking events",
    "Online competitions",
]


class GroqEventAnalysis(BaseModel):
    """Strict structured JSON schema validated against Groq LLM outputs."""
    event_title: str = Field(..., min_length=2, max_length=500)
    organizer: str = Field(default="Not specified")
    technical_category: str = Field(default="Cybersecurity Research")
    event_type: str = Field(default="Conferences")
    event_description: str = Field(default="Not specified")
    event_date: str = Field(default="Not specified")
    end_date: str = Field(default="Not specified")
    event_timezone: str = Field(default="Not specified")
    event_format: str = Field(default="Online")  # Physical | Online | Hybrid
    venue: str = Field(default="Not specified")
    online_participation_details: str = Field(default="Not specified")
    difficulty_level: str = Field(default="Intermediate")  # Beginner | Intermediate | Advanced
    registration_deadline: str = Field(default="Not specified")
    fee: str = Field(default="Not specified")
    certificate_availability: str = Field(default="Not specified")
    prize_information: str = Field(default="Not specified")
    networking_opportunities: str = Field(default="Not specified")
    short_summary: str = Field(..., min_length=10, max_length=600)
    detailed_explanation: str = Field(..., min_length=10, max_length=2500)
    why_useful_for_student: str = Field(..., min_length=10, max_length=1200)
    required_prerequisites: str = Field(default="Not specified")
    recommended_preparation_topics: List[str] = Field(default_factory=list)
    relevance_score: int = Field(default=60, ge=0, le=100)


class ResourceOut(BaseModel):
    id: int
    resource_name: str
    resource_description: str
    resource_url: str
    relevance_to_event: str
    preparation_topic: str

    model_config = {"from_attributes": True}


class EventSourceOut(BaseModel):
    id: int
    source_name: str
    source_url: str
    discovered_at: datetime

    model_config = {"from_attributes": True}


class EventChangeOut(BaseModel):
    id: int
    field_changed: str
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    is_significant: bool
    detected_at: datetime

    model_config = {"from_attributes": True}


class EventBase(BaseModel):
    event_title: str = Field(..., min_length=2, max_length=500)
    organizer: str = Field(default="Not specified", max_length=300)
    description: str = Field(default="")
    category: str = Field(default="Cybersecurity Research", max_length=120)
    event_type: str = Field(default="Conferences", max_length=120)
    difficulty: str = Field(default="Intermediate", max_length=50)
    start_datetime: Optional[datetime] = None
    end_datetime: Optional[datetime] = None
    timezone: str = Field(default="UTC", max_length=100)
    event_format: str = Field(default="Online", max_length=50)
    venue: str = Field(default="Not specified", max_length=500)
    online_details: str = Field(default="Not specified")
    city: Optional[str] = Field(default=None, max_length=150)
    state: Optional[str] = Field(default=None, max_length=150)
    country: Optional[str] = Field(default=None, max_length=150)
    official_url: str = Field(..., max_length=1000)
    registration_url: Optional[str] = Field(default=None, max_length=1000)
    registration_deadline: Optional[datetime] = None
    fee: str = Field(default="Not specified", max_length=120)
    is_free: Optional[bool] = None
    certificate_available: str = Field(default="Not specified", max_length=120)
    prize_info: str = Field(default="Not specified", max_length=300)
    networking_opportunities: str = Field(default="Not specified", max_length=300)

    @field_validator("difficulty")
    @classmethod
    def _norm_difficulty(cls, v: str) -> str:
        allowed = {"Beginner", "Intermediate", "Advanced"}
        cleaned = v.strip().capitalize()
        return cleaned if cleaned in allowed else "Intermediate"

    @field_validator("event_format")
    @classmethod
    def _norm_format(cls, v: str) -> str:
        allowed = {"Physical", "Online", "Hybrid"}
        cleaned = v.strip().capitalize()
        return cleaned if cleaned in allowed else "Online"


class EventCreate(EventBase):
    source_name: str = Field(default="Manual Entry", max_length=120)
    source_event_id: Optional[str] = Field(default=None, max_length=255)


class EventUpdate(BaseModel):
    event_title: Optional[str] = Field(default=None, max_length=500)
    organizer: Optional[str] = Field(default=None, max_length=300)
    description: Optional[str] = None
    category: Optional[str] = Field(default=None, max_length=120)
    event_type: Optional[str] = Field(default=None, max_length=120)
    difficulty: Optional[str] = Field(default=None, max_length=50)
    start_datetime: Optional[datetime] = None
    end_datetime: Optional[datetime] = None
    timezone: Optional[str] = Field(default=None, max_length=100)
    event_format: Optional[str] = Field(default=None, max_length=50)
    venue: Optional[str] = Field(default=None, max_length=500)
    online_details: Optional[str] = None
    city: Optional[str] = Field(default=None, max_length=150)
    state: Optional[str] = Field(default=None, max_length=150)
    country: Optional[str] = Field(default=None, max_length=150)
    official_url: Optional[str] = Field(default=None, max_length=1000)
    registration_url: Optional[str] = Field(default=None, max_length=1000)
    registration_deadline: Optional[datetime] = None
    fee: Optional[str] = Field(default=None, max_length=120)
    is_free: Optional[bool] = None
    verification_status: Optional[str] = Field(default=None, max_length=50)
    registration_status: Optional[str] = Field(default=None, max_length=100)
    relevance_score: Optional[int] = Field(default=None, ge=0, le=100)
    is_active: Optional[bool] = None


class EventOut(BaseModel):
    id: int
    source_event_id: str
    source_name: str
    event_title: str
    organizer: str
    description: str
    ai_summary: str
    ai_explanation: str
    why_attend: str
    prerequisites: str
    preparation_topics: List[str]
    ai_engine: str
    category: str
    event_type: str
    difficulty: str
    start_datetime: Optional[datetime]
    end_datetime: Optional[datetime]
    timezone: str
    event_format: str
    venue: str
    online_details: str
    city: Optional[str]
    state: Optional[str]
    country: Optional[str]
    latitude: Optional[float]
    longitude: Optional[float]
    distance_from_chennai: Optional[float]
    distance_from_bengaluru: Optional[float]
    near_chennai: bool
    near_bengaluru: bool
    matched_locations: List[dict]
    official_url: str
    registration_url: Optional[str]
    registration_deadline: Optional[datetime]
    fee: str
    is_free: Optional[bool]
    certificate_available: str
    prize_info: str
    networking_opportunities: str
    registration_status: str
    relevance_score: int
    verification_status: str
    verification_notes: str
    is_active: bool
    first_discovered_at: datetime
    last_verified_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    resources: List[ResourceOut] = []
    sources: List[EventSourceOut] = []
    changes: List[EventChangeOut] = []

    model_config = {"from_attributes": True}


class EventListResponse(BaseModel):
    items: List[EventOut]
    total: int
    page: int
    page_size: int
