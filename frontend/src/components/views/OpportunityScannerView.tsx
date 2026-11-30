"use client";

import React, { useState, useEffect } from "react";
import {
  Target,
  Search,
  Filter,
  Calculator,
  Download,
  Zap,
  CheckCircle,
  AlertCircle,
  Building,
  Layers,
} from "lucide-react";
import { api } from "@/lib/api";
import { formatINR, formatNumber, formatPct } from "@/lib/utils";

interface Props {
  selectedClientId: string;
  onOpenCalculator: (sym?: string, fee?: number, ltp?: number) => void;
}

export function OpportunityScannerView({ selectedClientId, onOpenCalculator }: Props) {
  const [opportunities, setOpportunities] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [seriesFilter, setSeriesFilter] = useState<string>("");
  const [minYield, setMinYield] = useState<number>(0);

  useEffect(() => {
    fetchOpportunities();
  }, [selectedClientId, search, seriesFilter, minYield]);

  const fetchOpportunities = async () => {
    try {
      setLoading(true);
      const data = await api.scanOpportunities({
        client_id: selectedClientId || undefined,
        search: search || undefined,
        series: seriesFilter || undefined,
        min_yield: minYield > 0 ? minYield : undefined,
      });
      setOpportunities(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const totalGrossEstimate = opportunities.reduce((acc, o) => acc + (o.expected_gross_income || 0), 0);
  const totalNetEstimate = opportunities.reduce((acc, o) => acc + (o.estimated_net_income || 0), 0);

  return (
    <div className="space-y-6 pb-12">
      {/* Title */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
            Client Opportunity Matcher
            <span className="px-2 py-0.5 text-[10px] font-bold rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              Cross-Sectional Match
            </span>
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Cross-referencing client free inventory against active NSE SLBM orderbooks with strict lending limits
          </p>
        </div>

        <a
          href={api.getReportDownloadUrl("client_opportunity", "excel", selectedClientId || undefined)}
          className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-[#121A2D] hover:bg-[#1A253D] text-slate-300 border border-[#1E293B] text-xs font-semibold transition"
        >
          <Download className="w-3.5 h-3.5" />
          <span>Export Opportunities</span>
        </a>
      </div>

      {/* Aggregate Opportunities Potential */}
      <div className="grid grid-cols-1 sm:grid-cols-4 gap-3">
        <div className="p-4 rounded-xl bg-[#0D1322] border border-[#1E293B]">
          <span className="text-[11px] text-slate-400 uppercase font-medium">Matched Opportunities</span>
          <p className="text-xl font-bold font-mono text-white mt-1">{opportunities.length} Matches</p>
        </div>
        <div className="p-4 rounded-xl bg-[#0D1322] border border-[#1E293B]">
          <span className="text-[11px] text-slate-400 uppercase font-medium">Potential Gross Income</span>
          <p className="text-xl font-bold font-mono text-emerald-400 mt-1">{formatINR(totalGrossEstimate)}</p>
        </div>
        <div className="p-4 rounded-xl bg-[#0D1322] border border-[#1E293B]">
          <span className="text-[11px] text-slate-400 uppercase font-medium">Estimated Net Return</span>
          <p className="text-xl font-bold font-mono text-indigo-400 mt-1">{formatINR(totalNetEstimate)}</p>
        </div>
        <div className="p-4 rounded-xl bg-[#0D1322] border border-[#1E293B]">
          <span className="text-[11px] text-slate-400 uppercase font-medium">Lending Limit Guard</span>
          <p className="text-xs text-emerald-400 mt-1 font-semibold flex items-center gap-1">
            <CheckCircle className="w-3.5 h-3.5" /> 100% Capped by Available Shares
          </p>
        </div>
      </div>

      {/* Search & Filters */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex items-center space-x-3">
          <div className="relative w-64 sm:w-80">
            <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-400" />
            <input
              type="text"
              placeholder="Filter by symbol, client code..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full pl-9 pr-3 py-2 bg-[#0D1322] border border-[#1E293B] rounded-lg text-xs text-white placeholder-slate-400 focus:outline-none focus:border-indigo-500"
            />
          </div>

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
      </div>

      {/* Opportunity Table */}
      <div className="rounded-xl bg-[#0D1322] border border-[#1E293B] overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#121A2D] text-slate-400 border-b border-[#1E293B]">
              <tr>
                <th className="px-4 py-3 font-medium">Client</th>
                <th className="px-4 py-3 font-medium">Scrip</th>
                <th className="px-4 py-3 font-medium">Series</th>
                <th className="px-4 py-3 font-medium">Expiry</th>
                <th className="px-4 py-3 font-medium text-right">Available Shares</th>
                <th className="px-4 py-3 font-medium text-right bg-indigo-500/10 text-indigo-300 font-bold">
                  Suggested Lending Qty
                </th>
                <th className="px-4 py-3 font-medium text-right text-emerald-400 font-bold">Best Bid Price</th>
                <th className="px-4 py-3 font-medium text-right">Underlying LTP</th>
                <th className="px-4 py-3 font-medium text-right text-indigo-400 font-bold">Ann. Yield</th>
                <th className="px-4 py-3 font-medium text-right text-emerald-400">Est. Gross Income</th>
                <th className="px-4 py-3 font-medium text-right">Est. Net Return</th>
                <th className="px-4 py-3 font-medium text-right">Liquidity</th>
                <th className="px-4 py-3 font-medium text-center">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1E293B]">
              {opportunities.map((opp) => (
                <tr key={opp.id} className="hover:bg-[#121A2D] transition">
                  <td className="px-4 py-3 font-mono">
                    <span className="font-bold text-white">{opp.client_code}</span>
                    <p className="text-[10px] text-slate-400 truncate max-w-[120px]">{opp.client_name}</p>
                  </td>
                  <td className="px-4 py-3 font-bold text-white font-mono text-sm">{opp.symbol}</td>
                  <td className="px-4 py-3 font-mono">
                    <span className="px-1.5 py-0.5 rounded bg-indigo-500/10 text-indigo-300 border border-indigo-500/30 text-[10px] font-bold">
                      {opp.contract_series}
                    </span>
                  </td>
                  <td className="px-4 py-3 font-mono text-slate-400 text-[11px]">{opp.expiry_date}</td>

                  {/* Available vs Suggested */}
                  <td className="px-4 py-3 text-right font-mono text-slate-300">
                    {formatNumber(opp.client_available_qty)}
                  </td>
                  <td className="px-4 py-3 text-right font-mono font-bold text-indigo-300 bg-indigo-500/10 text-sm">
                    {formatNumber(opp.suggested_lending_qty)}
                  </td>

                  {/* Bids */}
                  <td className="px-4 py-3 text-right font-mono font-bold text-emerald-400">
                    ₹{opp.best_bid_price?.toFixed(2)}
                  </td>
                  <td className="px-4 py-3 text-right font-mono text-slate-300">
                    ₹{opp.underlying_ltp?.toFixed(2)}
                  </td>

                  {/* Yield */}
                  <td className="px-4 py-3 text-right font-mono font-extrabold text-indigo-400 text-sm">
                    {opp.annualised_yield?.toFixed(2)}%
                  </td>

                  {/* Incomes */}
                  <td className="px-4 py-3 text-right font-mono font-bold text-emerald-400">
                    {formatINR(opp.expected_gross_income)}
                  </td>
                  <td className="px-4 py-3 text-right font-mono text-slate-200">
                    {formatINR(opp.estimated_net_income)}
                  </td>

                  {/* Liquidity */}
                  <td className="px-4 py-3 text-right font-mono">
                    <span
                      className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                        opp.liquidity_category === "HIGH"
                          ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/20"
                          : "bg-indigo-500/10 text-indigo-400 border border-indigo-500/20"
                      }`}
                    >
                      {opp.liquidity_score?.toFixed(0)} ({opp.liquidity_category})
                    </span>
                  </td>

                  <td className="px-4 py-3 text-center">
                    <button
                      onClick={() => onOpenCalculator(opp.symbol, opp.lending_fee, opp.underlying_ltp)}
                      className="p-1.5 rounded-lg bg-indigo-600/10 text-indigo-400 hover:bg-indigo-600/20 border border-indigo-500/20 transition"
                      title="Simulate Lending Return"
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
