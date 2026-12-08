from dataclasses import dataclass
from statistics import mean
from typing import List, Literal, Optional

from app.config import RegionConfig
from app.services.fx_service import FXService

PriceStatus = Literal["Overpriced", "Competitive", "Underpriced"]


@dataclass
class CompetitorQuote:
    source_name: str
    source_type: str  # 'official_vendor' | 'competitor'
    url: str
    normalized_local_price: float
    normalized_usd_price: float


@dataclass
class PriceRecommendation:
    product_sku: str
    region_code: str
    currency: str
    technostore_local: float
    technostore_usd: float
    lowest_competitor_local: Optional[float]
    market_avg_local: Optional[float]
    suggested_best_price_local: float
    suggested_best_price_usd: float
    price_gap_pct: float
    status: PriceStatus
    margin_at_suggested_pct: float
    rationale: str


def calculate_best_price(
    product_sku: str,
    technostore_local: float,
    wholesale_cost_local: float,
    competitors: List[CompetitorQuote],
    region: RegionConfig,
    fx: FXService,
) -> PriceRecommendation:
    """
    Region-aware Smart Price Suggestion Engine.
    Compares TechnoStore360's normalized local price strictly against competitors
    in the same region, enforces a minimum gross margin floor, and outputs
    a recommended Best Price + status flag.
    """
    rule = region.pricing_rule
    technostore_usd = fx.to_usd(technostore_local, region.currency)

    # Margin floor: cost / (1 - min_margin_pct)
    # Example: cost=80, min_margin=0.20 -> floor=100 (so (100-80)/100 = 20% margin)
    margin_floor_local = round(
        wholesale_cost_local / max(1.0 - rule.min_margin_pct, 0.01), 2
    )

    if not competitors:
        suggested_local = max(technostore_local, margin_floor_local)
        return PriceRecommendation(
            product_sku=product_sku,
            region_code=region.code,
            currency=region.currency,
            technostore_local=round(technostore_local, 2),
            technostore_usd=round(technostore_usd, 2),
            lowest_competitor_local=None,
            market_avg_local=None,
            suggested_best_price_local=round(suggested_local, 2),
            suggested_best_price_usd=round(fx.to_usd(suggested_local, region.currency), 2),
            price_gap_pct=0.0,
            status="Competitive",
            margin_at_suggested_pct=round(
                (suggested_local - wholesale_cost_local) / max(suggested_local, 0.01) * 100, 2
            ),
            rationale="No regional competitor quotes available; maintaining current price above margin floor.",
        )

    comp_prices = [c.normalized_local_price for c in competitors]
    lowest_comp = min(comp_prices)
    market_avg = round(mean(comp_prices), 2)

    # Price gap vs regional market average (+ means TechnoStore is more expensive)
    price_gap_pct = round(((technostore_local - market_avg) / market_avg) * 100, 2)

    # Status classification using configurable competitive band
    band = rule.competitive_band_pct * 100
    if price_gap_pct > band:
        status: PriceStatus = "Overpriced"
    elif price_gap_pct < -band:
        status = "Underpriced"
    else:
        status = "Competitive"

    # Strategy calculation
    if rule.strategy == "match_market_avg":
        target_price = market_avg * (1.0 - rule.undercut_pct)
        strategy_desc = f"undercut regional market avg by {rule.undercut_pct*100:.1f}%"
    else:
        # Default: undercut_lowest
        target_price = lowest_comp * (1.0 - rule.undercut_pct)
        strategy_desc = f"undercut lowest regional competitor ({lowest_comp:.2f}) by {rule.undercut_pct*100:.1f}%"

    # Enforce profit margin floor
    if target_price < margin_floor_local:
        suggested_local = margin_floor_local
        rationale = (
            f"Target ({target_price:.2f}) breached {rule.min_margin_pct*100:.0f}% margin floor; "
            f"clamped to floor {margin_floor_local:.2f} {region.currency}."
        )
    else:
        suggested_local = round(target_price, 2)
        rationale = (
            f"Recommended to {strategy_desc} while preserving "
            f"above {rule.min_margin_pct*100:.0f}% margin floor."
        )

    margin_pct = round(
        ((suggested_local - wholesale_cost_local) / max(suggested_local, 0.01)) * 100, 2
    )

    return PriceRecommendation(
        product_sku=product_sku,
        region_code=region.code,
        currency=region.currency,
        technostore_local=round(technostore_local, 2),
        technostore_usd=round(technostore_usd, 2),
        lowest_competitor_local=round(lowest_comp, 2),
        market_avg_local=market_avg,
        suggested_best_price_local=suggested_local,
        suggested_best_price_usd=round(fx.to_usd(suggested_local, region.currency), 2),
        price_gap_pct=price_gap_pct,
        status=status,
        margin_at_suggested_pct=margin_pct,
        rationale=rationale,
    )
