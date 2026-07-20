import argparse
import os
from dotenv import load_dotenv
from app.core.database import SessionLocal, init_db
from app.models import base as models
from app.worker.agent import AgentWorker

load_dotenv()

def main():
    parser = argparse.ArgumentParser(description="Autonomous Agent Platform CLI")
    parser.add_argument("--repo", required=True, help="GitHub repository URL")
    parser.add_argument("--goal", required=True, help="Goal for the agent")
    args = parser.parse_args()

    # Initialize database
    init_db()
    
    db = SessionLocal()
    try:
        # Create project
        project = models.Project(repo_url=args.repo, goal=args.goal)
        db.add(project)
        db.commit()
        db.refresh(project)
        
        print(f"Project created with ID: {project.id}")
        print(f"Goal: {project.goal}")
        print(f"Repo: {project.repo_url}")
        
        # Start worker
        worker = AgentWorker(db)
        print("\nStarting agent worker...")
        worker.run_project(project.id)
        
        # Final status
        db.refresh(project)
        print(f"\nProject finished with status: {project.status}")
        
        # Summary of runs
        tasks = db.query(models.Task).filter(models.Task.project_id == project.id).all()
        for task in tasks:
            print(f"- Task: {task.title} | Status: {task.status}")
            for run in task.runs:
                print(f"  - Run: {run.id} | Status: {run.status} | Steps: {len(run.steps)}")

    finally:
        db.close()

if __name__ == "__main__":
    main()
