import csv
import io
from contextlib import asynccontextmanager
from typing import Any, Dict, Optional

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import get_region_list, load_regions_config
from app.database import get_db, init_db
from app.models import PriceHistoryModel, ProductModel, RegionModel
from app.scraper.runner import run_region_pipeline
from app.services.fx_service import fx_service

_DASHBOARD_CACHE: Optional[Dict[str, Any]] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="TechnoStore360 Multi-Region Price Intelligence API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.get("/api/regions")
async def list_regions():
    return {"regions": [r.model_dump() for r in get_region_list()]}


@app.get("/api/dashboard")
async def get_dashboard(region: Optional[str] = Query(default=None)):
    global _DASHBOARD_CACHE
    if _DASHBOARD_CACHE is None:
        _DASHBOARD_CACHE = await run_region_pipeline(region_code=None, live_scrape=True)

    items = _DASHBOARD_CACHE["items"]
    alerts = _DASHBOARD_CACHE["alerts"]
    if region and region.upper() != "ALL":
        code = region.upper()
        items = [i for i in items if i["region_code"] == code]
        alerts = [a for a in alerts if a["region_code"] == code]

    overpriced_count = sum(1 for i in items if i["status"] == "Overpriced")
    avg_gap = (
        round(sum(i["price_gap_pct"] for i in items) / len(items), 2) if items else 0.0
    )

    return {
        "synced_at": _DASHBOARD_CACHE["synced_at"],
        "regions": _DASHBOARD_CACHE["regions"],
        "kpis": {
            "total_tracked": len(items),
            "overpriced_count": overpriced_count,
            "avg_price_gap_pct": avg_gap,
        },
        "items": items,
        "alerts": alerts,
    }


@app.get("/api/history")
async def get_price_history(
    sku: str = Query(...),
    region: str = Query(default="US"),
    db: Session = Depends(get_db),
):
    """Return historical price snapshots for a product in a given region."""
    rows = (
        db.query(PriceHistoryModel)
        .join(ProductModel, PriceHistoryModel.product_id == ProductModel.id)
        .join(RegionModel, PriceHistoryModel.region_id == RegionModel.id)
        .filter(ProductModel.sku == sku, RegionModel.code == region.upper())
        .order_by(PriceHistoryModel.scraped_at.asc())
        .limit(100)
        .all()
    )
    return {
        "sku": sku,
        "region": region.upper(),
        "points": [
            {
                "source_name": r.source_name,
                "source_type": r.source_type,
                "price_local": r.normalized_local_price,
                "price_usd": r.normalized_usd_price,
                "scraped_at": r.scraped_at.isoformat(),
            }
            for r in rows
        ],
    }


@app.post("/api/refresh")
async def trigger_refresh(
    region: Optional[str] = Query(default=None),
    live: bool = Query(default=True),
):
    """Trigger manual refresh for a specific region or ALL regions."""
    global _DASHBOARD_CACHE
    if region and region.upper() != "ALL" and _DASHBOARD_CACHE is not None:
        partial = await run_region_pipeline(region_code=region, live_scrape=live)
        code = region.upper()
        remaining_items = [i for i in _DASHBOARD_CACHE["items"] if i["region_code"] != code]
        remaining_alerts = [a for a in _DASHBOARD_CACHE["alerts"] if a["region_code"] != code]
        _DASHBOARD_CACHE = {
            "synced_at": partial["synced_at"],
            "regions": partial["regions"],
            "items": remaining_items + partial["items"],
            "alerts": remaining_alerts + partial["alerts"],
        }
    else:
        _DASHBOARD_CACHE = await run_region_pipeline(region_code=None, live_scrape=live)

    return {"status": "refreshed", "synced_at": _DASHBOARD_CACHE["synced_at"]}


class ApplyPriceRequest(BaseModel):
    sku: str
    region_code: str
    new_price_local: float


@app.post("/api/apply-price")
async def apply_price(payload: ApplyPriceRequest):
    """Apply a suggested (or custom) price to TechnoStore360's active listing."""
    global _DASHBOARD_CACHE
    if _DASHBOARD_CACHE is None:
        _DASHBOARD_CACHE = await run_region_pipeline(region_code=None, live_scrape=True)

    regions_map = load_regions_config()
    region_cfg = regions_map.get(payload.region_code.upper())
    if not region_cfg:
        raise HTTPException(status_code=404, detail="Region not found")

    updated_item = None
    for item in _DASHBOARD_CACHE["items"]:
        if item["sku"] == payload.sku and item["region_code"] == payload.region_code.upper():
            new_local = round(payload.new_price_local, 2)
            new_usd = fx_service.to_usd(new_local, region_cfg.currency)
            item["technostore_price_local"] = new_local
            item["technostore_price_usd"] = round(new_usd, 2)

            market_avg = item.get("market_avg_local")
            if market_avg and market_avg > 0:
                gap = round(((new_local - market_avg) / market_avg) * 100, 2)
                item["price_gap_pct"] = gap
                band = region_cfg.pricing_rule.competitive_band_pct * 100
                if gap > band:
                    item["status"] = "Overpriced"
                elif gap < -band:
                    item["status"] = "Underpriced"
                else:
                    item["status"] = "Competitive"
            updated_item = item
            break

    if updated_item is None:
        raise HTTPException(status_code=404, detail="Product listing not found for region")

    return {"status": "applied", "item": updated_item}


@app.get("/api/export.csv")
async def export_csv(region: Optional[str] = Query(default=None)):
    """Export regional or global pricing recommendations to CSV."""
    data = await get_dashboard(region=region)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "SKU",
            "Product",
            "Plan",
            "Region",
            "Currency",
            "TechnoStore Price (Local)",
            "TechnoStore Price (USD)",
            "Market Avg (Local)",
            "Suggested Best Price (Local)",
            "Suggested Best Price (USD)",
            "Price Gap (%)",
            "Status",
            "Margin at Suggested (%)",
        ]
    )
    for row in data["items"]:
        writer.writerow(
            [
                row["sku"],
                row["product_name"],
                row["plan_tier"],
                row["region_code"],
                row["currency"],
                row["technostore_price_local"],
                row["technostore_price_usd"],
                row["market_avg_local"],
                row["suggested_best_price_local"],
                row["suggested_best_price_usd"],
                row["price_gap_pct"],
                row["status"],
                row["margin_at_suggested_pct"],
            ]
        )

    output.seek(0)
    filename = f"technostore360_pricing_{(region or 'all').lower()}.csv"
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
