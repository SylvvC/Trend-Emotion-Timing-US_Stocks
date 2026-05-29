"""
Telegram notifier — sends TET signals as Markdown messages.
"""

import logging
import httpx
from core.config import config

logger = logging.getLogger(__name__)


class TelegramNotifier:
    """Send Telegram messages via Bot API."""

    def __init__(
        self,
        token: str = None,
        chat_id: str = None,
    ):
        self.token = token or config.TELEGRAM_BOT_TOKEN
        self.chat_id = chat_id or config.TELEGRAM_CHAT_ID
        self.base_url = f"https://api.telegram.org/bot{self.token}"
        self.enabled = bool(self.token and self.chat_id)

    def send(self, text: str, parse_mode: str = "Markdown") -> bool:
        """Send a message. Returns True on success."""
        if not self.enabled:
            logger.debug("Telegram notifier disabled (no token/chat_id)")
            return False
        try:
            resp = httpx.post(
                f"{self.base_url}/sendMessage",
                json={"chat_id": self.chat_id, "text": text, "parse_mode": parse_mode},
                timeout=10,
            )
            resp.raise_for_status()
            return True
        except Exception as e:
            logger.warning(f"Telegram send failed: {e}")
            return False

    def send_image(self, image_bytes: bytes, caption: str = "") -> bool:
        """Send a PNG image."""
        if not self.enabled:
            return False
        try:
            resp = httpx.post(
                f"{self.base_url}/sendPhoto",
                data={"chat_id": self.chat_id, "caption": caption},
                files={"photo": ("chart.png", image_bytes, "image/png")},
                timeout=30,
            )
            resp.raise_for_status()
            return True
        except Exception as e:
            logger.warning(f"Telegram image send failed: {e}")
            return False
