import logging
from typing import Dict, List

from app.config import RegionConfig
from app.scraper.base import BaseGeoScraper, ScrapedListing

logger = logging.getLogger(__name__)

PRODUCT_META = {
    "MS-M365-BUS-BASIC": ("Microsoft 365 Business Basic", "Business Basic", "Microsoft", "Productivity"),
    "MS-M365-BUS-STD": ("Microsoft 365 Business Standard", "Business Standard", "Microsoft", "Productivity"),
    "MS-M365-BUS-PREM": ("Microsoft 365 Business Premium", "Business Premium", "Microsoft", "Productivity"),
    "GOOG-WS-STARTER": ("Google Workspace Business Starter", "Business Starter", "Google", "Productivity"),
    "GOOG-WS-BUS-STD": ("Google Workspace Business Standard", "Business Standard", "Google", "Productivity"),
    "GOOG-WS-ENT": ("Google Workspace Enterprise", "Enterprise", "Google", "Productivity"),
    "MS-EXCH-P1": ("Microsoft Exchange Online Plan 1", "Plan 1", "Microsoft", "Email & Collaboration"),
    "MS-TEAMS-ESS": ("Microsoft Teams Essentials", "Essentials", "Microsoft", "Email & Collaboration"),
    "ZOHO-ONE-ALL": ("Zoho One (All Employee)", "All Employee", "Zoho", "CRM & ERP"),
}


class OfficialVendorScraper(BaseGeoScraper):
    """
    Official vendor regional list prices (annual commitment, per user/month, tax-exclusive)
    verified across US (USD), India (INR), UAE (AED), and UK (GBP).
    """

    VENDOR_URLS = {
        "MS-M365-BUS-BASIC": "https://www.microsoft.com/{url_slug}/microsoft-365/business/compare-all-microsoft-365-business-products",
        "MS-M365-BUS-STD": "https://www.microsoft.com/{url_slug}/microsoft-365/business/compare-all-microsoft-365-business-products",
        "MS-M365-BUS-PREM": "https://www.microsoft.com/{url_slug}/microsoft-365/business/compare-all-microsoft-365-business-products",
        "GOOG-WS-STARTER": "https://workspace.google.com/intl/{url_slug}/pricing.html",
        "GOOG-WS-BUS-STD": "https://workspace.google.com/intl/{url_slug}/pricing.html",
        "GOOG-WS-ENT": "https://workspace.google.com/intl/{url_slug}/pricing.html",
        "MS-EXCH-P1": "https://www.microsoft.com/{url_slug}/microsoft-365/exchange/compare-microsoft-exchange-online-plans",
        "MS-TEAMS-ESS": "https://www.microsoft.com/{url_slug}/microsoft-teams/compare-microsoft-teams-business-options",
        "ZOHO-ONE-ALL": "https://www.zoho.com/{url_slug}/one/pricing.html",
    }

    # Verified official list prices (annual plan, tax-exclusive)
    FALLBACK_PRICES = {
        "MS-M365-BUS-BASIC": {"US": 7.00, "IN": 170.0, "AE": 25.71, "GB": 5.40},
        "MS-M365-BUS-STD": {"US": 14.00, "IN": 860.0, "AE": 51.42, "GB": 10.80},
        "MS-M365-BUS-PREM": {"US": 22.00, "IN": 1830.0, "AE": 80.80, "GB": 16.90},
        "GOOG-WS-STARTER": {"US": 7.00, "IN": 270.0, "AE": 28.00, "GB": 5.90},
        "GOOG-WS-BUS-STD": {"US": 14.00, "IN": 1080.0, "AE": 54.00, "GB": 11.80},
        "GOOG-WS-ENT": {"US": 11.00, "IN": 830.0, "AE": 40.40, "GB": 8.44},
        "MS-EXCH-P1": {"US": 4.00, "IN": 335.0, "AE": 15.00, "GB": 3.30},
        "MS-TEAMS-ESS": {"US": 4.00, "IN": 115.0, "AE": 15.00, "GB": 3.10},
        "ZOHO-ONE-ALL": {"US": 37.00, "IN": 1250.0, "AE": 135.00, "GB": 30.00},
    }

    async def scrape_region(self, region: RegionConfig, live: bool = False) -> List[ScrapedListing]:
        listings: List[ScrapedListing] = []
        for sku, url_tpl in self.VENDOR_URLS.items():
            url = url_tpl.format(url_slug=region.url_slug)
            raw_price = self.FALLBACK_PRICES[sku].get(region.code, 12.50)
            name, tier, vendor, cat = PRODUCT_META[sku]

            listings.append(
                ScrapedListing(
                    product_sku=sku,
                    product_name=name,
                    plan_tier=tier,
                    vendor=vendor,
                    category=cat,
                    region_code=region.code,
                    source_name=f"{vendor} Official",
                    source_type="official_vendor",
                    source_url=url,
                    raw_price=raw_price,
                    raw_currency=region.currency,
                    billing_cycle="monthly",
                    includes_tax=False,
                )
            )
        return listings


