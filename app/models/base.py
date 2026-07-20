from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, JSON, func, Boolean
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime

Base = declarative_base()

def generate_uuid():
    return str(uuid.uuid4())

class Project(Base):
    __tablename__ = "projects"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    repo_url = Column(String, nullable=False)
    goal = Column(String, nullable=False)
    status = Column(String, nullable=False, default="pending") # pending, planning, in_progress, completed, failed, awaiting_approval, approved, rejected, timed_out, parked
    has_partial_failure = Column(Boolean, nullable=False, default=False)
    pr_number = Column(Integer)
    pr_url = Column(String)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    tasks = relationship("Task", back_populates="project")
    approvals = relationship("Approval", back_populates="project")

class Approval(Base):
    __tablename__ = "approvals"

    id = Column(String, primary_key=True, default=generate_uuid)
    project_id = Column(String, ForeignKey("projects.id"), nullable=False)
    channel = Column(String, nullable=False, default="telegram")
    external_msg_id = Column(String)
    decision = Column(String) # approve, reject
    status = Column(String, nullable=False, default="sent") # sent, reminded, decided, timed_out
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    reminded_at = Column(DateTime)
    decided_at = Column(DateTime)

    project = relationship("Project", back_populates="approvals")

class Task(Base):
    __tablename__ = "tasks"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    project_id = Column(String, ForeignKey("projects.id"), nullable=False)
    title = Column(String, nullable=False)
    description = Column(String, nullable=False)
    status = Column(String, nullable=False, default="pending")
    sequence_order = Column(Integer, nullable=False, default=0)
    input_context = Column(JSON)
    output = Column(JSON)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    completed_at = Column(DateTime)
    
    project = relationship("Project", back_populates="tasks")
    runs = relationship("AgentRun", back_populates="task")

class AgentRun(Base):
    __tablename__ = "agent_runs"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    task_id = Column(String, ForeignKey("tasks.id"), nullable=False)
    status = Column(String, nullable=False, default="started")
    steps = Column(JSON, nullable=False, default=list)
    tokens_used = Column(Integer)
    started_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    ended_at = Column(DateTime)
    
    task = relationship("Task", back_populates="runs")
