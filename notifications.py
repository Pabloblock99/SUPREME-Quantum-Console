"""
Notification system for Quantum Cryptocurrency Console
Supports multiple notification channels: Email, Slack, Discord, Telegram, Webhooks
"""
import asyncio
import json
import smtplib
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from enum import Enum
from typing import Any, Dict, List, Optional, Callable
import aiohttp


class NotificationLevel(Enum):
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class Notification:
    """Represents a notification message"""
    title: str
    message: str
    level: NotificationLevel = NotificationLevel.INFO
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "message": self.message,
            "level": self.level.value,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata
        }


class NotificationChannel(ABC):
    """Abstract base class for notification channels"""
    
    def __init__(self, name: str, min_level: NotificationLevel = NotificationLevel.INFO):
        self.name = name
        self.min_level = min_level
        self._callbacks: List[Callable] = []
    
    @abstractmethod
    async def send(self, notification: Notification) -> bool:
        """Send notification through this channel"""
        pass
    
    def should_send(self, notification: Notification) -> bool:
        """Check if notification should be sent based on level"""
        levels = [
            NotificationLevel.DEBUG,
            NotificationLevel.INFO,
            NotificationLevel.WARNING,
            NotificationLevel.ERROR,
            NotificationLevel.CRITICAL
        ]
        return levels.index(notification.level) >= levels.index(self.min_level)
    
    def add_callback(self, callback: Callable):
        """Add callback to be called after send"""
        self._callbacks.append(callback)
    
    async def _notify_callbacks(self, notification: Notification, success: bool):
        """Notify all registered callbacks"""
        for callback in self._callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(notification, success)
                else:
                    callback(notification, success)
            except Exception:
                pass


class ConsoleChannel(NotificationChannel):
    """Console output notification channel"""
    
    def __init__(self, min_level: NotificationLevel = NotificationLevel.INFO):
        super().__init__("console", min_level)
    
    async def send(self, notification: Notification) -> bool:
        if not self.should_send(notification):
            return False
        
        level_colors = {
            NotificationLevel.DEBUG: "\033[36m",     # Cyan
            NotificationLevel.INFO: "\033[32m",      # Green
            NotificationLevel.WARNING: "\033[33m",   # Yellow
            NotificationLevel.ERROR: "\033[31m",     # Red
            NotificationLevel.CRITICAL: "\033[35m",  # Magenta
        }
        reset = "\033[0m"
        
        color = level_colors.get(notification.level, "")
        timestamp = notification.timestamp.strftime("%Y-%m-%d %H:%M:%S")
        
        print(f"{color}[{timestamp}] [{notification.level.value.upper()}] {notification.title}{reset}")
        print(f"  {notification.message}")
        
        await self._notify_callbacks(notification, True)
        return True


class SlackChannel(NotificationChannel):
    """Slack notification channel"""
    
    def __init__(
        self,
        webhook_url: str,
        channel: str = None,
        min_level: NotificationLevel = NotificationLevel.WARNING
    ):
        super().__init__("slack", min_level)
        self.webhook_url = webhook_url
        self.channel = channel
    
    async def send(self, notification: Notification) -> bool:
        if not self.should_send(notification):
            return False
        
        level_colors = {
            NotificationLevel.DEBUG: "#36a64f",
            NotificationLevel.INFO: "#439fe0",
            NotificationLevel.WARNING: "#daa038",
            NotificationLevel.ERROR: "#d00000",
            NotificationLevel.CRITICAL: "#7b0000"
        }
        
        payload = {
            "attachments": [{
                "color": level_colors.get(notification.level, "#808080"),
                "title": notification.title,
                "text": notification.message,
                "footer": f"Quantum Crypto Console • {notification.level.value.upper()}",
                "ts": int(notification.timestamp.timestamp())
            }]
        }
        
        if self.channel:
            payload["channel"] = self.channel
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.webhook_url,
                    json=payload,
                    headers={"Content-Type": "application/json"}
                ) as response:
                    success = response.status == 200
                    await self._notify_callbacks(notification, success)
                    return success
        except Exception as e:
            print(f"Slack notification failed: {e}")
            return False