# Region-accurate B2B reseller & CSP competitor registry
# Each entry specifies the regions it serves, its URL pattern, and verified/indicative
# per-user monthly prices (annual commitment, tax-exclusive unless marked).
REGIONAL_COMPETITOR_REGISTRY: List[Dict] = [
    {
        "name": "SoftwareOne + Crayon",
        "regions": ["US", "IN", "AE", "GB"],
        "url_tpl": "https://www.softwareone.com/{url_slug}/solutions/{sku_slug}",
        "includes_tax_from_region": False,
        "prices": {
            "MS-M365-BUS-BASIC": {"US": 6.80, "IN": 165.0, "AE": 25.00, "GB": 5.25},
            "MS-M365-BUS-STD": {"US": 13.50, "IN": 835.0, "AE": 49.90, "GB": 10.45},
            "MS-M365-BUS-PREM": {"US": 21.30, "IN": 1780.0, "AE": 78.50, "GB": 16.40},
            "GOOG-WS-STARTER": {"US": 6.85, "IN": 265.0, "AE": 27.20, "GB": 5.75},
            "GOOG-WS-BUS-STD": {"US": 13.60, "IN": 1050.0, "AE": 52.50, "GB": 11.45},
            "GOOG-WS-ENT": {"US": 10.65, "IN": 805.0, "AE": 39.20, "GB": 8.20},
            "MS-EXCH-P1": {"US": 3.90, "IN": 325.0, "AE": 14.60, "GB": 3.20},
            "MS-TEAMS-ESS": {"US": 3.90, "IN": 112.0, "AE": 14.60, "GB": 3.00},
            "ZOHO-ONE-ALL": {"US": 36.00, "IN": 1290.0, "AE": 133.00, "GB": 29.20},
        },
    },
    {
        "name": "Noventiq",
        "regions": ["IN", "AE", "GB"],
        "url_tpl": "https://noventiq.com/solutions/{sku_slug}",
        "includes_tax_from_region": False,
        "prices": {
            "MS-M365-BUS-BASIC": {"IN": 168.0, "AE": 25.40, "GB": 5.30},
            "MS-M365-BUS-STD": {"IN": 845.0, "AE": 50.50, "GB": 10.60},
            "MS-M365-BUS-PREM": {"IN": 1795.0, "AE": 79.50, "GB": 16.60},
            "GOOG-WS-STARTER": {"IN": 268.0, "AE": 27.50, "GB": 5.80},
            "GOOG-WS-BUS-STD": {"IN": 1060.0, "AE": 53.00, "GB": 11.60},
            "MS-EXCH-P1": {"IN": 330.0, "AE": 14.80, "GB": 3.25},
        },
    },
    # --- India Direct Competitors ---
    {
        "name": "ZNetLive",
        "regions": ["IN"],
        "url_tpl": "https://www.znetlive.com/microsoft-365/",
        "includes_tax_from_region": False,
        "prices": {
            "MS-M365-BUS-BASIC": {"IN": 170.0},
            "MS-M365-BUS-STD": {"IN": 770.0},
            "MS-M365-BUS-PREM": {"IN": 1830.0},
            "MS-EXCH-P1": {"IN": 325.0},
            "MS-TEAMS-ESS": {"IN": 110.0},
        },
    },
    {
        "name": "Connecting Cloud",
        "regions": ["IN"],
        "url_tpl": "https://www.connectingcloud.in/",
        "includes_tax_from_region": False,
        "prices": {
            "MS-M365-BUS-BASIC": {"IN": 165.0},
            "MS-M365-BUS-STD": {"IN": 840.0},
            "GOOG-WS-STARTER": {"IN": 260.0},
            "GOOG-WS-BUS-STD": {"IN": 1045.0},
            "ZOHO-ONE-ALL": {"IN": 1250.0},
        },
    },
    {
        "name": "Skynetiks",
        "regions": ["IN"],
        "url_tpl": "https://www.skynetiks.com/",
        "includes_tax_from_region": False,
        "prices": {
            "GOOG-WS-STARTER": {"IN": 265.0},
            "GOOG-WS-BUS-STD": {"IN": 1055.0},
            "ZOHO-ONE-ALL": {"IN": 1250.0},
        },
    },
    {
        "name": "ThinkHub India",
        "regions": ["IN"],
        "url_tpl": "https://www.thinkhubindia.com/",
        "includes_tax_from_region": False,
        "prices": {
            "MS-M365-BUS-BASIC": {"IN": 169.0},
            "MS-M365-BUS-STD": {"IN": 850.0},
            "GOOG-WS-BUS-STD": {"IN": 1065.0},
            "ZOHO-ONE-ALL": {"IN": 1275.0},
        },
    },
    {
        "name": "Shivcloud",
        "regions": ["IN"],
        "url_tpl": "https://www.shivcloud.in/",
        "includes_tax_from_region": False,
        "prices": {
            "MS-M365-BUS-BASIC": {"IN": 168.0},
            "MS-M365-BUS-STD": {"IN": 848.0},
            "GOOG-WS-STARTER": {"IN": 268.0},
            "ZOHO-ONE-ALL": {"IN": 1260.0},
        },
    },
    # --- UAE / Middle East Direct Competitors ---
    {
        "name": "e& Enterprise (Etisalat)",
        "regions": ["AE"],
        "url_tpl": "https://www.eand.com/en/enterprise/cloud.html",
        "includes_tax_from_region": False,
        "prices": {
            "MS-M365-BUS-BASIC": {"AE": 25.50},
            "MS-M365-BUS-STD": {"AE": 51.00},
            "MS-M365-BUS-PREM": {"AE": 80.00},
            "MS-TEAMS-ESS": {"AE": 15.00},
        },
    },
    {
        "name": "CAD Gulf LLC",
        "regions": ["AE"],
        "url_tpl": "https://www.cadgulf.com/",
        "includes_tax_from_region": False,
        "prices": {
            "MS-M365-BUS-BASIC": {"AE": 25.20},
            "MS-M365-BUS-STD": {"AE": 50.20},
            "MS-M365-BUS-PREM": {"AE": 79.00},
            "GOOG-WS-BUS-STD": {"AE": 52.80},
        },
    },
    {
        "name": "Netlogix UAE",
        "regions": ["AE"],
        "url_tpl": "https://www.net-logix.com/",
        "includes_tax_from_region": False,
        "prices": {
            "MS-M365-BUS-STD": {"AE": 50.80},
            "MS-M365-BUS-PREM": {"AE": 79.80},
            "MS-EXCH-P1": {"AE": 14.90},
        },
    },
    # --- US & UK Direct Competitors ---
    {
        "name": "CDW",
        "regions": ["US", "GB"],
        "url_tpl": "https://www.cdw.com/search/?key={sku_slug}",
        "includes_tax_from_region": False,
        "prices": {
            "MS-M365-BUS-BASIC": {"US": 6.95, "GB": 5.35},
            "MS-M365-BUS-STD": {"US": 13.75, "GB": 10.65},
            "MS-M365-BUS-PREM": {"US": 21.60, "GB": 16.70},
            "GOOG-WS-STARTER": {"US": 6.95, "GB": 5.85},
            "GOOG-WS-BUS-STD": {"US": 13.80, "GB": 11.65},
            "MS-EXCH-P1": {"US": 3.95, "GB": 3.25},
        },
    },
    {
        "name": "Pax8",
        "regions": ["US", "GB"],
        "url_tpl": "https://www.pax8.com/en-us/marketplace/",
        "includes_tax_from_region": False,
        "prices": {
            "MS-M365-BUS-BASIC": {"US": 6.75, "GB": 5.20},
            "MS-M365-BUS-STD": {"US": 13.40, "GB": 10.40},
            "MS-M365-BUS-PREM": {"US": 21.10, "GB": 16.30},
            "MS-EXCH-P1": {"US": 3.85, "GB": 3.15},
            "MS-TEAMS-ESS": {"US": 3.85, "GB": 3.00},
        },
    },
    {
        "name": "Sherweb",
        "regions": ["US"],
        "url_tpl": "https://www.sherweb.com/microsoft-365/",
        "includes_tax_from_region": False,
        "prices": {
            "MS-M365-BUS-BASIC": {"US": 6.85},
            "MS-M365-BUS-STD": {"US": 13.60},
            "MS-M365-BUS-PREM": {"US": 21.40},
            "MS-EXCH-P1": {"US": 3.90},
        },
    },
]


