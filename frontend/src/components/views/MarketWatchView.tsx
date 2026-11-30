"use client";

import React, { useState, useEffect } from "react";
import {
  LineChart,
  Search,
  Filter,
  RefreshCw,
  ArrowUpRight,
  ArrowDownRight,
  Calculator,
  ShieldAlert,
  Info,
} from "lucide-react";
import { api } from "@/lib/api";
import { formatINR, formatNumber, formatPct } from "@/lib/utils";

export function MarketWatchView({ onOpenCalculator }: { onOpenCalculator: (sym?: string, fee?: number, ltp?: number) => void }) {
  const [marketData, setMarketData] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [seriesFilter, setSeriesFilter] = useState<string>("");
  const [search, setSearch] = useState("");
  const [freshness, setFreshness] = useState<any>(null);

  useEffect(() => {
    fetchWatch(false);
    fetchFreshness();
    const interval = setInterval(() => {
      fetchWatch(true);
      fetchFreshness();
    }, 5000);
    return () => clearInterval(interval);
  }, [seriesFilter, search]);

  const fetchWatch = async (silent = false) => {
    try {
      if (!silent) setLoading(true);
      const data = await api.getMarketWatch({
        series: seriesFilter || undefined,
        search: search || undefined,
      });
      setMarketData(data);
    } catch (e) {
      console.error(e);
    } finally {
      if (!silent) setLoading(false);
    }
  };

  const fetchFreshness = async () => {
    try {
      const data = await api.getFreshness();
      setFreshness(data);
    } catch (e) {
      console.error(e);
    }
  };

  return (
    <div className="space-y-6 pb-12">
      {/* Title */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
            NSE SLBM Orderbook & Market Watch
            <span className="px-2 py-0.5 text-[10px] font-bold rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              Permitted Official Feed
            </span>
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Real-time securities lending contracts, bid-offer spreads, lending fees & annualized yield surveillance
          </p>
        </div>

        {/* Freshness Banner */}
        <div className="flex items-center space-x-3 bg-[#0D1322] border border-[#1E293B] rounded-lg px-3 py-1.5 text-xs">
          <div className="flex items-center space-x-2">
            <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></span>
            <span className="text-slate-400">Freshness:</span>
            <span className="font-mono font-bold text-white">{freshness?.status || "FRESH"}</span>
          </div>
          {freshness?.seconds_ago !== undefined && (
            <span className="text-slate-400 font-mono text-[11px]">
              (Updated {freshness.seconds_ago}s ago)
            </span>
          )}
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex items-center space-x-3">
          <div className="relative w-64 sm:w-80">
            <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-400" />
            <input
              type="text"
              placeholder="Filter by symbol, scrip..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full pl-9 pr-3 py-2 bg-[#0D1322] border border-[#1E293B] rounded-lg text-xs text-white placeholder-slate-400 focus:outline-none focus:border-indigo-500"
            />
          </div>

          {/* Series toggle */}
          <div className="flex rounded-lg bg-[#0D1322] border border-[#1E293B] p-0.5 text-xs">
            <button
              onClick={() => setSeriesFilter("")}
              className={`px-3 py-1.5 rounded-md font-medium transition ${
                seriesFilter === "" ? "bg-indigo-600 text-white font-semibold" : "text-slate-400 hover:text-white"
              }`}
            >
              All Series
            </button>
            <button
              onClick={() => setSeriesFilter("B")}
              className={`px-3 py-1.5 rounded-md font-medium transition ${
                seriesFilter === "B" ? "bg-indigo-600 text-white font-semibold" : "text-slate-400 hover:text-white"
              }`}
            >
              Series B
            </button>
            <button
              onClick={() => setSeriesFilter("A")}
              className={`px-3 py-1.5 rounded-md font-medium transition ${
                seriesFilter === "A" ? "bg-indigo-600 text-white font-semibold" : "text-slate-400 hover:text-white"
              }`}
            >
              Series A
            </button>
          </div>
        </div>

        <div className="text-xs text-slate-400">
          Showing <span className="font-mono font-bold text-white">{marketData.length}</span> Active Contracts
        </div>
      </div>

      {/* Orderbook Table */}
      <div className="rounded-xl bg-[#0D1322] border border-[#1E293B] overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#121A2D] text-slate-400 border-b border-[#1E293B]">
              <tr>
                <th className="px-4 py-3 font-medium">Scrip</th>
                <th className="px-4 py-3 font-medium">Series</th>
                <th className="px-4 py-3 font-medium">Expiry</th>
                <th className="px-4 py-3 font-medium text-right text-emerald-400">Best Bid (₹)</th>
                <th className="px-4 py-3 font-medium text-right text-emerald-400">Bid Qty</th>
                <th className="px-4 py-3 font-medium text-right text-rose-400">Best Offer (₹)</th>
                <th className="px-4 py-3 font-medium text-right text-rose-400">Offer Qty</th>
                <th className="px-4 py-3 font-medium text-right">Spread (%)</th>
                <th className="px-4 py-3 font-medium text-right">Lending Fee</th>
                <th className="px-4 py-3 font-medium text-right">Underlying LTP</th>
                <th className="px-4 py-3 font-medium text-right">Ann. Yield</th>
                <th className="px-4 py-3 font-medium text-right">Open Pos.</th>
                <th className="px-4 py-3 font-medium text-right">Volume</th>
                <th className="px-4 py-3 font-medium text-center">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1E293B]">
              {marketData.map((row) => (
                <tr key={row.contract_id} className="hover:bg-[#121A2D] transition">
                  <td className="px-4 py-3">
                    <div className="font-bold text-white font-mono text-sm">{row.symbol}</div>
                    <span className="text-[9px] font-mono text-emerald-400/80 font-semibold flex items-center gap-1">
                      <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 inline-block animate-pulse"></span>
                      {row.data_source || "NSE_OFFICIAL_LIVE"}
                    </span>
                  </td>
                  <td className="px-4 py-3 font-mono">
                    <span
                      className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${
                        row.contract_series === "B"
                          ? "bg-indigo-500/10 text-indigo-300 border border-indigo-500/30"
                          : "bg-slate-700/30 text-slate-300"
                      }`}
                    >
                      Series {row.contract_series}
                    </span>
                  </td>
                  <td className="px-4 py-3 font-mono text-slate-400 text-[11px]">{row.contract_month}</td>

                  {/* Orderbook Bids */}
                  <td className="px-4 py-3 text-right font-mono font-bold text-emerald-400 bg-emerald-500/5">
                    ₹{row.best_bid_price?.toFixed(2)}
                  </td>
                  <td className="px-4 py-3 text-right font-mono text-slate-300 bg-emerald-500/5">
                    {formatNumber(row.best_bid_qty)}
                  </td>

                  {/* Orderbook Offers */}
                  <td className="px-4 py-3 text-right font-mono font-bold text-rose-400 bg-rose-500/5">
                    ₹{row.best_offer_price?.toFixed(2)}
                  </td>
                  <td className="px-4 py-3 text-right font-mono text-slate-300 bg-rose-500/5">
                    {formatNumber(row.best_offer_qty)}
                  </td>

                  {/* Spread */}
                  <td className="px-4 py-3 text-right font-mono text-slate-400">
                    {row.spread_pct?.toFixed(2)}%
                  </td>

                  {/* Lending Fee & Underlying */}
                  <td className="px-4 py-3 text-right font-mono font-bold text-white">
                    ₹{row.ltp?.toFixed(2)}
                  </td>
                  <td className="px-4 py-3 text-right font-mono text-slate-300">
                    ₹{row.underlying_ltp?.toFixed(2)}
                  </td>

                  {/* Annualised Yield */}
                  <td className="px-4 py-3 text-right font-mono font-extrabold text-indigo-400 text-sm">
                    {row.annualised_yield?.toFixed(2)}%
                  </td>

                  <td className="px-4 py-3 text-right font-mono text-slate-400">
                    {formatNumber(row.open_positions)}
                  </td>
                  <td className="px-4 py-3 text-right font-mono text-slate-400">
                    {formatNumber(row.volume)}
                  </td>

                  <td className="px-4 py-3 text-center">
                    <button
                      onClick={() => onOpenCalculator(row.symbol, row.ltp, row.underlying_ltp)}
                      className="p-1.5 rounded-lg bg-indigo-600/10 text-indigo-400 hover:bg-indigo-600/20 border border-indigo-500/20 transition"
                      title="Calculate Income for this Contract"
                    >
                      <Calculator className="w-3.5 h-3.5" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