class DiscordChannel(NotificationChannel):
    """Discord notification channel"""
    
    def __init__(
        self,
        webhook_url: str,
        min_level: NotificationLevel = NotificationLevel.WARNING
    ):
        super().__init__("discord", min_level)
        self.webhook_url = webhook_url
    
    async def send(self, notification: Notification) -> bool:
        if not self.should_send(notification):
            return False
        
        level_colors = {
            NotificationLevel.DEBUG: 7506398,      # Green
            NotificationLevel.INFO: 4437377,       # Blue
            NotificationLevel.WARNING: 14329112,   # Yellow
            NotificationLevel.ERROR: 13107200,     # Red
            NotificationLevel.CRITICAL: 8085356    # Dark Red
        }
        
        payload = {
            "embeds": [{
                "title": notification.title,
                "description": notification.message,
                "color": level_colors.get(notification.level, 808080),
                "footer": {
                    "text": f"Quantum Crypto Console • {notification.level.value.upper()}"
                },
                "timestamp": notification.timestamp.isoformat()
            }]
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.webhook_url,
                    json=payload,
                    headers={"Content-Type": "application/json"}
                ) as response:
                    success = response.status in [200, 204]
                    await self._notify_callbacks(notification, success)
                    return success
        except Exception as e:
            print(f"Discord notification failed: {e}")
            return False


class TelegramChannel(NotificationChannel):
    """Telegram notification channel"""
    
    def __init__(
        self,
        bot_token: str,
        chat_id: str,
        min_level: NotificationLevel = NotificationLevel.WARNING
    ):
        super().__init__("telegram", min_level)
        self.bot_token = bot_token
        self.chat_id = chat_id
    
    async def send(self, notification: Notification) -> bool:
        if not self.should_send(notification):
            return False
        
        level_emojis = {
            NotificationLevel.DEBUG: "🔍",
            NotificationLevel.INFO: "ℹ️",
            NotificationLevel.WARNING: "⚠️",
            NotificationLevel.ERROR: "❌",
            NotificationLevel.CRITICAL: "🚨"
        }
        
        emoji = level_emojis.get(notification.level, "📢")
        text = f"{emoji} *{notification.title}*\n\n{notification.message}"
        
        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        payload = {
            "chat_id": self.chat_id,
            "text": text,
            "parse_mode": "Markdown"
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload) as response:
                    success = response.status == 200
                    await self._notify_callbacks(notification, success)
                    return success
        except Exception as e:
            print(f"Telegram notification failed: {e}")
            return False


class EmailChannel(NotificationChannel):
    """Email notification channel"""
    
    def __init__(
        self,
        smtp_host: str,
        smtp_port: int,
        smtp_user: str,
        smtp_password: str,
        from_address: str,
        to_addresses: List[str],
        min_level: NotificationLevel = NotificationLevel.ERROR
    ):
        super().__init__("email", min_level)
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.smtp_user = smtp_user
        self.smtp_password = smtp_password
        self.from_address = from_address
        self.to_addresses = to_addresses
    
    async def send(self, notification: Notification) -> bool:
        if not self.should_send(notification):
            return False
        
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"[{notification.level.value.upper()}] {notification.title}"
        msg["From"] = self.from_address
        msg["To"] = ", ".join(self.to_addresses)
        
        # Plain text version
        text = f"""
{notification.title}
{'=' * len(notification.title)}

Level: {notification.level.value.upper()}
Time: {notification.timestamp.strftime('%Y-%m-%d %H:%M:%S')}

Message:
{notification.message}

---
Quantum Cryptocurrency Console
"""
        
        # HTML version
        html = f"""
<html>
<body style="font-family: Arial, sans-serif;">
    <h2 style="color: #333;">{notification.title}</h2>
    <p><strong>Level:</strong> {notification.level.value.upper()}</p>
    <p><strong>Time:</strong> {notification.timestamp.strftime('%Y-%m-%d %H:%M:%S')}</p>
    <hr>
    <p>{notification.message}</p>
    <hr>
    <p style="color: #666; font-size: 12px;">Quantum Cryptocurrency Console</p>
</body>
</html>
"""
        
        msg.attach(MIMEText(text, "plain"))
        msg.attach(MIMEText(html, "html"))
        
        try:
            # Run in executor to avoid blocking
            loop = asyncio.get_event_loop()
            
            def send_email():
                with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                    server.starttls()
                    server.login(self.smtp_user, self.smtp_password)
                    server.sendmail(
                        self.from_address,
                        self.to_addresses,
                        msg.as_string()
                    )
            
            await loop.run_in_executor(None, send_email)
            await self._notify_callbacks(notification, True)
            return True
            
        except Exception as e:
            print(f"Email notification failed: {e}")
            return False


