from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.config import RegionConfig, load_regions_config
from app.database import SessionLocal, init_db
from app.models import (
    FXRateModel,
    PriceAlertModel,
    PriceHistoryModel,
    PriceRecommendationModel,
    ProductModel,
    RegionModel,
)
from app.scraper.technostore import TechnoStoreScraper
from app.scraper.vendors import GlobalResellerCompetitorScraper, OfficialVendorScraper
from app.services.fx_service import fx_service
from app.services.normalizer import normalize_price
from app.services.pricing_engine import CompetitorQuote, calculate_best_price


def _upsert_region(db: Session, region: RegionConfig) -> RegionModel:
    row = db.query(RegionModel).filter(RegionModel.code == region.code).first()
    if row is None:
        row = RegionModel(
            code=region.code,
            name=region.name,
            currency_code=region.currency,
            currency_symbol=region.currency_symbol,
            locale=region.locale,
            tax_name=region.tax_name,
            default_tax_rate=region.default_tax_rate,
            prices_include_tax=region.prices_include_tax,
        )
        db.add(row)
        db.flush()
    return row


def _upsert_product(
    db: Session, sku: str, name: str, plan_tier: str, vendor: str, category: str
) -> ProductModel:
    row = db.query(ProductModel).filter(ProductModel.sku == sku).first()
    if row is None:
        row = ProductModel(
            sku=sku,
            name=name,
            plan_tier=plan_tier,
            vendor=vendor,
            category=category,
        )
        db.add(row)
        db.flush()
    return row


