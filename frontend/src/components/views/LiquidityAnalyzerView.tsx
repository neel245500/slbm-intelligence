"use client";

import React, { useState, useEffect } from "react";
import {
  Activity,
  Search,
  Filter,
  Layers,
  ArrowRight,
  TrendingUp,
  Percent,
  BarChart2,
  PieChart,
  ShieldCheck,
  CheckCircle2,
} from "lucide-react";
import { api } from "@/lib/api";
import { formatNumber, formatPct } from "@/lib/utils";

export function LiquidityAnalyzerView() {
  const [liquidityList, setLiquidityList] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedStock, setSelectedStock] = useState<any>(null);
  const [categoryFilter, setCategoryFilter] = useState<string>("");
  const [search, setSearch] = useState("");

  useEffect(() => {
    fetchLiquidity();
  }, [categoryFilter]);

  const fetchLiquidity = async () => {
    try {
      setLoading(true);
      const data = await api.listLiquidity({
        category: categoryFilter || undefined,
      });
      setLiquidityList(data);
      if (data.length > 0 && !selectedStock) {
        setSelectedStock(data[0]);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const filtered = liquidityList.filter(
    (item) => !search || item.symbol.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="space-y-6 pb-12">
      {/* Title */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
            Explainable Liquidity Analyzer
            <span className="px-2 py-0.5 text-[10px] font-bold rounded bg-cyan-500/10 text-cyan-400 border border-cyan-500/20">
              8-Factor Scoring Engine
            </span>
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Transparent institutional scoring (0–100) analyzing depth, spread tightness, open positions & cash market volume
          </p>
        </div>
      </div>

      {/* Category Classification Tabs */}
      <div className="flex items-center space-x-2">
        <button
          onClick={() => setCategoryFilter("")}
          className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition ${
            categoryFilter === ""
              ? "bg-indigo-600/20 text-indigo-300 border-indigo-500/40"
              : "bg-[#0D1322] text-slate-400 border-[#1E293B] hover:text-white"
          }`}
        >
          All Categories
        </button>
        <button
          onClick={() => setCategoryFilter("HIGH")}
          className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition ${
            categoryFilter === "HIGH"
              ? "bg-emerald-500/20 text-emerald-400 border-emerald-500/40"
              : "bg-[#0D1322] text-slate-400 border-[#1E293B] hover:text-white"
          }`}
        >
          High Liquidity (80–100)
        </button>
        <button
          onClick={() => setCategoryFilter("MEDIUM")}
          className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition ${
            categoryFilter === "MEDIUM"
              ? "bg-indigo-500/20 text-indigo-400 border-indigo-500/40"
              : "bg-[#0D1322] text-slate-400 border-[#1E293B] hover:text-white"
          }`}
        >
          Medium Liquidity (50–79)
        </button>
        <button
          onClick={() => setCategoryFilter("LOW")}
          className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition ${
            categoryFilter === "LOW"
              ? "bg-amber-500/20 text-amber-400 border-amber-500/40"
              : "bg-[#0D1322] text-slate-400 border-[#1E293B] hover:text-white"
          }`}
        >
          Low Liquidity (0–49)
        </button>
      </div>

      {/* Main Grid: Left Table, Right Factor Breakdown */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Securities Liquidity List */}
        <div className="lg:col-span-2 rounded-xl bg-[#0D1322] border border-[#1E293B] overflow-hidden">
          <div className="p-4 border-b border-[#1E293B] bg-[#121A2D] flex items-center justify-between">
            <h3 className="text-sm font-semibold text-white">Scrip Liquidity Rankings</h3>
            <div className="relative w-48">
              <Search className="w-3.5 h-3.5 absolute left-2.5 top-2 text-slate-400" />
              <input
                type="text"
                placeholder="Search..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="w-full pl-7 pr-2 py-1 bg-[#080C16] border border-[#1E293B] rounded text-xs text-white focus:outline-none"
              />
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#080C16] text-slate-400 border-b border-[#1E293B]">
                <tr>
                  <th className="px-4 py-3 font-medium">Symbol</th>
                  <th className="px-4 py-3 font-medium text-center">Score (0–100)</th>
                  <th className="px-4 py-3 font-medium">Category</th>
                  <th className="px-4 py-3 font-medium text-right">Bid Depth</th>
                  <th className="px-4 py-3 font-medium text-right">Spread (%)</th>
                  <th className="px-4 py-3 font-medium text-right">Volume</th>
                  <th className="px-4 py-3 font-medium text-center">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1E293B]">
                {filtered.map((item) => {
                  const isSelected = selectedStock?.symbol === item.symbol;
                  return (
                    <tr
                      key={item.symbol}
                      onClick={() => setSelectedStock(item)}
                      className={`cursor-pointer transition ${
                        isSelected ? "bg-indigo-600/15" : "hover:bg-[#121A2D]"
                      }`}
                    >
                      <td className="px-4 py-3 font-bold text-white font-mono text-sm">{item.symbol}</td>
                      <td className="px-4 py-3 text-center">
                        <div className="inline-flex items-center space-x-1 font-mono font-extrabold text-sm">
                          <span
                            className={
                              item.category === "HIGH"
                                ? "text-emerald-400"
                                : item.category === "MEDIUM"
                                ? "text-indigo-400"
                                : "text-amber-400"
                            }
                          >
                            {item.liquidity_score?.toFixed(0)}
                          </span>
                          <span className="text-slate-500 text-[10px]">/100</span>
                        </div>
                      </td>
                      <td className="px-4 py-3">
                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-bold font-mono ${
                            item.category === "HIGH"
                              ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/20"
                              : item.category === "MEDIUM"
                              ? "bg-indigo-500/10 text-indigo-400 border border-indigo-500/20"
                              : "bg-amber-500/10 text-amber-400 border border-amber-500/20"
                          }`}
                        >
                          {item.category}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-right font-mono text-slate-300">
                        {formatNumber(item.best_bid_qty)}
                      </td>
                      <td className="px-4 py-3 text-right font-mono text-slate-400">
                        {item.spread_pct?.toFixed(2)}%
                      </td>
                      <td className="px-4 py-3 text-right font-mono text-slate-400">
                        {formatNumber(item.volume)}
                      </td>
                      <td className="px-4 py-3 text-center">
                        <button
                          onClick={() => setSelectedStock(item)}
                          className="px-2 py-1 rounded bg-[#121A2D] text-indigo-400 hover:bg-indigo-600/20 text-[10px] font-semibold border border-[#1E293B]"
                        >
                          Breakdown →
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>

        {/* Right: Selected Scrip Factor Breakdown Card */}
        {selectedStock && (
          <div className="rounded-xl bg-[#0D1322] border border-[#1E293B] p-5 space-y-5">
            <div className="flex items-center justify-between pb-3 border-b border-[#1E293B]">
              <div>
                <span className="text-[10px] text-slate-400 uppercase font-semibold">
                  Scrip Analysis
                </span>
                <h3 className="text-lg font-bold text-white font-mono">{selectedStock.symbol}</h3>
              </div>

              <div className="text-right">
                <span className="text-[10px] text-slate-400 uppercase font-semibold">Overall Score</span>
                <p
                  className={`text-2xl font-black font-mono ${
                    selectedStock.category === "HIGH"
                      ? "text-emerald-400"
                      : selectedStock.category === "MEDIUM"
                      ? "text-indigo-400"
                      : "text-amber-400"
                  }`}
                >
                  {selectedStock.liquidity_score?.toFixed(0)}
                  <span className="text-xs text-slate-500">/100</span>
                </p>
              </div>
            </div>

            {/* Sub-scores */}
            <div className="grid grid-cols-3 gap-2 text-center">
              <div className="p-2.5 rounded-lg bg-[#080C16] border border-[#1E293B]">
                <span className="text-[10px] text-slate-400 uppercase">Demand Strength</span>
                <p className="text-sm font-bold font-mono text-emerald-400 mt-0.5">
                  {selectedStock.demand_strength?.toFixed(0)}%
                </p>
              </div>
              <div className="p-2.5 rounded-lg bg-[#080C16] border border-[#1E293B]">
                <span className="text-[10px] text-slate-400 uppercase">Supply Strength</span>
                <p className="text-sm font-bold font-mono text-slate-200 mt-0.5">
                  {selectedStock.supply_strength?.toFixed(0)}%
                </p>
              </div>
              <div className="p-2.5 rounded-lg bg-[#080C16] border border-[#1E293B]">
                <span className="text-[10px] text-slate-400 uppercase">Spread Quality</span>
                <p className="text-sm font-bold font-mono text-indigo-400 mt-0.5">
                  {selectedStock.spread_quality?.toFixed(0)}%
                </p>
              </div>
            </div>

            {/* 8 Factors Explainability Breakdown */}
            <div className="space-y-3">
              <h4 className="text-xs font-semibold text-white uppercase tracking-wider">
                Factor Weight Breakdown
              </h4>

              {selectedStock.factors &&
                Object.entries(selectedStock.factors).map(([factorKey, f]: any) => (
                  <div key={factorKey} className="space-y-1">
                    <div className="flex justify-between text-xs">
                      <span className="text-slate-400 capitalize">
                        {factorKey.replace("_", " ")} ({(f.weight * 100).toFixed(0)}% wt)
                      </span>
                      <span className="font-mono font-bold text-slate-200">
                        {f.score?.toFixed(0)}/100
                      </span>
                    </div>
                    <div className="w-full bg-[#121A2D] h-1.5 rounded-full overflow-hidden">
                      <div
                        className="bg-indigo-500 h-full rounded-full transition-all duration-300"
                        style={{ width: `${Math.min(100, f.score)}%` }}
                      ></div>
                    </div>
                  </div>
                ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
