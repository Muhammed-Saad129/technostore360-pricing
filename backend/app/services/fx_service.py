from datetime import datetime, timezone
from typing import Dict
import logging
import httpx

from app.config import settings

logger = logging.getLogger(__name__)

# Fallback FX rates (1 USD = X local currency) used if offline or rate-limited
FALLBACK_FX_RATES: Dict[str, float] = {
    "USD": 1.0,
    "INR": 84.50,
    "AED": 3.6725,
    "GBP": 0.7850,
    "EUR": 0.9450,
    "SAR": 3.7500,
    "SGD": 1.3400,
}


class FXService:
    """Fetches and caches live exchange rates with USD as the base currency."""

    def __init__(self) -> None:
        self._rates: Dict[str, float] = dict(FALLBACK_FX_RATES)
        self._last_updated: datetime | None = None

    async def refresh_rates(self) -> Dict[str, float]:
        """Fetch live FX rates from configured FX API."""
        try:
            headers = {}
            if settings.fx_api_key:
                headers["Authorization"] = f"Bearer {settings.fx_api_key}"

            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(settings.fx_api_url, headers=headers)
                resp.raise_for_status()
                payload = resp.json()

            rates = payload.get("rates") or payload.get("conversion_rates") or {}
            if rates:
                self._rates.update({k.upper(): float(v) for k, v in rates.items()})
                self._rates["USD"] = 1.0
                self._last_updated = datetime.now(timezone.utc)
                logger.info("Refreshed %d live FX rates.", len(self._rates))
        except Exception as exc:
            logger.warning("FX API fetch failed (%s); using cached/fallback rates.", exc)

        return self._rates

    def get_rate(self, currency_code: str) -> float:
        """Return 1 USD = X currency_code."""
        code = currency_code.upper()
        return self._rates.get(code, 1.0)

    def to_usd(self, amount_local: float, currency_code: str) -> float:
        """Convert a local currency amount to USD."""
        rate = self.get_rate(currency_code)
        if rate <= 0:
            raise ValueError(f"Invalid FX rate {rate} for {currency_code}")
        return round(amount_local / rate, 4)

    def from_usd(self, amount_usd: float, currency_code: str) -> float:
        """Convert a USD amount to local currency."""
        rate = self.get_rate(currency_code)
        return round(amount_usd * rate, 2)

    @property
    def last_updated(self) -> datetime | None:
        return self._last_updated


fx_service = FXService()