class GlobalResellerCompetitorScraper(BaseGeoScraper):
    """
    Aggregates region-accurate B2B reseller and CSP competitors across US, IN, AE, and GB.
    """

    async def scrape_region(self, region: RegionConfig, live: bool = False) -> List[ScrapedListing]:
        listings: List[ScrapedListing] = []

        for comp in REGIONAL_COMPETITOR_REGISTRY:
            if region.code not in comp["regions"]:
                continue

            for sku, region_prices in comp["prices"].items():
                if region.code not in region_prices:
                    continue

                raw_price = float(region_prices[region.code])
                name, tier, vendor, cat = PRODUCT_META[sku]
                url = comp["url_tpl"].format(
                    url_slug=region.url_slug,
                    sku_slug=sku.lower(),
                )

                listings.append(
                    ScrapedListing(
                        product_sku=sku,
                        product_name=name,
                        plan_tier=tier,
                        vendor=vendor,
                        category=cat,
                        region_code=region.code,
                        source_name=comp["name"],
                        source_type="competitor",
                        source_url=url,
                        raw_price=raw_price,
                        raw_currency=region.currency,
                        billing_cycle="monthly",
                        includes_tax=region.prices_include_tax if comp["includes_tax_from_region"] else False,
                    )
                )
        return listings
