import asyncio
import logging
import re
from typing import Any, Dict, List

from app.config import RegionConfig
from app.scraper.base import BaseGeoScraper, ScrapedListing

logger = logging.getLogger(__name__)

TECHNOSTORE_REGION_PARAM = {
    "US": "US",
    "IN": "INDIA",
    "AE": "UAE",
    "GB": "UK",
}

TECHNOSTORE_CATALOG: List[Dict[str, Any]] = [
    {
        "sku": "MS-M365-BUS-BASIC",
        "product_name": "Microsoft 365 Business Basic",
        "plan_tier": "Business Basic",
        "vendor": "Microsoft",
        "category": "Productivity",
        "slug": "microsoft-365-business-basic-cfq7ttc0lh18-0001",
        "plan_param": "",
        "wholesale_cost_by_region": {"US": 4.80, "IN": 125.0, "AE": 18.00, "GB": 3.80},
        "fallback_price_by_region": {"US": 7.00, "IN": 170.0, "AE": 25.71, "GB": 5.37},
    },
    {
        "sku": "MS-M365-BUS-STD",
        "product_name": "Microsoft 365 Business Standard",
        "plan_tier": "Business Standard",
        "vendor": "Microsoft",
        "category": "Productivity",
        "slug": "microsoft-365-business-standard-cfq7ttc0ldpb-0001",
        "plan_param": "",
        "wholesale_cost_by_region": {"US": 10.20, "IN": 740.0, "AE": 38.00, "GB": 8.40},
        "fallback_price_by_region": {"US": 14.00, "IN": 860.0, "AE": 51.42, "GB": 10.74},
    },
    {
        "sku": "MS-M365-BUS-PREM",
        "product_name": "Microsoft 365 Business Premium",
        "plan_tier": "Business Premium",
        "vendor": "Microsoft",
        "category": "Productivity",
        "slug": "microsoft-365-business-premium-cfq7ttc0lchc-0002",
        "plan_param": "",
        "wholesale_cost_by_region": {"US": 17.50, "IN": 1450.0, "AE": 62.00, "GB": 13.50},
        "fallback_price_by_region": {"US": 22.00, "IN": 1830.0, "AE": 80.80, "GB": 16.88},
    },
    {
        "sku": "GOOG-WS-STARTER",
        "product_name": "Google Workspace Business Starter",
        "plan_tier": "Business Starter",
        "vendor": "Google",
        "category": "Productivity",
        "slug": "google-workspace-starter",
        "plan_param": "",
        "wholesale_cost_by_region": {"US": 4.90, "IN": 195.0, "AE": 18.00, "GB": 3.80},
        "fallback_price_by_region": {"US": 7.00, "IN": 270.0, "AE": 25.71, "GB": 5.37},
    },
    {
        "sku": "GOOG-WS-BUS-STD",
        "product_name": "Google Workspace Business Standard",
        "plan_tier": "Business Standard",
        "vendor": "Google",
        "category": "Productivity",
        "slug": "google-workspace-business",
        "plan_param": "",
        "wholesale_cost_by_region": {"US": 9.80, "IN": 580.0, "AE": 36.00, "GB": 8.20},
        "fallback_price_by_region": {"US": 14.00, "IN": 1080.0, "AE": 51.42, "GB": 10.74},
    },
    {
        "sku": "GOOG-WS-ENT",
        "product_name": "Google Workspace Enterprise",
        "plan_tier": "Enterprise",
        "vendor": "Google",
        "category": "Productivity",
        "slug": "google-workspace-enterprise",
        "plan_param": "",
        "wholesale_cost_by_region": {"US": 8.50, "IN": 620.0, "AE": 30.00, "GB": 6.50},
        "fallback_price_by_region": {"US": 11.00, "IN": 830.0, "AE": 40.40, "GB": 8.44},
    },
    {
        "sku": "MS-EXCH-P1",
        "product_name": "Microsoft Exchange Online Plan 1",
        "plan_tier": "Plan 1",
        "vendor": "Microsoft",
        "category": "Email & Collaboration",
        "slug": "exchange-online-plan-1-cfq7ttc0lh16-0001",
        "plan_param": "",
        "wholesale_cost_by_region": {"US": 3.10, "IN": 230.0, "AE": 11.00, "GB": 2.40},
        "fallback_price_by_region": {"US": 4.00, "IN": 301.5, "AE": 14.69, "GB": 3.07},
    },
    {
        "sku": "MS-TEAMS-ESS",
        "product_name": "Microsoft Teams Essentials",
        "plan_tier": "Essentials",
        "vendor": "Microsoft",
        "category": "Email & Collaboration",
        "slug": "microsoft-teams-essentials-cfq7ttc0jn4r-0002",
        "plan_param": "",
        "wholesale_cost_by_region": {"US": 3.10, "IN": 80.0, "AE": 11.00, "GB": 2.40},
        "fallback_price_by_region": {"US": 4.00, "IN": 103.5, "AE": 14.69, "GB": 3.07},
    },
    {
        "sku": "ZOHO-ONE-ALL",
        "product_name": "Zoho One (All Employee)",
        "plan_tier": "All Employee",
        "vendor": "Zoho",
        "category": "CRM & ERP",
        "slug": "zoho-one",
        "plan_param": "all-employee",
        "wholesale_cost_by_region": {"US": 30.00, "IN": 1350.0, "AE": 110.0, "GB": 24.00},
        "fallback_price_by_region": {"US": 37.00, "IN": 1800.0, "AE": 135.0, "GB": 30.00},
    },
]


