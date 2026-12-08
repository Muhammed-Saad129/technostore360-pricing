export interface RegionInfo {
  code: string;
  name: string;
  currency: string;
  currency_symbol: string;
  locale: string;
}

export interface CompetitorQuote {
  source_name: string;
  source_type: "official_vendor" | "competitor";
  url: string;
  price_local: number;
  price_usd: number;
}

export interface PricingItem {
  sku: string;
  product_name: string;
  plan_tier: string;
  vendor: string;
  category: string;
  region_code: string;
  region_name: string;
  currency: string;
  currency_symbol: string;
  fx_rate_to_usd: number;
  technostore_price_local: number;
  technostore_price_usd: number;
  lowest_competitor_local: number | null;
  market_avg_local: number | null;
  market_avg_usd: number | null;
  suggested_best_price_local: number;
  suggested_best_price_usd: number;
  price_gap_pct: number;
  status: "Overpriced" | "Competitive" | "Underpriced";
  margin_at_suggested_pct: number;
  rationale: string;
  competitors: CompetitorQuote[];
}

export interface PriceAlert {
  sku: string;
  product_name: string;
  region_code: string;
  type: string;
  message: string;
}

export interface DashboardResponse {
  synced_at: string;
  regions: RegionInfo[];
  kpis: {
    total_tracked: number;
    overpriced_count: number;
    avg_price_gap_pct: number;
  };
  items: PricingItem[];
  alerts: PriceAlert[];
}
