"""
Telegram Notifications

Sends notifications to a Telegram chat via the Bot API. Configured through the
[Telegram] section of wg-dashboard.ini (enabled, bot_token, chat_id).
"""
import requests
from flask import current_app


class Telegram:
    def __init__(self, DashboardConfig):
        self.DashboardConfig = DashboardConfig

    def isEnabled(self) -> bool:
        try:
            return bool(self.DashboardConfig.GetConfig("Telegram", "enabled")[1])
        except Exception:
            return False

    def _token(self) -> str:
        return str(self.DashboardConfig.GetConfig("Telegram", "bot_token")[1] or "")

    def _chatId(self) -> str:
        return str(self.DashboardConfig.GetConfig("Telegram", "chat_id")[1] or "")

    def send(self, message: str) -> bool:
        """Send a plain-text message. Returns True on success."""
        token = self._token()
        chat_id = self._chatId()
        if not token or not chat_id:
            return False
        try:
            url = f"https://api.telegram.org/bot{token}/sendMessage"
            r = requests.post(
                url,
                json={"chat_id": chat_id, "text": message, "disable_web_page_preview": True},
                timeout=10,
            )
            return r.status_code == 200
        except Exception:
            return False

    def notify(self, event: str, **fields) -> bool:
        """Send a structured notification. Silently no-ops when disabled."""
        if not self.isEnabled():
            return False
        lines = [f"\U0001F514 WireguardServer \u2014 {event}"]
        for key, value in fields.items():
            if value not in (None, ""):
                lines.append(f"\u2022 {key}: {value}")
        return self.send("\n".join(lines))
