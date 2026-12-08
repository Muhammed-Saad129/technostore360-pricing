"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  Check,
  Copy,
  Download,
  ExternalLink,
  Globe,
  RefreshCw,
  Search,
  Sparkles,
  TrendingDown,
  TrendingUp,
} from "lucide-react";
import type { DashboardResponse, PricingItem } from "@/types/pricing";
import TrendChart from "@/components/TrendChart";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function PricingDashboard() {
  const [data, setData] = useState<DashboardResponse | null>(null);
  const [activeTab, setActiveTab] = useState<"COMPARISON" | "SUGGESTIONS">("COMPARISON");
  const [selectedRegion, setSelectedRegion] = useState<string>("ALL");
  const [displayCurrency, setDisplayCurrency] = useState<"LOCAL" | "USD">("LOCAL");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [statusFilter, setStatusFilter] = useState<string>("ALL");
  const [loading, setLoading] = useState<boolean>(true);
  const [refreshing, setRefreshing] = useState<boolean>(false);
  const [applyingKey, setApplyingKey] = useState<string | null>(null);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const [customPrices, setCustomPrices] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);

  const fetchDashboard = useCallback(async (region: string) => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/api/dashboard?region=${region}`);
      if (!res.ok) throw new Error(`API error: ${res.status}`);
      const json: DashboardResponse = await res.json();
      setData(json);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to connect to FastAPI backend at " + API_BASE
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchDashboard(selectedRegion);
  }, [selectedRegion, fetchDashboard]);

  const handleRefresh = async () => {
    setRefreshing(true);
    try {
      await fetch(`${API_BASE}/api/refresh?region=${selectedRegion}`, {
        method: "POST",
      });
      await fetchDashboard(selectedRegion);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Refresh failed");
    } finally {
      setRefreshing(false);
    }
  };

  const handleExportCsv = () => {
    window.open(`${API_BASE}/api/export.csv?region=${selectedRegion}`, "_blank");
  };

  const handleCopyPrice = (key: string, price: number) => {
    navigator.clipboard.writeText(price.toFixed(2));
    setCopiedKey(key);
    setTimeout(() => setCopiedKey(null), 1800);
  };

  const handleApplyPrice = async (item: PricingItem, newPriceLocal: number) => {
    const key = `${item.sku}-${item.region_code}`;
    setApplyingKey(key);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/api/apply-price`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          sku: item.sku,
          region_code: item.region_code,
          new_price_local: newPriceLocal,
        }),
      });
      if (!res.ok) throw new Error(`Apply failed: ${res.status}`);
      await fetchDashboard(selectedRegion);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to apply price");
    } finally {
      setApplyingKey(null);
    }
  };

  const filteredItems = useMemo(() => {
    if (!data) return [];
    return data.items.filter((item) => {
      const matchesSearch =
        item.product_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        item.sku.toLowerCase().includes(searchQuery.toLowerCase()) ||
        item.vendor.toLowerCase().includes(searchQuery.toLowerCase());
      const matchesStatus =
        statusFilter === "ALL" || item.status === statusFilter;
      return matchesSearch && matchesStatus;
    });
  }, [data, searchQuery, statusFilter]);

  // Cross-region matrix grouped by SKU (always in USD for apples-to-apples global comparison)
  const crossRegionMatrix = useMemo(() => {
    if (!data) return [];
    const bySku: Record<string, { name: string; regions: Record<string, PricingItem> }> = {};
    for (const item of data.items) {
      if (!bySku[item.sku]) {
        bySku[item.sku] = { name: item.product_name, regions: {} };
      }
      bySku[item.sku].regions[item.region_code] = item;
    }
    return Object.entries(bySku);
  }, [data]);

  const formatMoney = (item: PricingItem, localVal: number | null, usdVal: number | null) => {
    if (localVal === null || usdVal === null) return "—";
    if (displayCurrency === "USD") {
      return `$${usdVal.toFixed(2)}`;
    }
    return `${item.currency_symbol}${localVal.toLocaleString(undefined, {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    })}`;
  };

  const statusBadge = (status: PricingItem["status"]) => {
    const styles: Record<PricingItem["status"], string> = {
      Overpriced: "bg-red-100 text-red-700 border-red-200",
      Competitive: "bg-emerald-100 text-emerald-700 border-emerald-200",
      Underpriced: "bg-amber-100 text-amber-700 border-amber-200",
    };
    return (
      <span className={`px-2.5 py-0.5 text-xs font-semibold rounded-full border ${styles[status]}`}>
        {status}
      </span>
    );
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      {/* Header & Controls */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 bg-white p-6 rounded-xl border border-slate-200 shadow-sm">
        <div>
          <div className="flex items-center gap-2 text-indigo-600 font-semibold text-sm uppercase tracking-wider">
            <Globe className="w-4 h-4" />
            TechnoStore360 Price Intelligence
          </div>
          <h1 className="text-2xl font-bold text-slate-900 mt-1">
            Global Multi-Region Dynamic Pricing Dashboard
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Last synced:{" "}
            {data?.synced_at
              ? new Date(data.synced_at).toLocaleString()
              : "Loading..."}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {/* Region Switcher */}
          <select
            value={selectedRegion}
            onChange={(e) => setSelectedRegion(e.target.value)}
            className="px-3 py-2 bg-slate-50 border border-slate-300 rounded-lg text-sm font-medium text-slate-800 focus:outline-none focus:ring-2 focus:ring-indigo-500"
          >
            <option value="ALL">All Regions (Global)</option>
            {data?.regions.map((r) => (
              <option key={r.code} value={r.code}>
                {r.name} ({r.code} · {r.currency})
              </option>
            ))}
          </select>

          {/* Local vs USD Toggle */}
          <div className="inline-flex rounded-lg border border-slate-300 bg-slate-50 p-0.5">
            <button
              onClick={() => setDisplayCurrency("LOCAL")}
              className={`px-3 py-1.5 text-xs font-semibold rounded-md transition ${
                displayCurrency === "LOCAL"
                  ? "bg-white text-indigo-600 shadow-sm"
                  : "text-slate-600 hover:text-slate-900"
              }`}
            >
              Local Currency
            </button>
            <button
              onClick={() => setDisplayCurrency("USD")}
              className={`px-3 py-1.5 text-xs font-semibold rounded-md transition ${
                displayCurrency === "USD"
                  ? "bg-white text-indigo-600 shadow-sm"
                  : "text-slate-600 hover:text-slate-900"
              }`}
            >
              USD (FX Normalized)
            </button>
          </div>

          <button
            onClick={handleRefresh}
            disabled={refreshing}
            className="inline-flex items-center gap-2 px-4 py-2 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-60 text-white text-sm font-medium rounded-lg transition"
          >
            <RefreshCw className={`w-4 h-4 ${refreshing ? "animate-spin" : ""}`} />
            {selectedRegion === "ALL" ? "Refresh All" : `Refresh ${selectedRegion}`}
          </button>

          <button
            onClick={handleExportCsv}
            className="inline-flex items-center gap-2 px-3 py-2 bg-white hover:bg-slate-50 border border-slate-300 text-slate-700 text-sm font-medium rounded-lg transition"
          >
            <Download className="w-4 h-4" />
            Export CSV
          </button>
        </div>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm">
          {error}
        </div>
      )}

      {/* Navigation Tabs */}
      <div className="flex items-center gap-2 border-b border-slate-200">
        <button
          onClick={() => setActiveTab("COMPARISON")}
          className={`px-4 py-2.5 text-sm font-semibold border-b-2 transition ${
            activeTab === "COMPARISON"
              ? "border-indigo-600 text-indigo-600"
              : "border-transparent text-slate-600 hover:text-slate-900"
          }`}
        >
          Market Comparison
        </button>
        <button
          onClick={() => setActiveTab("SUGGESTIONS")}
          className={`inline-flex items-center gap-2 px-4 py-2.5 text-sm font-semibold border-b-2 transition ${
            activeTab === "SUGGESTIONS"
              ? "border-indigo-600 text-indigo-600"
              : "border-transparent text-slate-600 hover:text-slate-900"
          }`}
        >
          <Sparkles className="w-4 h-4" />
          Price Suggestions (Store Updates)
          {data && data.items.filter((i) => i.status !== "Competitive").length > 0 && (
            <span className="px-2 py-0.5 text-xs font-bold rounded-full bg-indigo-100 text-indigo-700">
              {data.items.filter((i) => i.status !== "Competitive").length}
            </span>
          )}
        </button>
      </div>

      {/* KPI Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Tracked Regional Listings
          </p>
          <p className="text-3xl font-bold text-slate-900 mt-2">
            {data?.kpis.total_tracked ?? "—"}
          </p>
        </div>

        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Overpriced Items
          </p>
          <div className="flex items-baseline gap-2 mt-2">
            <p className="text-3xl font-bold text-red-600">
              {data?.kpis.overpriced_count ?? "—"}
            </p>
            <span className="text-xs text-slate-500">need price adjustment</span>
          </div>
        </div>

        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Avg Price Gap vs. Market
          </p>
          <div className="flex items-center gap-2 mt-2">
            <p className="text-3xl font-bold text-slate-900">
              {data ? `${data.kpis.avg_price_gap_pct > 0 ? "+" : ""}${data.kpis.avg_price_gap_pct}%` : "—"}
            </p>
            {data && data.kpis.avg_price_gap_pct > 0 ? (
              <TrendingUp className="w-5 h-5 text-red-500" />
            ) : (
              <TrendingDown className="w-5 h-5 text-emerald-500" />
            )}
          </div>
        </div>
      </div>

      {/* Alerts Banner */}
      {data && data.alerts.length > 0 && (
        <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 space-y-1.5">
          <div className="flex items-center gap-2 text-amber-800 font-semibold text-sm">
            <AlertTriangle className="w-4 h-4" />
            Active Pricing Alerts ({data.alerts.length})
          </div>
          <ul className="text-xs text-amber-900 space-y-1 pl-6 list-disc">
            {data.alerts.slice(0, 4).map((a, idx) => (
              <li key={idx}>{a.message}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Search & Filter Bar */}
      <div className="flex flex-col sm:flex-row gap-3 justify-between items-center bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
        <div className="relative w-full sm:w-80">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            placeholder="Search software, SKU, or vendor..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-9 pr-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
        </div>

        <div className="flex items-center gap-2 w-full sm:w-auto">
          <span className="text-xs font-medium text-slate-500">Status:</span>
          {["ALL", "Overpriced", "Competitive", "Underpriced"].map((st) => (
            <button
              key={st}
              onClick={() => setStatusFilter(st)}
              className={`px-3 py-1.5 text-xs font-medium rounded-lg border transition ${
                statusFilter === st
                  ? "bg-indigo-50 border-indigo-300 text-indigo-700"
                  : "bg-white border-slate-200 text-slate-600 hover:bg-slate-50"
              }`}
            >
              {st}
            </button>
          ))}
        </div>
      </div>

      {activeTab === "SUGGESTIONS" ? (
        /* Price Suggestions Tab — Actionable Store Update View */
        <div className="space-y-4">
          <div className="bg-indigo-50 border border-indigo-200 rounded-xl p-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
            <div>
              <h2 className="text-sm font-bold text-indigo-950">
                Actionable Store Price Recommendations
              </h2>
              <p className="text-xs text-indigo-800 mt-0.5">
                Review each region&apos;s suggested Best Price, copy it for your TechnoStore360
                admin panel, or click <strong>Apply to Store</strong> to update your tracked price.
              </p>
            </div>
            <button
              onClick={handleExportCsv}
              className="inline-flex items-center gap-2 px-3.5 py-2 bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold rounded-lg transition shrink-0"
            >
              <Download className="w-3.5 h-3.5" />
              Download Store Update CSV
            </button>
          </div>

          <div className="grid grid-cols-1 gap-4">
            {filteredItems.map((item) => {
              const key = `${item.sku}-${item.region_code}`;
              const inputVal =
                customPrices[key] ?? item.suggested_best_price_local.toFixed(2);
              const parsedInput = parseFloat(inputVal);
              const deltaLocal =
                item.suggested_best_price_local - item.technostore_price_local;
              const isSamePrice =
                Math.abs(item.technostore_price_local - parsedInput) < 0.01;

              return (
                <div
                  key={key}
                  className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4"
                >
                  <div className="space-y-1.5 max-w-2xl">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="inline-flex items-center px-2 py-0.5 rounded bg-slate-100 text-slate-800 text-xs font-bold">
                        {item.region_code} · {item.currency}
                      </span>
                      <h3 className="font-bold text-slate-900 text-base">
                        {item.product_name}
                      </h3>
                      {statusBadge(item.status)}
                    </div>
                    <p className="text-xs text-slate-500">
                      Plan: {item.plan_tier} · SKU:{" "}
                      <span className="font-mono">{item.sku}</span> · Margin at Suggested:{" "}
                      <strong className="text-slate-700">
                        {item.margin_at_suggested_pct}%
                      </strong>
                    </p>
                    <p className="text-xs text-slate-700 bg-slate-50 border border-slate-200 rounded-lg px-3 py-2">
                      <strong>Engine Rationale:</strong> {item.rationale}
                    </p>
                  </div>

                  <div className="flex flex-wrap items-center gap-4 shrink-0">
                    {/* Current -> Suggested Price */}
                    <div className="flex items-center gap-3 bg-slate-50 px-4 py-2.5 rounded-lg border border-slate-200">
                      <div>
                        <span className="block text-[10px] uppercase font-semibold text-slate-500">
                          Current Store
                        </span>
                        <span className="text-sm font-bold text-slate-800">
                          {item.currency_symbol}
                          {item.technostore_price_local.toFixed(2)}
                        </span>
                      </div>
                      <ArrowRight className="w-4 h-4 text-slate-400" />
                      <div>
                        <span className="block text-[10px] uppercase font-semibold text-indigo-600">
                          Best Price ({deltaLocal >= 0 ? "+" : ""}
                          {deltaLocal.toFixed(2)})
                        </span>
                        <span className="text-sm font-bold text-indigo-700">
                          {item.currency_symbol}
                          {item.suggested_best_price_local.toFixed(2)}
                        </span>
                      </div>
                    </div>

                    {/* Editable Price + Copy + Apply */}
                    <div className="flex items-center gap-2">
                      <div className="relative">
                        <span className="absolute left-2.5 top-2 text-xs text-slate-500">
                          {item.currency_symbol}
                        </span>
                        <input
                          type="number"
                          step="0.01"
                          value={inputVal}
                          onChange={(e) =>
                            setCustomPrices((prev) => ({
                              ...prev,
                              [key]: e.target.value,
                            }))
                          }
                          className="w-28 pl-8 pr-2 py-1.5 text-sm font-semibold border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500"
                        />
                      </div>

                      <button
                        onClick={() =>
                          handleCopyPrice(
                            key,
                            isNaN(parsedInput)
                              ? item.suggested_best_price_local
                              : parsedInput
                          )
                        }
                        title="Copy price to clipboard"
                        className="p-2 border border-slate-300 rounded-lg hover:bg-slate-50 text-slate-600 transition"
                      >
                        {copiedKey === key ? (
                          <Check className="w-4 h-4 text-emerald-600" />
                        ) : (
                          <Copy className="w-4 h-4" />
                        )}
                      </button>

                      <button
                        onClick={() =>
                          handleApplyPrice(
                            item,
                            isNaN(parsedInput)
                              ? item.suggested_best_price_local
                              : parsedInput
                          )
                        }
                        disabled={applyingKey === key || isNaN(parsedInput) || isSamePrice}
                        className="px-3.5 py-2 bg-indigo-600 hover:bg-indigo-700 disabled:bg-slate-200 disabled:text-slate-500 text-white text-xs font-semibold rounded-lg transition"
                      >
                        {applyingKey === key
                          ? "Applying..."
                          : isSamePrice
                          ? "Synced"
                          : "Apply to Store"}
                      </button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      ) : (
        <>
          {/* Main Comparison Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-sm">
            <thead className="bg-slate-50 text-slate-600 text-xs uppercase font-semibold">
              <tr>
                <th className="px-4 py-3 text-left">Product / Plan</th>
                <th className="px-4 py-3 text-left">Region</th>
                <th className="px-4 py-3 text-right">TechnoStore360</th>
                <th className="px-4 py-3 text-left">Regional Competitors</th>
                <th className="px-4 py-3 text-right">Market Avg</th>
                <th className="px-4 py-3 text-right">Price Gap</th>
                <th className="px-4 py-3 text-right">Suggested Best Price</th>
                <th className="px-4 py-3 text-center">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={8} className="px-4 py-10 text-center text-slate-500">
                    Loading regional pricing intelligence...
                  </td>
                </tr>
              ) : filteredItems.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-4 py-10 text-center text-slate-500">
                    No matching products found.
                  </td>
                </tr>
              ) : (
                filteredItems.map((item) => (
                  <tr key={`${item.sku}-${item.region_code}`} className="hover:bg-slate-50/70">
                    <td className="px-4 py-3.5">
                      <div className="font-semibold text-slate-900">{item.product_name}</div>
                      <div className="text-xs text-slate-500">
                        {item.plan_tier} · <span className="font-mono">{item.sku}</span>
                      </div>
                    </td>
                    <td className="px-4 py-3.5">
                      <span className="inline-flex items-center px-2 py-0.5 rounded bg-slate-100 text-slate-800 text-xs font-semibold">
                        {item.region_code} · {item.currency}
                      </span>
                    </td>
                    <td className="px-4 py-3.5 text-right font-semibold text-slate-900">
                      {formatMoney(item, item.technostore_price_local, item.technostore_price_usd)}
                    </td>
                    <td className="px-4 py-3.5">
                      <div className="space-y-1">
                        {item.competitors.map((c, idx) => (
                          <div key={idx} className="flex items-center gap-1.5 text-xs">
                            <a
                              href={c.url}
                              target="_blank"
                              rel="noreferrer"
                              className="text-indigo-600 hover:underline inline-flex items-center gap-1"
                            >
                              {c.source_name}
                              <ExternalLink className="w-3 h-3" />
                            </a>
                            <span className="text-slate-700 font-medium">
                              {formatMoney(item, c.price_local, c.price_usd)}
                            </span>
                          </div>
                        ))}
                      </div>
                    </td>
                    <td className="px-4 py-3.5 text-right text-slate-700">
                      {formatMoney(item, item.market_avg_local, item.market_avg_usd)}
                    </td>
                    <td
                      className={`px-4 py-3.5 text-right font-semibold ${
                        item.price_gap_pct > 0 ? "text-red-600" : "text-emerald-600"
                      }`}
                    >
                      {item.price_gap_pct > 0 ? "+" : ""}
                      {item.price_gap_pct}%
                    </td>
                    <td className="px-4 py-3.5 text-right">
                      <div className="font-bold text-indigo-700">
                        {formatMoney(
                          item,
                          item.suggested_best_price_local,
                          item.suggested_best_price_usd
                        )}
                      </div>
                      <div className="text-[11px] text-slate-500">
                        Margin: {item.margin_at_suggested_pct}%
                      </div>
                    </td>
                    <td className="px-4 py-3.5 text-center">{statusBadge(item.status)}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Visual Comparison Chart */}
      {!loading && filteredItems.length > 0 && (
        <TrendChart items={filteredItems} displayCurrency={displayCurrency} />
      )}

      {/* Cross-Region Comparison Matrix (USD Normalized) */}
      {selectedRegion === "ALL" && crossRegionMatrix.length > 0 && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-3">
          <div>
            <h2 className="text-base font-bold text-slate-900">
              Cross-Region Price Matrix (FX-Normalized USD / user / mo)
            </h2>
            <p className="text-xs text-slate-500">
              Compare how TechnoStore360 prices the same software license across countries.
            </p>
          </div>
          <div className="overflow-x-auto">
            <table className="min-w-full text-xs divide-y divide-slate-200">
              <thead className="bg-slate-50 text-slate-600 uppercase">
                <tr>
                  <th className="px-3 py-2 text-left">Software License</th>
                  {data?.regions.map((r) => (
                    <th key={r.code} className="px-3 py-2 text-right">
                      {r.code} ({r.currency})
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {crossRegionMatrix.map(([sku, info]) => (
                  <tr key={sku}>
                    <td className="px-3 py-2.5 font-medium text-slate-900">{info.name}</td>
                    {data?.regions.map((r) => {
                      const entry = info.regions[r.code];
                      return (
                        <td key={r.code} className="px-3 py-2.5 text-right">
                          {entry ? (
                            <div>
                              <span className="font-semibold text-slate-900">
                                ${entry.technostore_price_usd.toFixed(2)}
                              </span>
                              <span className="block text-[10px] text-slate-500">
                                Best: ${entry.suggested_best_price_usd.toFixed(2)}
                              </span>
                            </div>
                          ) : (
                            "—"
                          )}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
        </>
      )}
    </div>
  );
}
