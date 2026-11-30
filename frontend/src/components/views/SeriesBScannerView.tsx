"use client";

import React, { useState, useEffect } from "react";
import {
  Zap,
  Search,
  Filter,
  Calendar,
  Percent,
  Activity,
  ArrowUpRight,
  Calculator,
  Download,
  AlertCircle,
  Building,
} from "lucide-react";
import { api } from "@/lib/api";
import { formatINR, formatNumber, formatPct } from "@/lib/utils";

export function SeriesBScannerView({ onOpenCalculator }: { onOpenCalculator: (sym?: string, fee?: number, ltp?: number) => void }) {
  const [contracts, setContracts] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [minYield, setMinYield] = useState<number>(0.5);
  const [maxSpread, setMaxSpread] = useState<number>(50.0);
  const [seriesFilter, setSeriesFilter] = useState<string>("B");
  const [search, setSearch] = useState("");

  useEffect(() => {
    fetchScanner();
  }, [minYield, maxSpread, seriesFilter, search]);

  const fetchScanner = async () => {
    try {
      setLoading(true);
      const data = await api.getSeriesB({
        min_yield: minYield,
        max_spread_pct: maxSpread,
        series: seriesFilter,
        search: search || undefined,
      });
      setContracts(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 pb-12">
      {/* Title */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
            Series B Opportunity Scanner
            <span className="px-2 py-0.5 text-[10px] font-bold rounded bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
              Next 2 Calendar Months
            </span>
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Dedicated scanner for institutional Series B reverse-leg contracts with independent yield, spread & liquidity filters
          </p>
        </div>

        <a
          href={api.getReportDownloadUrl("series_b", "excel")}
          className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-[#121A2D] hover:bg-[#1A253D] text-slate-300 border border-[#1E293B] text-xs font-semibold transition"
        >
          <Download className="w-3.5 h-3.5" />
          <span>Export Series B Report</span>
        </a>
      </div>

      {/* Independent Dynamic Filters Header */}
      <div className="p-4 rounded-xl bg-[#0D1322] border border-[#1E293B] grid grid-cols-1 sm:grid-cols-4 gap-4">
        {/* Scrip Search */}
        <div>
          <label className="block text-[11px] font-medium text-slate-400 mb-1">Stock Symbol</label>
          <div className="relative">
            <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-slate-400" />
            <input
              type="text"
              placeholder="e.g. COFORGE, INFY..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full pl-8 pr-3 py-1.5 bg-[#080C16] border border-[#1E293B] rounded-lg text-xs text-white focus:outline-none focus:border-indigo-500"
            />
          </div>
        </div>

        {/* Contract Series Toggle */}
        <div>
          <label className="block text-[11px] font-medium text-slate-400 mb-1">Contract Series</label>
          <select
            value={seriesFilter}
            onChange={(e) => setSeriesFilter(e.target.value)}
            className="w-full bg-[#080C16] border border-[#1E293B] rounded-lg px-3 py-1.5 text-xs text-white font-medium focus:outline-none focus:border-indigo-500"
          >
            <option value="B">Series B Only (Priority)</option>
            <option value="A">Series A Only</option>
            <option value="ALL">All Series (A & B)</option>
          </select>
        </div>

        {/* Min Yield Filter */}
        <div>
          <div className="flex justify-between text-[11px] font-medium text-slate-400 mb-1">
            <span>Min. Annualised Yield:</span>
            <span className="font-mono text-indigo-400 font-bold">{minYield}%</span>
          </div>
          <input
            type="range"
            min="0"
            max="12"
            step="0.5"
            value={minYield}
            onChange={(e) => setMinYield(Number(e.target.value))}
            className="w-full accent-indigo-500 cursor-pointer"
          />
        </div>

        {/* Max Spread Filter */}
        <div>
          <div className="flex justify-between text-[11px] font-medium text-slate-400 mb-1">
            <span>Max. Bid-Offer Spread:</span>
            <span className="font-mono text-slate-200 font-bold">{maxSpread}%</span>
          </div>
          <input
            type="range"
            min="1"
            max="30"
            step="1"
            value={maxSpread}
            onChange={(e) => setMaxSpread(Number(e.target.value))}
            className="w-full accent-indigo-500 cursor-pointer"
          />
        </div>
      </div>

      {/* Series B Scanner Table */}
      <div className="rounded-xl bg-[#0D1322] border border-[#1E293B] overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#121A2D] text-slate-400 border-b border-[#1E293B]">
              <tr>
                <th className="px-4 py-3 font-medium">Scrip</th>
                <th className="px-4 py-3 font-medium">Month</th>
                <th className="px-4 py-3 font-medium">Series</th>
                <th className="px-4 py-3 font-medium">Expiry Date</th>
                <th className="px-4 py-3 font-medium text-right">Lending Fee</th>
                <th className="px-4 py-3 font-medium text-right">Best Bid</th>
                <th className="px-4 py-3 font-medium text-right">Best Offer</th>
                <th className="px-4 py-3 font-medium text-right">Underlying LTP</th>
                <th className="px-4 py-3 font-medium text-right text-indigo-400 font-bold">Ann. Yield</th>
                <th className="px-4 py-3 font-medium text-right">Liquidity</th>
                <th className="px-4 py-3 font-medium text-right bg-emerald-500/5">Client Lendable Shares</th>
                <th className="px-4 py-3 font-medium text-center">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1E293B]">
              {contracts.map((c) => (
                <tr key={c.contract_id} className="hover:bg-[#121A2D] transition">
                  <td className="px-4 py-3">
                    <div className="font-bold text-white font-mono text-sm">{c.symbol}</div>
                    {c.corporate_action_flag && (
                      <span className="inline-block mt-0.5 px-1.5 py-0.5 rounded bg-amber-500/15 text-amber-300 border border-amber-500/30 text-[9px] font-mono leading-tight max-w-[200px] truncate" title={c.corporate_action_flag}>
                        {c.corporate_action_flag}
                      </span>
                    )}
                  </td>
                  <td className="px-4 py-3 font-mono text-slate-300">{c.contract_month}</td>
                  <td className="px-4 py-3 font-mono">
                    <span className="px-1.5 py-0.5 rounded bg-indigo-500/10 text-indigo-300 border border-indigo-500/30 text-[10px] font-bold">
                      Series {c.contract_series}
                    </span>
                  </td>
                  <td className="px-4 py-3 font-mono text-slate-400">{c.expiry_date}</td>

                  <td className="px-4 py-3 text-right font-mono font-bold text-white">
                    ₹{c.lending_fee?.toFixed(2)}
                  </td>
                  <td className="px-4 py-3 text-right font-mono text-emerald-400">
                    ₹{c.best_bid_price?.toFixed(2)}
                  </td>
                  <td className="px-4 py-3 text-right font-mono text-rose-400">
                    ₹{c.best_offer_price?.toFixed(2)}
                  </td>

                  <td className="px-4 py-3 text-right font-mono text-slate-300">
                    ₹{c.underlying_ltp?.toFixed(2)}
                  </td>

                  {/* Annualised Yield */}
                  <td className="px-4 py-3 text-right font-mono font-extrabold text-indigo-400 text-sm">
                    {c.annualised_yield?.toFixed(2)}%
                  </td>

                  {/* Liquidity Score & Category */}
                  <td className="px-4 py-3 text-right font-mono">
                    <span
                      className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                        c.liquidity_category === "HIGH"
                          ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/20"
                          : c.liquidity_category === "MEDIUM"
                          ? "bg-indigo-500/10 text-indigo-400 border border-indigo-500/20"
                          : "bg-amber-500/10 text-amber-400 border border-amber-500/20"
                      }`}
                    >
                      {c.liquidity_score?.toFixed(0)}/100 ({c.liquidity_category})
                    </span>
                  </td>

                  {/* Client Holdings Match */}
                  <td className="px-4 py-3 text-right font-mono font-bold text-emerald-400 bg-emerald-500/5">
                    {c.total_eligible_client_shares > 0 ? (
                      <div>
                        <span>{formatNumber(c.total_eligible_client_shares)} shares</span>
                        <p className="text-[10px] text-slate-400 font-normal">
                          {c.matched_clients_count} clients hold
                        </p>
                      </div>
                    ) : (
                      <span className="text-slate-500 font-normal">0 shares</span>
                    )}
                  </td>

                  <td className="px-4 py-3 text-center">
                    <button
                      onClick={() => onOpenCalculator(c.symbol, c.lending_fee, c.underlying_ltp)}
                      className="px-2.5 py-1 rounded bg-indigo-600/10 text-indigo-400 hover:bg-indigo-600/20 border border-indigo-500/20 font-semibold text-[11px]"
                    >
                      Simulate Income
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