class WebhookChannel(NotificationChannel):
    """Generic webhook notification channel"""
    
    def __init__(
        self,
        url: str,
        headers: Dict[str, str] = None,
        min_level: NotificationLevel = NotificationLevel.INFO
    ):
        super().__init__("webhook", min_level)
        self.url = url
        self.headers = headers or {}
    
    async def send(self, notification: Notification) -> bool:
        if not self.should_send(notification):
            return False
        
        payload = notification.to_dict()
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.url,
                    json=payload,
                    headers={**self.headers, "Content-Type": "application/json"}
                ) as response:
                    success = response.status in [200, 201, 204]
                    await self._notify_callbacks(notification, success)
                    return success
        except Exception as e:
            print(f"Webhook notification failed: {e}")
            return False


class NotificationManager:
    """Manages multiple notification channels"""
    
    def __init__(self):
        self.channels: List[NotificationChannel] = []
        self._history: List[Notification] = []
        self._max_history = 1000
    
    def add_channel(self, channel: NotificationChannel):
        """Add a notification channel"""
        self.channels.append(channel)
    
    def remove_channel(self, name: str):
        """Remove a channel by name"""
        self.channels = [c for c in self.channels if c.name != name]
    
    async def notify(
        self,
        title: str,
        message: str,
        level: NotificationLevel = NotificationLevel.INFO,
        **metadata
    ) -> Dict[str, bool]:
        """Send notification to all channels"""
        notification = Notification(
            title=title,
            message=message,
            level=level,
            metadata=metadata
        )
        
        # Store in history
        self._history.append(notification)
        if len(self._history) > self._max_history:
            self._history = self._history[-self._max_history:]
        
        # Send to all channels
        results = {}
        tasks = []
        
        for channel in self.channels:
            tasks.append(self._send_to_channel(channel, notification))
        
        if tasks:
            channel_results = await asyncio.gather(*tasks, return_exceptions=True)
            for channel, result in zip(self.channels, channel_results):
                results[channel.name] = result if isinstance(result, bool) else False
        
        return results
    
    async def _send_to_channel(
        self,
        channel: NotificationChannel,
        notification: Notification
    ) -> bool:
        """Send to a single channel with error handling"""
        try:
            return await channel.send(notification)
        except Exception as e:
            print(f"Error sending to {channel.name}: {e}")
            return False
    
    # Convenience methods
    async def info(self, title: str, message: str, **metadata):
        return await self.notify(title, message, NotificationLevel.INFO, **metadata)
    
    async def warning(self, title: str, message: str, **metadata):
        return await self.notify(title, message, NotificationLevel.WARNING, **metadata)
    
    async def error(self, title: str, message: str, **metadata):
        return await self.notify(title, message, NotificationLevel.ERROR, **metadata)
    
    async def critical(self, title: str, message: str, **metadata):
        return await self.notify(title, message, NotificationLevel.CRITICAL, **metadata)
    
    def get_history(self, limit: int = 100) -> List[Notification]:
        """Get notification history"""
        return self._history[-limit:]
    
    def clear_history(self):
        """Clear notification history"""
        self._history.clear()


# Global notification manager
_notification_manager: Optional[NotificationManager] = None


def get_notification_manager() -> NotificationManager:
    """Get or create the global notification manager"""
    global _notification_manager
    if _notification_manager is None:
        _notification_manager = NotificationManager()
        # Add console channel by default
        _notification_manager.add_channel(ConsoleChannel())
    return _notification_manager


def setup_notifications(
    slack_webhook: str = None,
    discord_webhook: str = None,
    telegram_token: str = None,
    telegram_chat_id: str = None,
    email_config: Dict = None,
    webhook_url: str = None,
    min_level: NotificationLevel = NotificationLevel.WARNING
) -> NotificationManager:
    """Setup notification channels from configuration"""
    manager = get_notification_manager()
    
    if slack_webhook:
        manager.add_channel(SlackChannel(
            webhook_url=slack_webhook,
            min_level=min_level
        ))
    
    if discord_webhook:
        manager.add_channel(DiscordChannel(
            webhook_url=discord_webhook,
            min_level=min_level
        ))
    
    if telegram_token and telegram_chat_id:
        manager.add_channel(TelegramChannel(
            bot_token=telegram_token,
            chat_id=telegram_chat_id,
            min_level=min_level
        ))
    
    if email_config:
        manager.add_channel(EmailChannel(
            smtp_host=email_config.get("host"),
            smtp_port=email_config.get("port", 587),
            smtp_user=email_config.get("user"),
            smtp_password=email_config.get("password"),
            from_address=email_config.get("from"),
            to_addresses=email_config.get("to", []),
            min_level=min_level
        ))
    
    if webhook_url:
        manager.add_channel(WebhookChannel(
            url=webhook_url,
            min_level=min_level
        ))
    
    return manager