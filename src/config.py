from dataclasses import dataclass
import os
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    iol_username: str
    iol_password: str
    iol_country: str
    dashboard_output_path: str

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
            dashboard_output_path=os.getenv(
                "DASHBOARD_OUTPUT_PATH",
                "dashboard/public/data/portfolio_dashboard.json",
            ).strip(),
        )