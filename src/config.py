# src/config.py
from dataclasses import dataclass
import os
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    iol_username: str
    iol_password: str
    iol_country: str
    webhook_alerts: str
    webhook_weekly: str
    webhook_monthly: str
    webhook_logs: str

    @classmethod
    def from_env(cls) -> "Settings":
        username = os.getenv("IOL_USERNAME", "").strip()
        password = os.getenv("IOL_PASSWORD", "").strip()

        if not username or not password:
            raise ValueError(
                "Faltan IOL_USERNAME o IOL_PASSWORD en el archivo .env o en las variables de entorno."
            )

        return cls(
            iol_username=username,
            iol_password=password,
            iol_country=os.getenv("IOL_COUNTRY", "argentina").strip().lower(),
            webhook_alerts=os.getenv("DISCORD_WEBHOOK_ALERTS", "").strip(),
            webhook_weekly=os.getenv("DISCORD_WEBHOOK_WEEKLY", "").strip(),
            webhook_monthly=os.getenv("DISCORD_WEBHOOK_MONTHLY", "").strip(),
            webhook_logs=os.getenv("DISCORD_WEBHOOK_LOGS", "").strip(),
        )