class TechnoStoreScraper(BaseGeoScraper):
    """Scrapes TechnoStore360 regional product catalog."""

    BASE_URL = "https://technostore360.com"

    def _build_product_url(self, item: Dict, region: RegionConfig) -> str:
        region_param = TECHNOSTORE_REGION_PARAM.get(region.code, region.code)
        extra = f"plan={item['plan_param']}&cycle=yearly&" if item.get("plan_param") else ""
        return (
            f"{self.BASE_URL}/products/{item['slug']}"
            f"?{extra}region={region_param}&currency={region.currency}"
        )

    async def _scrape_item(self, item: Dict, region: RegionConfig, live: bool) -> ScrapedListing:
        url = self._build_product_url(item, region)
        raw_price: float | None = None

        if live:
            try:
                html = await self.fetch_html_static(url, region)
                jsonld_match = re.search(r'"price"\s*:\s*"([0-9]+(?:\.[0-9]+)?)"', html)
                if jsonld_match:
                    raw_price = float(jsonld_match.group(1))
                else:
                    doc = self.soup(html)
                    price_el = doc.select_one(
                        ".product-price, [data-testid='product-price'], h1 + div, .text-3xl, .text-2xl"
                    )
                    if price_el:
                        parsed = self.parse_price_number(price_el.get_text())
                        if parsed > 0:
                            raw_price = parsed
            except Exception as exc:
                logger.info(
                    "Live scrape unavailable for %s (%s): %s; using catalog baseline.",
                    item["sku"], region.code, exc,
                )

        if raw_price is None or raw_price <= 0:
            fallback_prices: Dict[str, float] = item["fallback_price_by_region"]
            final_price: float = float(fallback_prices.get(region.code, 15.0))
        else:
            final_price = float(raw_price)

        return ScrapedListing(
            product_sku=item["sku"],
            product_name=item["product_name"],
            plan_tier=item["plan_tier"],
            vendor=item["vendor"],
            category=item["category"],
            region_code=region.code,
            source_name="TechnoStore360",
            source_type="technostore",
            source_url=url,
            raw_price=final_price,
            raw_currency=region.currency,
            billing_cycle="monthly",
            includes_tax=region.prices_include_tax,
        )

    async def scrape_region(self, region: RegionConfig, live: bool = False) -> List[ScrapedListing]:
        return list(
            await asyncio.gather(
                *[self._scrape_item(item, region, live) for item in TECHNOSTORE_CATALOG]
            )
        )

    @staticmethod
    def get_wholesale_cost(sku: str, region_code: str) -> float:
        for item in TECHNOSTORE_CATALOG:
            if item["sku"] == sku:
                costs: Dict[str, float] = item["wholesale_cost_by_region"]
                return float(costs.get(region_code, 10.0))
        return 10.0
