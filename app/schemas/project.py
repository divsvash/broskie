from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from uuid import UUID

class ProjectBase(BaseModel):
    repo_url: str
    goal: str

class ProjectCreate(ProjectBase):
    pass

class Project(ProjectBase):
    id: str
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class TaskBase(BaseModel):
    title: str
    description: str
    sequence_order: int

class Task(TaskBase):
    id: str
    project_id: str
    status: str
    created_at: datetime
    completed_at: Optional[datetime]

    class Config:
        from_attributes = True

class AgentRunBase(BaseModel):
    task_id: str

class AgentRun(AgentRunBase):
    id: str
    status: str
    steps: List[dict]
    tokens_used: Optional[int]
    started_at: datetime
    ended_at: Optional[datetime]

    class Config:
        from_attributes = True
