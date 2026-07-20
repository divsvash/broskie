from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified
from app.models import base as models
from app.services.llm import LLMService
from app.services.executor import CodeExecutor
from app.services.github import GitHubClient
from datetime import datetime

from app.core.database import SessionLocal

class AgentWorker:
    def __init__(self):
        # Removed self.db to fix P0-1 session lifecycle issue
        self.llm = LLMService()
        self.executor = CodeExecutor()
        self.github = GitHubClient()

    def run_project(self, project_id: str):
        """
        Initial phase: Planning and Execution.
        Ends at the approval gate.
        """
        db = SessionLocal() # Condition P0-1: Own session for BackgroundTask
        try:
            project = db.query(models.Project).filter(models.Project.id == project_id).first()
            if not project:
                return

            # 1. Planning Phase
            project.status = "planning"
            db.commit()
            
            tasks_data = self.llm.plan_tasks(project.repo_url, project.goal)
            
            # P1-2: Handle empty tasks due to parse failure
            if not tasks_data:
                project.status = "failed"
                db.commit()
                return

            tasks = []
            for i, t in enumerate(tasks_data):
                task = models.Task(
                    project_id=project.id,
                    title=t['title'],
                    description=t['description'],
                    sequence_order=i,
                    status="pending"
                )
                db.add(task)
                tasks.append(task)
            
            db.commit()

            # 2. Execution Phase
            project.status = "in_progress"
            db.commit()

            # N1: Minimal repo_name parsing
            repo_url = project.repo_url.rstrip("/")
            if repo_url.endswith(".git"):
                repo_url = repo_url[:-4]
            repo_name = repo_url.split("/")[-1]
            
            branch_name = f"agent-project-{project.id[:8]}"
            
            # P0-4: One branch per project
            self.github.create_branch(repo_name, branch_name)

            completed_any = False
            failed_any = False
            for task in sorted(tasks, key=lambda x: x.sequence_order):
                if self.execute_task(task, repo_name, branch_name, db):
                    completed_any = True
                else:
                    failed_any = True

            # N2: PR guard - Only create PR if at least one task succeeded
            if completed_any:
                pr_res = self.github.create_pull_request(
                    repo_name, f"Agent: {project.goal[:50]}...", branch_name, body=project.goal
                )
                pr_url = pr_res.get("html_url")
                pr_number = pr_res.get("number")
                
                # P0-2: Store PR number and URL
                project.pr_number = pr_number
                project.pr_url = pr_url
                
                # Update project state for approval
                project.status = "awaiting_approval"
                project.has_partial_failure = failed_any
                db.commit()
                
                # Send Telegram notification
                from app.services.telegram import TelegramService
                tg = TelegramService()
                tg_res = tg.send_approval_request(project.id, pr_url, project.goal, failed_any) or {}
                
                # Record approval request
                approval = models.Approval(
                    project_id=project.id,
                    external_msg_id=str(tg_res.get("result", {}).get("message_id")),
                    status="sent"
                )
                db.add(approval)
                db.commit()
            else:
                project.status = "failed"
                db.commit()

        except Exception:
            db.rollback()
            project.status = "failed"
            db.commit()
            raise
        finally:
            db.close()

    def resume_project(self, project_id: str, decision: str):
        """
        Second phase: Handle user approval/rejection.
        Triggered by Telegram webhook.
        """
        db = SessionLocal() # Condition P0-1: Own session
        try:
            project = db.query(models.Project).filter(models.Project.id == project_id).first()
            if not project or project.status not in ["approved", "rejected"]:
                return

            repo_url = project.repo_url.rstrip("/")
            if repo_url.endswith(".git"):
                repo_url = repo_url[:-4]
            repo_name = repo_url.split("/")[-1]
            
            # P0-2: Implement actual merge/close using stored pr_number
            if decision == "approve" and project.pr_number:
                self.github.merge_pull_request(repo_name, project.pr_number)
                project.status = "merged" # P1-2: Distinct terminal status
            elif decision == "reject" and project.pr_number:
                self.github.close_pull_request(repo_name, project.pr_number)
                project.status = "closed" # P1-2: Distinct terminal status

            db.commit()
            
            # Notify user of completion
            from app.services.telegram import TelegramService
            tg = TelegramService()
            tg.send_message(f"✅ Project {project_id[:8]} {decision}d and processed.")

        except Exception as e:
            db.rollback()
            project.status = "failed"
            db.commit()
            raise
        finally:
            db.close()

    def execute_task(self, task: models.Task, repo_name: str, branch_name: str, db: Session) -> bool:
        task.status = "in_progress"
        db.commit()

        # Create an agent run
        run = models.AgentRun(
            task_id=task.id,
            status="started",
            steps=[]
        )
        db.add(run)
        db.commit()

        try:
            # Get code from LLM
            code = self.llm.execute_task(task.description, {"task_title": task.title})
            
            # Log step
            run.steps.append({
                "step": "generate_code",
                "action": "llm_call",
                "observation": "Code generated",
                "timestamp": datetime.utcnow().isoformat()
            })
            flag_modified(run, "steps")
            db.commit()

            # Execute code
            result = self.executor.execute_python(code)
            
            # Log execution
            run.steps.append({
                "step": "execute_code",
                "action": "subprocess_run",
                "observation": result,
                "timestamp": datetime.utcnow().isoformat()
            })
            flag_modified(run, "steps")
            db.commit()

            # P0-4: Incremental commit if execution succeeded (Sync call)
            if result["exit_code"] == 0:
                self.github.commit_and_push(
                    repo_name, branch_name, f"task_{task.sequence_order}.py", code, f"Agent: {task.title}"
                )

                run.steps.append({
                    "step": "github_push",
                    "action": "github_api_call",
                    "observation": f"Committed to branch {branch_name}",
                    "timestamp": datetime.utcnow().isoformat()
                })
                flag_modified(run, "steps")
            
            task.status = "completed"
            task.completed_at = datetime.utcnow()
            run.status = "completed"
            run.ended_at = datetime.utcnow()
            db.commit()
            return True
            
        except Exception as e:
            # P0-3: Correct transaction safety - avoid use-after-rollback
            db.rollback()
            
            # Re-fetch objects to avoid DetachedInstanceError
            run = db.query(models.AgentRun).filter(models.AgentRun.id == run.id).first()
            task = db.query(models.Task).filter(models.Task.id == task.id).first()
            
            if run:
                run.status = "failed"
                run.steps.append({
                    "step": "error",
                    "action": "exception",
                    "observation": str(e),
                    "timestamp": datetime.utcnow().isoformat()
                })
                flag_modified(run, "steps")
            if task:
                task.status = "failed"
            
            db.commit()
            return False
