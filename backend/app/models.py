from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class RegionModel(Base):
    __tablename__ = "regions"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(10), unique=True, nullable=False, index=True)
    name = Column(String(100), nullable=False)
    currency_code = Column(String(3), nullable=False)
    currency_symbol = Column(String(10), nullable=False)
    locale = Column(String(20), nullable=False)
    tax_name = Column(String(50), default="VAT")
    default_tax_rate = Column(Float, default=0.0)
    prices_include_tax = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)


class FXRateModel(Base):
    __tablename__ = "fx_rates"

    id = Column(Integer, primary_key=True, index=True)
    base_currency = Column(String(3), default="USD", nullable=False)
    target_currency = Column(String(3), nullable=False, index=True)
    rate = Column(Float, nullable=False)
    fetched_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class ProductModel(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String(100), unique=True, nullable=False, index=True)
    vendor = Column(String(100), nullable=False)
    name = Column(String(200), nullable=False)
    plan_tier = Column(String(100), nullable=False)
    category = Column(String(100), nullable=False)
    is_active = Column(Boolean, default=True)


class PriceHistoryModel(Base):
    __tablename__ = "regional_price_history"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    region_id = Column(Integer, ForeignKey("regions.id"), nullable=False, index=True)
    source_name = Column(String(120), nullable=False)
    source_type = Column(String(30), nullable=False)
    source_url = Column(Text, nullable=False)
    raw_price = Column(Float, nullable=False)
    raw_currency = Column(String(3), nullable=False)
    raw_billing_cycle = Column(String(30), nullable=False)
    raw_includes_tax = Column(Boolean, nullable=False)
    normalized_local_price = Column(Float, nullable=False)
    normalized_usd_price = Column(Float, nullable=False)
    fx_rate_used = Column(Float, nullable=False)
    scraped_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    product = relationship("ProductModel")
    region = relationship("RegionModel")


class PriceRecommendationModel(Base):
    __tablename__ = "price_recommendations"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    region_id = Column(Integer, ForeignKey("regions.id"), nullable=False, index=True)
    technostore_price_local = Column(Float, nullable=False)
    technostore_price_usd = Column(Float, nullable=False)
    lowest_competitor_local = Column(Float, nullable=True)
    market_avg_local = Column(Float, nullable=True)
    suggested_best_price_local = Column(Float, nullable=False)
    suggested_best_price_usd = Column(Float, nullable=False)
    price_gap_pct = Column(Float, nullable=False)
    status = Column(String(20), nullable=False)
    margin_at_suggested = Column(Float, nullable=False)
    rationale = Column(Text, nullable=True)
    calculated_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    product = relationship("ProductModel")
    region = relationship("RegionModel")


class PriceAlertModel(Base):
    __tablename__ = "price_alerts"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    region_id = Column(Integer, ForeignKey("regions.id"), nullable=False)
    alert_type = Column(String(50), nullable=False)
    message = Column(Text, nullable=False)
    is_resolved = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
