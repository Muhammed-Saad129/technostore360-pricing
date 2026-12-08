from pathlib import Path
from typing import Dict, List, Optional
import yaml
from pydantic import BaseModel
from pydantic_settings import BaseSettings


class PricingRuleConfig(BaseModel):
    strategy: str = "undercut_lowest"
    undercut_pct: float = 0.03
    min_margin_pct: float = 0.15
    competitive_band_pct: float = 0.03


class RegionConfig(BaseModel):
    code: str
    name: str
    currency: str
    currency_symbol: str
    locale: str
    url_slug: str
    tax_name: str
    default_tax_rate: float
    prices_include_tax: bool
    proxy_country: str
    pricing_rule: PricingRuleConfig


class Settings(BaseSettings):
    database_url: str = "sqlite:///./technostore360_local.db"
    redis_url: str = "redis://localhost:6379/0"
    fx_api_url: str = "https://open.er-api.com/v6/latest/USD"
    fx_api_key: str = ""
    geo_proxy_url_template: str = ""
    scrape_rate_limit_seconds: float = 1.5
    scrape_max_retries: int = 3
    regions_config_path: str = str(
        Path(__file__).resolve().parents[2] / "config" / "regions.yaml"
    )

    class Config:
        env_file = ".env"


settings = Settings()


def load_regions_config(path: Optional[str] = None) -> Dict[str, RegionConfig]:
    """Load dynamic region definitions from YAML config."""
    cfg_path = Path(path or settings.regions_config_path)
    if not cfg_path.exists():
        raise FileNotFoundError(f"Regions config not found at {cfg_path}")

    with cfg_path.open("r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    regions: Dict[str, RegionConfig] = {}
    for entry in raw.get("regions", []):
        region = RegionConfig(**entry)
        regions[region.code.upper()] = region
    return regions


def get_region_list() -> List[RegionConfig]:
    return list(load_regions_config().values())
