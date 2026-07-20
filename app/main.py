from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from typing import List
import os
from datetime import datetime
from app.core.database import get_db, init_db
from app.models import base as models
from app.schemas import project as schemas
from app.worker.agent import AgentWorker

app = FastAPI(title="Autonomous Agent Platform")
templates = Jinja2Templates(directory=os.path.join(os.path.dirname(__file__), "templates"))

@app.on_event("startup")
def on_startup():
    init_db()

@app.post("/projects/", response_model=schemas.Project)
def create_project(project: schemas.ProjectCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    db_project = models.Project(repo_url=project.repo_url, goal=project.goal)
    db.add(db_project)
    db.commit()
    db.refresh(db_project)
    
    # Milestone 2: Trigger execution in background
    # P0-1: Pass only project_id, worker handles its own session
    worker = AgentWorker()
    background_tasks.add_task(worker.run_project, db_project.id)
    
    return db_project

@app.post("/api/v1/telegram/webhook")
async def telegram_webhook(request: Request, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    data = await request.json()
    message = data.get("message", {})
    text = message.get("text", "").lower().strip()
    chat_id = str(message.get("chat", {}).get("id"))
    
    # Condition 1: Verify chat_id (Single user for M2)
    from app.core.config import settings
    if chat_id != settings.TELEGRAM_CHAT_ID:
        return {"status": "ignored", "reason": "unauthorized_chat"}

    # Find the awaiting_approval project for this chat
    project = db.query(models.Project).filter(
        models.Project.status == "awaiting_approval"
    ).order_by(models.Project.created_at.desc()).first()

    if not project:
        return {"status": "ignored", "reason": "no_project_awaiting_approval"}

    decision = None
    if "approve" in text:
        decision = "approve"
    elif "reject" in text:
        decision = "reject"
    else:
        return {"status": "ignored", "reason": "invalid_command"}

    # Idempotency Guard & Condition 2: Update status and commit before enqueuing
    project.status = "approved" if decision == "approve" else "rejected"
    
    # Update approval record
    approval = db.query(models.Approval).filter(
        models.Approval.project_id == project.id,
        models.Approval.status.in_(["sent", "reminded"])
    ).first()
    if approval:
        approval.status = "decided"
        approval.decision = decision
        approval.decided_at = datetime.utcnow()
    
    db.commit() # Condition 2: Commit before enqueue
    
    # P0-1: Pass only project_id and decision, worker handles its own session
    worker = AgentWorker()
    background_tasks.add_task(worker.resume_project, project.id, decision)
    
    return {"status": "ok"}

@app.get("/projects/", response_model=List[schemas.Project])
def read_projects(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    projects = db.query(models.Project).offset(skip).limit(limit).all()
    return projects

@app.get("/projects/{project_id}", response_class=HTMLResponse)
def get_project_status(project_id: str, request: Request, db: Session = Depends(get_db)):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    return templates.TemplateResponse("project_status.html", {"request": request, "project": project})

@app.get("/api/v1/projects/{project_id}", response_model=schemas.Project)
def read_project_api(project_id: str, db: Session = Depends(get_db)):
    db_project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if db_project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return db_project
