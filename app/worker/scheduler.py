import time
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.models import base as models
from app.services.telegram import TelegramService
import logging

logger = logging.getLogger(__name__)

def check_timeouts():
    """
    Background job to handle approval timeouts and re-notifications.
    Run this periodically (e.g., every 5 minutes).
    """
    db = SessionLocal()
    tg = TelegramService()
    try:
        now = datetime.utcnow()
        
        # 1. Re-notification (2 hours)
        two_hours_ago = now - timedelta(hours=2)
        pending_approvals = db.query(models.Approval).filter(
            models.Approval.status == "sent",
            models.Approval.created_at <= two_hours_ago
        ).all()
        
        for approval in pending_approvals:
            project = approval.project
            if project.status == "awaiting_approval":
                logger.info(f"Re-notifying user for project {project.id}")
                tg.send_message(f"🔔 *Reminder:* Project {project.id[:8]} is still awaiting your approval.\nGoal: {project.goal}")
                approval.status = "reminded"
                approval.reminded_at = now # P2-3: Set reminded_at
                db.commit()

        # 2. Parking (24 hours) - P0-3: Measure from approval creation
        twenty_four_hours_ago = now - timedelta(hours=24)
        stale_approvals = db.query(models.Approval).filter(
            models.Approval.status.in_(["sent", "reminded"]),
            models.Approval.created_at <= twenty_four_hours_ago
        ).all()
        
        for approval in stale_approvals:
            project = approval.project
            if project.status == "awaiting_approval":
                logger.info(f"Parking project {project.id} due to 24h timeout")
                
                # P1-3: Collapse transient state, single commit
                project.status = "parked"
                approval.status = "timed_out"
                db.commit()
                
                tg.send_message(f"⌛ *Timeout:* Project {project.id[:8]} has been parked after 24 hours of inactivity.")

    except Exception as e:
        logger.error(f"Error in timeout scheduler: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    # Simple loop for standalone runner
    logger.info("Starting timeout scheduler...")
    while True:
        check_timeouts()
        time.sleep(300) # Check every 5 minutes
