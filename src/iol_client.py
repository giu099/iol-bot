# src/iol_client.py
from datetime import datetime, timedelta
import requests


class IOLReadOnlyClient:
    """Cliente estrictamente de solo lectura (GET) para InvertirOnline."""

    BASE_URL = "https://api.invertironline.com"

    def __init__(self, username: str, password: str):
        self.username = username
        self.password = password
        self._access_token: str | None = None
        self._refresh_token: str | None = None
        self._expires_at: datetime = datetime.min

    def _authenticate(self) -> None:
        url = f"{self.BASE_URL}/token"
        payload = {
            "username": self.username,
            "password": self.password,
            "grant_type": "password",
        }
        resp = requests.post(url, data=payload, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        self._access_token = data["access_token"]
        self._refresh_token = data.get("refresh_token")
        expires_in = int(data.get("expires_in", 900))
        self._expires_at = datetime.now() + timedelta(seconds=max(60, expires_in - 60))

    def _headers(self) -> dict[str, str]:
        if not self._access_token or datetime.now() >= self._expires_at:
            self._authenticate()
        return {"Authorization": f"Bearer {self._access_token}"}

    def get_portfolio(self, country: str = "argentina") -> dict:
        url = f"{self.BASE_URL}/api/v2/portafolio/{country}"
        resp = requests.get(url, headers=self._headers(), timeout=15)
        resp.raise_for_status()
        return resp.json()

    def get_quote(self, market: str, symbol: str) -> dict:
        url = f"{self.BASE_URL}/api/v2/{market}/Titulos/{symbol}/Cotizacion"
        resp = requests.get(url, headers=self._headers(), timeout=15)
        resp.raise_for_status()
        return resp.json()