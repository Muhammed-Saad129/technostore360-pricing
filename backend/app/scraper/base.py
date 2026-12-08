import asyncio
import logging
import random
from dataclasses import dataclass
from typing import Optional

import httpx
from bs4 import BeautifulSoup

from app.config import RegionConfig, settings

logger = logging.getLogger(__name__)

USER_AGENTS = [
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
]


@dataclass
class ScrapedListing:
    product_sku: str
    product_name: str
    plan_tier: str
    vendor: str
    category: str
    region_code: str
    source_name: str
    source_type: str  # 'technostore' | 'official_vendor' | 'competitor'
    source_url: str
    raw_price: float
    raw_currency: str
    billing_cycle: str  # 'monthly' | 'annual'
    includes_tax: bool


class BaseGeoScraper:
    """
    Geo-aware scraper base class with:
    - Accept-Language & locale headers
    - Pluggable geo-targeted proxy support
    - Rotating User-Agents
    - Rate limiting & exponential backoff retries
    - Static HTML (httpx) and JS-rendered (Playwright) fetchers
    """

    def _build_headers(self, region: RegionConfig) -> dict[str, str]:
        return {
            "User-Agent": random.choice(USER_AGENTS),
            "Accept-Language": f"{region.locale},en;q=0.8",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        }

    def _get_proxy_url(self, region: RegionConfig) -> Optional[str]:
        if not settings.geo_proxy_url_template:
            return None
        return settings.geo_proxy_url_template.format(country=region.proxy_country)

    async def fetch_html_static(self, url: str, region: RegionConfig) -> str:
        """Fetch static HTML with retries, rate limiting, and optional geo-proxy."""
        proxy = self._get_proxy_url(region)
        headers = self._build_headers(region)

        for attempt in range(1, settings.scrape_max_retries + 1):
            try:
                await asyncio.sleep(settings.scrape_rate_limit_seconds)
                async with httpx.AsyncClient(
                    proxy=proxy, headers=headers, timeout=15.0, follow_redirects=True
                ) as client:
                    resp = await client.get(url)
                    if 400 <= resp.status_code < 500:
                        resp.raise_for_status()
                    resp.raise_for_status()
                    return resp.text
            except httpx.HTTPStatusError as exc:
                if 400 <= exc.response.status_code < 500:
                    raise
                wait = 2 ** attempt
                logger.warning(
                    "Static fetch failed (%s) attempt %d/%d for %s; retrying in %ds",
                    exc, attempt, settings.scrape_max_retries, url, wait,
                )
                if attempt == settings.scrape_max_retries:
                    raise
                await asyncio.sleep(wait)
            except Exception as exc:
                wait = 2 ** attempt
                logger.warning(
                    "Static fetch failed (%s) attempt %d/%d for %s; retrying in %ds",
                    exc, attempt, settings.scrape_max_retries, url, wait,
                )
                if attempt == settings.scrape_max_retries:
                    raise
                await asyncio.sleep(wait)
        return ""

    async def fetch_html_playwright(
        self,
        url: str,
        region: RegionConfig,
        wait_selector: Optional[str] = None,
    ) -> str:
        """Fetch JS-rendered HTML using Playwright with locale & geo-proxy context."""
        from playwright.async_api import async_playwright

        proxy_url = self._get_proxy_url(region)
        proxy_cfg = {"server": proxy_url} if proxy_url else None

        await asyncio.sleep(settings.scrape_rate_limit_seconds)
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                locale=region.locale,
                user_agent=random.choice(USER_AGENTS),
                proxy=proxy_cfg,
                extra_http_headers={"Accept-Language": f"{region.locale},en;q=0.8"},
            )
            page = await context.new_page()
            try:
                await page.goto(url, wait_until="networkidle", timeout=30000)
                if wait_selector:
                    await page.wait_for_selector(wait_selector, timeout=10000)
                return await page.content()
            finally:
                await context.close()
                await browser.close()

    @staticmethod
    def parse_price_number(text: str) -> float:
        """Extract numeric price from strings like '$12.50/user/mo' or '₹1,050.00'."""
        cleaned = "".join(ch for ch in text if ch.isdigit() or ch == ".")
        return float(cleaned) if cleaned else 0.0

    @staticmethod
    def soup(html: str) -> BeautifulSoup:
        return BeautifulSoup(html, "html.parser")
