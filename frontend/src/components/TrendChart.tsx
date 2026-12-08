"use client";

import React from "react";
import type { PricingItem } from "@/types/pricing";

interface TrendChartProps {
  items: PricingItem[];
  displayCurrency: "LOCAL" | "USD";
}

export default function TrendChart({ items, displayCurrency }: TrendChartProps) {
  if (!items.length) return null;

  const topItems = items.slice(0, 6);
  const maxVal = Math.max(
    ...topItems.flatMap((i) => {
      const ts = displayCurrency === "USD" ? i.technostore_price_usd : i.technostore_price_local;
      const best =
        displayCurrency === "USD" ? i.suggested_best_price_usd : i.suggested_best_price_local;
      const avg =
        displayCurrency === "USD" ? (i.market_avg_usd ?? 0) : (i.market_avg_local ?? 0);
      return [ts, best, avg];
    }),
    1
  );

  return (
    <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
        <div>
          <h2 className="text-base font-bold text-slate-900">
            TechnoStore360 vs. Market Avg &amp; Suggested Best Price
          </h2>
          <p className="text-xs text-slate-500">
            Visual comparison across top tracked regional listings ({displayCurrency})
          </p>
        </div>
        <div className="flex items-center gap-4 text-xs">
          <span className="inline-flex items-center gap-1.5">
            <span className="w-3 h-3 rounded-sm bg-slate-800" /> TechnoStore360
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="w-3 h-3 rounded-sm bg-slate-400" /> Market Avg
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="w-3 h-3 rounded-sm bg-indigo-600" /> Suggested Best
          </span>
        </div>
      </div>

      <div className="space-y-3">
        {topItems.map((item) => {
          const ts =
            displayCurrency === "USD" ? item.technostore_price_usd : item.technostore_price_local;
          const avg =
            displayCurrency === "USD" ? (item.market_avg_usd ?? 0) : (item.market_avg_local ?? 0);
          const best =
            displayCurrency === "USD" ? item.suggested_best_price_usd : item.suggested_best_price_local;
          const unit = displayCurrency === "USD" ? "$" : item.currency_symbol;

          return (
            <div key={`${item.sku}-${item.region_code}`} className="space-y-1">
              <div className="flex justify-between text-xs font-medium text-slate-700">
                <span>
                  {item.product_name}{" "}
                  <span className="text-slate-400">({item.region_code})</span>
                </span>
                <span className="text-slate-500">
                  {unit}
                  {ts.toFixed(2)} →{" "}
                  <span className="text-indigo-600 font-semibold">
                    {unit}
                    {best.toFixed(2)}
                  </span>
                </span>
              </div>
              <div className="space-y-1">
                <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-slate-800 rounded-full"
                    style={{ width: `${Math.min((ts / maxVal) * 100, 100)}%` }}
                  />
                </div>
                <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-slate-400 rounded-full"
                    style={{ width: `${Math.min((avg / maxVal) * 100, 100)}%` }}
                  />
                </div>
                <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-indigo-600 rounded-full"
                    style={{ width: `${Math.min((best / maxVal) * 100, 100)}%` }}
                  />
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