async def run_region_pipeline(
    region_code: Optional[str] = None,
    live_scrape: bool = False,
) -> Dict[str, Any]:
    """
    End-to-end multi-region pipeline:
      1. Refresh live FX rates (USD base) and persist snapshot.
      2. Scrape TechnoStore360 + Official Vendors + Competitors for target region(s).
      3. Normalize billing cycles, local taxes, and currencies.
      4. Persist price history, Best Price recommendations, and alerts to DB.
    """
    init_db()
    rates = await fx_service.refresh_rates()
    regions_map = load_regions_config()

    target_regions: List[RegionConfig] = (
        [regions_map[region_code.upper()]]
        if region_code and region_code.upper() in regions_map
        else list(regions_map.values())
    )

    ts_scraper = TechnoStoreScraper()
    vendor_scraper = OfficialVendorScraper()
    comp_scraper = GlobalResellerCompetitorScraper()

    rows: List[Dict[str, Any]] = []
    alerts: List[Dict[str, Any]] = []
    now = datetime.now(timezone.utc)

    db = SessionLocal()
    try:
        # Persist FX rate snapshot for active region currencies
        for region in regions_map.values():
            db.add(
                FXRateModel(
                    base_currency="USD",
                    target_currency=region.currency,
                    rate=rates.get(region.currency, 1.0),
                    fetched_at=now,
                )
            )

        for region in target_regions:
            db_region = _upsert_region(db, region)
            ts_listings = await ts_scraper.scrape_region(region, live=live_scrape)
            vendor_listings = await vendor_scraper.scrape_region(region, live=live_scrape)
            comp_listings = await comp_scraper.scrape_region(region, live=live_scrape)

            # Group competitor quotes by SKU within the same region and store price history
            quotes_by_sku: Dict[str, List[CompetitorQuote]] = {}
            for item in vendor_listings + comp_listings:
                db_prod = _upsert_product(
                    db, item.product_sku, item.product_name, item.plan_tier, item.vendor, item.category
                )
                norm = normalize_price(
                    raw_price=item.raw_price,
                    raw_currency=item.raw_currency,
                    billing_cycle=item.billing_cycle,
                    includes_tax=item.includes_tax,
                    region=region,
                    fx=fx_service,
                )
                db.add(
                    PriceHistoryModel(
                        product_id=db_prod.id,
                        region_id=db_region.id,
                        source_name=item.source_name,
                        source_type=item.source_type,
                        source_url=item.source_url,
                        raw_price=item.raw_price,
                        raw_currency=item.raw_currency,
                        raw_billing_cycle=item.billing_cycle,
                        raw_includes_tax=item.includes_tax,
                        normalized_local_price=norm.normalized_local_price,
                        normalized_usd_price=norm.normalized_usd_price,
                        fx_rate_used=norm.fx_rate_used,
                        scraped_at=now,
                    )
                )
                quotes_by_sku.setdefault(item.product_sku, []).append(
                    CompetitorQuote(
                        source_name=item.source_name,
                        source_type=item.source_type,
                        url=item.source_url,
                        normalized_local_price=norm.normalized_local_price,
                        normalized_usd_price=norm.normalized_usd_price,
                    )
                )

            for ts_item in ts_listings:
                db_prod = _upsert_product(
                    db,
                    ts_item.product_sku,
                    ts_item.product_name,
                    ts_item.plan_tier,
                    ts_item.vendor,
                    ts_item.category,
                )
                ts_norm = normalize_price(
                    raw_price=ts_item.raw_price,
                    raw_currency=ts_item.raw_currency,
                    billing_cycle=ts_item.billing_cycle,
                    includes_tax=ts_item.includes_tax,
                    region=region,
                    fx=fx_service,
                )
                db.add(
                    PriceHistoryModel(
                        product_id=db_prod.id,
                        region_id=db_region.id,
                        source_name=ts_item.source_name,
                        source_type=ts_item.source_type,
                        source_url=ts_item.source_url,
                        raw_price=ts_item.raw_price,
                        raw_currency=ts_item.raw_currency,
                        raw_billing_cycle=ts_item.billing_cycle,
                        raw_includes_tax=ts_item.includes_tax,
                        normalized_local_price=ts_norm.normalized_local_price,
                        normalized_usd_price=ts_norm.normalized_usd_price,
                        fx_rate_used=ts_norm.fx_rate_used,
                        scraped_at=now,
                    )
                )

                cost_local = ts_scraper.get_wholesale_cost(ts_item.product_sku, region.code)
                comp_quotes = quotes_by_sku.get(ts_item.product_sku, [])

                rec = calculate_best_price(
                    product_sku=ts_item.product_sku,
                    technostore_local=ts_norm.normalized_local_price,
                    wholesale_cost_local=cost_local,
                    competitors=comp_quotes,
                    region=region,
                    fx=fx_service,
                )

                db.add(
                    PriceRecommendationModel(
                        product_id=db_prod.id,
                        region_id=db_region.id,
                        technostore_price_local=rec.technostore_local,
                        technostore_price_usd=rec.technostore_usd,
                        lowest_competitor_local=rec.lowest_competitor_local,
                        market_avg_local=rec.market_avg_local,
                        suggested_best_price_local=rec.suggested_best_price_local,
                        suggested_best_price_usd=rec.suggested_best_price_usd,
                        price_gap_pct=rec.price_gap_pct,
                        status=rec.status,
                        margin_at_suggested=rec.margin_at_suggested_pct,
                        rationale=rec.rationale,
                        calculated_at=now,
                    )
                )

                if rec.status == "Overpriced":
                    msg = (
                        f"{ts_item.product_name} in {region.code} is {rec.price_gap_pct:+.1f}% "
                        f"above market avg ({rec.market_avg_local} {region.currency})."
                    )
                    db.add(
                        PriceAlertModel(
                            product_id=db_prod.id,
                            region_id=db_region.id,
                            alert_type="OVERPRICED_THRESHOLD",
                            message=msg,
                            created_at=now,
                        )
                    )
                    alerts.append(
                        {
                            "sku": ts_item.product_sku,
                            "product_name": ts_item.product_name,
                            "region_code": region.code,
                            "type": "OVERPRICED_THRESHOLD",
                            "message": msg,
                        }
                    )

                rows.append(
                    {
                        "sku": ts_item.product_sku,
                        "product_name": ts_item.product_name,
                        "plan_tier": ts_item.plan_tier,
                        "vendor": ts_item.vendor,
                        "category": ts_item.category,
                        "region_code": region.code,
                        "region_name": region.name,
                        "currency": region.currency,
                        "currency_symbol": region.currency_symbol,
                        "fx_rate_to_usd": ts_norm.fx_rate_used,
                        "technostore_price_local": rec.technostore_local,
                        "technostore_price_usd": rec.technostore_usd,
                        "lowest_competitor_local": rec.lowest_competitor_local,
                        "market_avg_local": rec.market_avg_local,
                        "market_avg_usd": fx_service.to_usd(rec.market_avg_local, region.currency)
                        if rec.market_avg_local
                        else None,
                        "suggested_best_price_local": rec.suggested_best_price_local,
                        "suggested_best_price_usd": rec.suggested_best_price_usd,
                        "price_gap_pct": rec.price_gap_pct,
                        "status": rec.status,
                        "margin_at_suggested_pct": rec.margin_at_suggested_pct,
                        "rationale": rec.rationale,
                        "competitors": [
                            {
                                "source_name": c.source_name,
                                "source_type": c.source_type,
                                "url": c.url,
                                "price_local": c.normalized_local_price,
                                "price_usd": c.normalized_usd_price,
                            }
                            for c in comp_quotes
                        ],
                    }
                )

        db.commit()
    finally:
        db.close()

    return {
        "synced_at": now.isoformat(),
        "regions": [r.model_dump() for r in regions_map.values()],
        "items": rows,
        "alerts": alerts,
    }
