import enum  # ← AJOUTER
import uuid
from datetime import datetime

from sqlalchemy import Column, Date, DateTime, Float, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass

class SprintStatus(str, enum.Enum):  # ← AJOUTER
    planned = "planned"
    active = "active"
    completed = "completed"

class Sprint(Base):
    __tablename__ = "sprints"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id = Column(String(100), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    goal = Column(Text, nullable=True)
    status = Column(String(50), default="planned")  # ← String, pas Enum
    start_date = Column(Date, nullable=True)
    end_date = Column(Date, nullable=True)
    planned_points = Column(Integer, default=0)
    completed_points = Column(Integer, default=0)
    velocity_avg = Column(Float, nullable=True)
    jira_sprint_id = Column(String(100), nullable=True)

class JiraToken(Base):
    __tablename__ = "jira_tokens"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id = Column(String(100), nullable=False)
    access_token = Column(Text, nullable=False)
    refresh_token = Column(Text, nullable=True)
    expires_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)