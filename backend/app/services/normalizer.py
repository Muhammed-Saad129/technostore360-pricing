from dataclasses import dataclass
from app.config import RegionConfig
from app.services.fx_service import FXService


@dataclass
class NormalizedPrice:
    raw_price: float
    raw_currency: str
    raw_billing_cycle: str
    raw_includes_tax: bool
    normalized_local_price: float  # Per-user, per-month, tax-exclusive in local currency
    normalized_usd_price: float    # Per-user, per-month, tax-exclusive in USD
    fx_rate_used: float


def normalize_price(
    raw_price: float,
    raw_currency: str,
    billing_cycle: str,
    includes_tax: bool,
    region: RegionConfig,
    fx: FXService,
) -> NormalizedPrice:
    """
    Standardize a scraped price to:
      1. Per-user, per-month billing cycle (annual / 12).
      2. Tax-exclusive basis (strip local GST/VAT if listed tax-inclusive).
      3. Both native regional currency and live FX-converted USD.
    """
    price = float(raw_price)

    # 1. Normalize billing cycle to monthly
    cycle = billing_cycle.strip().lower()
    if cycle in ("annual", "yearly", "year", "yr"):
        price = price / 12.0

    # 2. Normalize tax (strip tax if price is tax-inclusive)
    if includes_tax and region.default_tax_rate > 0:
        price = price / (1.0 + region.default_tax_rate)

    # 3. Convert to USD if raw_currency differs from region's currency, or from local -> USD
    # First ensure we have the local currency amount
    if raw_currency.upper() != region.currency.upper():
        # Convert raw_currency -> USD -> region.currency
        raw_usd = fx.to_usd(price, raw_currency)
        local_price = fx.from_usd(raw_usd, region.currency)
    else:
        local_price = price

    fx_rate = fx.get_rate(region.currency)
    usd_price = fx.to_usd(local_price, region.currency)

    return NormalizedPrice(
        raw_price=round(raw_price, 4),
        raw_currency=raw_currency.upper(),
        raw_billing_cycle=cycle,
        raw_includes_tax=includes_tax,
        normalized_local_price=round(local_price, 2),
        normalized_usd_price=round(usd_price, 2),
        fx_rate_used=fx_rate,
    )
