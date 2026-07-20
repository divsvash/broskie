import httpx
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

class TelegramService:
    def __init__(self):
        self.token = settings.TELEGRAM_BOT_TOKEN
        self.chat_id = settings.TELEGRAM_CHAT_ID
        self.base_url = f"https://api.telegram.org/bot{self.token}"

    def send_message(self, text: str) -> dict:
        """
        Sends a message to the configured Telegram chat.
        """
        url = f"{self.base_url}/sendMessage"
        payload = {
            "chat_id": self.chat_id,
            "text": text,
            "parse_mode": "Markdown"
        }
        try:
            with httpx.Client() as client:
                response = client.post(url, json=payload)
                response.raise_for_status()
                return response.json()
        except httpx.HTTPStatusError as e:
            # P2-2: Log error but don't necessarily crash the whole run
            logger.error(f"Telegram API error: {e.response.status_code} - {e.response.text}")
            return {"ok": False, "error": str(e)}
        except Exception as e:
            logger.error(f"Unexpected error sending Telegram message: {e}")
            return {"ok": False, "error": str(e)}

    def send_approval_request(self, project_id: str, pr_url: str, goal: str, has_partial_failure: bool = False) -> dict:
        """
        Sends a project completion summary with a PR link and approval request.
        """
        status_text = "⚠️ COMPLETED WITH PARTIAL FAILURES" if has_partial_failure else "✅ PROJECT COMPLETED"
        
        text = (
            f"*{status_text}*\n\n"
            f"*Goal:* {goal}\n\n"
            f"*Pull Request:* [View on GitHub]({pr_url})\n\n"
            f"Please reply with *approve* to merge or *reject* to close this PR."
        )
        return self.send_message(text)
