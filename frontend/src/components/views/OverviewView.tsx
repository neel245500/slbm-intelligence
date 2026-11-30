"use client";

import React, { useEffect, useState } from "react";
import {
  Users,
  Layers,
  PieChart as PieIcon,
  CheckCircle,
  TrendingUp,
  AlertTriangle,
  Zap,
  Activity,
  ArrowUpRight,
  ArrowDownRight,
  BarChart3,
} from "lucide-react";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import { api } from "@/lib/api";
import { formatINR, formatNumber, formatPct } from "@/lib/utils";

const PIE_COLORS = ["#6366F1", "#38BDF8", "#10B981", "#F59E0B", "#EC4899", "#8B5CF6"];

export function OverviewView({ onOpenCalculator, onNavigate }: { onOpenCalculator: (sym?: string, fee?: number, ltp?: number) => void; onNavigate: (tab: any) => void }) {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchDashboard(false);
    const interval = setInterval(() => fetchDashboard(true), 5000);
    return () => clearInterval(interval);
  }, []);

  const fetchDashboard = async (silent = false) => {
    try {
      if (!silent) setLoading(true);
      const res = await api.getDashboardOverview();
      setData(res);
    } catch (e) {
      console.error("Dashboard fetch error:", e);
    } finally {
      if (!silent) setLoading(false);
    }
  };

  if (loading || !data) {
    return (
      <div className="flex h-96 items-center justify-center">
        <div className="flex items-center space-x-3 text-slate-400">
          <div className="w-5 h-5 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin"></div>
          <span className="text-sm font-medium">Aggregating Institutional SLBM Metrics...</span>
        </div>
      </div>
    );
  }

  const { kpis, top_stocks, client_distribution, liquidity_distribution, recent_alerts, volume_trends } = data;

  return (
    <div className="space-y-6 pb-12">
      {/* Title */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
            SLBM Intelligence Dashboard
            <span className="px-2 py-0.5 text-[10px] font-bold rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              Live Monitoring
            </span>
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Institutional Securities Lending & Portfolio Opportunity Surveillance
          </p>
        </div>
      </div>

      {/* Top 7 Institutional KPI Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
        {/* Total Clients */}
        <div className="p-3.5 rounded-xl bg-[#0D1322] border border-[#1E293B]">
          <div className="flex items-center justify-between text-slate-400 mb-2">
            <span className="text-[11px] font-medium uppercase tracking-wider">Clients</span>
            <Users className="w-4 h-4 text-slate-400" />
          </div>
          <p className="text-xl font-bold text-white font-mono">{kpis.total_clients}</p>
          <p className="text-[10px] text-slate-400 mt-1">Segregated Portfolios</p>
        </div>

        {/* Total Portfolio Stocks */}
        <div className="p-3.5 rounded-xl bg-[#0D1322] border border-[#1E293B]">
          <div className="flex items-center justify-between text-slate-400 mb-2">
            <span className="text-[11px] font-medium uppercase tracking-wider">Portfolio Stocks</span>
            <Layers className="w-4 h-4 text-slate-400" />
          </div>
          <p className="text-xl font-bold text-white font-mono">{kpis.total_portfolio_stocks}</p>
          <p className="text-[10px] text-slate-400 mt-1">Unique Scrips Held</p>
        </div>

        {/* Total Shares Held */}
        <div className="p-3.5 rounded-xl bg-[#0D1322] border border-[#1E293B]">
          <div className="flex items-center justify-between text-slate-400 mb-2">
            <span className="text-[11px] font-medium uppercase tracking-wider">Total Shares</span>
            <PieIcon className="w-4 h-4 text-slate-400" />
          </div>
          <p className="text-xl font-bold text-white font-mono">{formatNumber(kpis.total_shares_held)}</p>
          <p className="text-[10px] text-emerald-400 mt-1 font-mono">
            {formatNumber(kpis.total_available_shares)} Lendable
          </p>
        </div>

        {/* SLBM Eligible Stocks */}
        <div className="p-3.5 rounded-xl bg-[#0D1322] border border-[#1E293B]">
          <div className="flex items-center justify-between text-slate-400 mb-2">
            <span className="text-[11px] font-medium uppercase tracking-wider">Eligible Stocks</span>
            <CheckCircle className="w-4 h-4 text-indigo-400" />
          </div>
          <p className="text-xl font-bold text-indigo-400 font-mono">{kpis.total_slbm_eligible_stocks}</p>
          <p className="text-[10px] text-slate-400 mt-1">NSE SLBM Approved</p>
        </div>

        {/* Active Opportunities */}
        <div className="p-3.5 rounded-xl bg-[#0D1322] border border-[#1E293B]">
          <div className="flex items-center justify-between text-slate-400 mb-2">
            <span className="text-[11px] font-medium uppercase tracking-wider">Opportunities</span>
            <Zap className="w-4 h-4 text-emerald-400" />
          </div>
          <p className="text-xl font-bold text-emerald-400 font-mono">{kpis.active_opportunities}</p>
          <p className="text-[10px] text-emerald-400 mt-1 font-mono">{kpis.series_b_opportunities} Series B</p>
        </div>

        {/* High Liquidity Stocks */}
        <div className="p-3.5 rounded-xl bg-[#0D1322] border border-[#1E293B]">
          <div className="flex items-center justify-between text-slate-400 mb-2">
            <span className="text-[11px] font-medium uppercase tracking-wider">High Liquidity</span>
            <Activity className="w-4 h-4 text-cyan-400" />
          </div>
          <p className="text-xl font-bold text-cyan-400 font-mono">{kpis.high_liquidity_stocks}</p>
          <p className="text-[10px] text-slate-400 mt-1">Score ≥ 80 / 100</p>
        </div>

        {/* Alerts Generated */}
        <div className="p-3.5 rounded-xl bg-[#0D1322] border border-[#1E293B]">
          <div className="flex items-center justify-between text-slate-400 mb-2">
            <span className="text-[11px] font-medium uppercase tracking-wider">Alerts</span>
            <AlertTriangle className="w-4 h-4 text-rose-400" />
          </div>
          <p className="text-xl font-bold text-rose-400 font-mono">{kpis.alerts_generated}</p>
          <p className="text-[10px] text-rose-400 mt-1 font-mono">
            {kpis.alerts_10_pct + kpis.alerts_20_pct} Significant
          </p>
        </div>
      </div>

      {/* Main Grid: Section A & B */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Section A: Portfolio Overview & Top Scrips */}
        <div className="lg:col-span-2 space-y-6">
          {/* Top Scrips Table */}
          <div className="rounded-xl bg-[#0D1322] border border-[#1E293B] overflow-hidden">
            <div className="px-5 py-4 border-b border-[#1E293B] flex items-center justify-between bg-[#121A2D]">
              <div>
                <h3 className="text-sm font-semibold text-white">Top Institutional Holdings</h3>
                <p className="text-[11px] text-slate-400">Largest client holdings across master database</p>
              </div>
              <button
                onClick={() => onNavigate("holdings")}
                className="text-xs text-indigo-400 hover:text-indigo-300 font-medium"
              >
                View All Holdings →
              </button>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-[#1E293B] text-slate-400 bg-[#080C16]">
                    <th className="px-5 py-3 font-medium">Symbol</th>
                    <th className="px-5 py-3 font-medium text-right">Aggregated Shares</th>
                    <th className="px-5 py-3 font-medium text-right">SLBM Eligibility</th>
                    <th className="px-5 py-3 font-medium text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#1E293B]">
                  {top_stocks.map((item: any, idx: number) => (
                    <tr key={idx} className="hover:bg-[#121A2D] transition">
                      <td className="px-5 py-3 font-bold text-white font-mono">{item.symbol}</td>
                      <td className="px-5 py-3 text-right font-mono text-slate-200">
                        {formatNumber(item.quantity)}
                      </td>
                      <td className="px-5 py-3 text-right">
                        <span className="px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 text-[10px] font-semibold">
                          NSE Approved
                        </span>
                      </td>
                      <td className="px-5 py-3 text-right">
                        <button
                          onClick={() => onOpenCalculator(item.symbol, 25.0, 2025.0)}
                          className="px-2.5 py-1 rounded bg-indigo-600/10 text-indigo-400 hover:bg-indigo-600/20 border border-indigo-500/20 font-medium text-[11px]"
                        >
                          Estimate Yield
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Volume & Yield Trends Chart */}
          <div className="rounded-xl bg-[#0D1322] border border-[#1E293B] p-5">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="text-sm font-semibold text-white">NSE SLBM Volume & Yield Trends</h3>
                <p className="text-[11px] text-slate-400">Institutional lending volume across Series A vs Series B</p>
              </div>
              <div className="flex items-center space-x-3 text-xs">
                <span className="flex items-center space-x-1">
                  <span className="w-2.5 h-2.5 rounded-full bg-indigo-500"></span>
                  <span className="text-slate-400">Series B Volume</span>
                </span>
                <span className="flex items-center space-x-1">
                  <span className="w-2.5 h-2.5 rounded-full bg-cyan-400"></span>
                  <span className="text-slate-400">Series A Volume</span>
                </span>
              </div>
            </div>

            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={volume_trends}>
                  <defs>
                    <linearGradient id="colorB" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#6366F1" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#6366F1" stopOpacity={0} />
                    </linearGradient>
                    <linearGradient id="colorA" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#38BDF8" stopOpacity={0.2} />
                      <stop offset="95%" stopColor="#38BDF8" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <XAxis dataKey="day" stroke="#475569" fontSize={11} tickLine={false} />
                  <YAxis stroke="#475569" fontSize={11} tickLine={false} tickFormatter={(v) => `${v / 1000}k`} />
                  <Tooltip
                    contentStyle={{ backgroundColor: "#0D1322", borderColor: "#1E293B", borderRadius: "8px", fontSize: "12px" }}
                  />
                  <Area type="monotone" dataKey="series_b_volume" stroke="#6366F1" fillOpacity={1} fill="url(#colorB)" strokeWidth={2} />
                  <Area type="monotone" dataKey="series_a_volume" stroke="#38BDF8" fillOpacity={1} fill="url(#colorA)" strokeWidth={2} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        {/* Section B & C: Distribution & Recent Alerts */}
        <div className="space-y-6">
          {/* Client Portfolio Distribution Donut */}
          <div className="rounded-xl bg-[#0D1322] border border-[#1E293B] p-5">
            <h3 className="text-sm font-semibold text-white mb-1">Client Portfolio Allocation</h3>
            <p className="text-[11px] text-slate-400 mb-4">Relative share distribution by institutional client</p>

            <div className="h-52 w-full flex items-center justify-center">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={client_distribution}
                    dataKey="quantity"
                    nameKey="client_code"
                    cx="50%"
                    cy="50%"
                    innerRadius={50}
                    outerRadius={80}
                    paddingAngle={3}
                  >
                    {client_distribution.map((_: any, index: number) => (
                      <Cell key={`cell-${index}`} fill={PIE_COLORS[index % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{ backgroundColor: "#0D1322", borderColor: "#1E293B", borderRadius: "8px", fontSize: "12px" }}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>

            <div className="mt-2 space-y-1.5">
              {client_distribution.map((c: any, idx: number) => (
                <div key={idx} className="flex items-center justify-between text-xs">
                  <div className="flex items-center space-x-2">
                    <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: PIE_COLORS[idx % PIE_COLORS.length] }}></span>
                    <span className="text-slate-300 font-medium">{c.client_code}</span>
                  </div>
                  <span className="font-mono text-slate-400">{formatNumber(c.quantity)} shares</span>
                </div>
              ))}
            </div>
          </div>

          {/* Section B: Underlying Movement Alerts feed */}
          <div className="rounded-xl bg-[#0D1322] border border-[#1E293B] overflow-hidden">
            <div className="px-5 py-4 border-b border-[#1E293B] flex items-center justify-between bg-[#121A2D]">
              <div>
                <h3 className="text-sm font-semibold text-white">Underlying Price Movements</h3>
                <p className="text-[11px] text-slate-400">0.5%, 1.0%, 2.0% threshold detections</p>
              </div>
              <button
                onClick={() => onNavigate("alerts")}
                className="text-xs text-indigo-400 hover:text-indigo-300 font-medium"
              >
                Alert Center →
              </button>
            </div>

            <div className="divide-y divide-[#1E293B] max-h-96 overflow-y-auto">
              {recent_alerts.map((alert: any) => {
                const isUp = alert.movement_direction === "UP";
                return (
                  <div key={alert.id} className="p-3.5 hover:bg-[#121A2D] transition space-y-1.5">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center space-x-2">
                        <span
                          className={`px-1.5 py-0.5 rounded text-[10px] font-bold font-mono ${
                            alert.severity === "LEVEL_3"
                              ? "badge-level-3"
                              : alert.severity === "LEVEL_2"
                              ? "badge-level-2"
                              : "badge-level-1"
                          }`}
                        >
                          {alert.severity}
                        </span>
                        <span className="font-bold text-white font-mono text-xs">{alert.symbol}</span>
                      </div>

                      <div className="flex items-center space-x-1 font-mono text-xs font-semibold">
                        {isUp ? (
                          <span className="text-emerald-400 flex items-center">
                            <ArrowUpRight className="w-3.5 h-3.5" />+{alert.movement_pct}%
                          </span>
                        ) : (
                          <span className="text-rose-400 flex items-center">
                            <ArrowDownRight className="w-3.5 h-3.5" />
                            {alert.movement_pct}%
                          </span>
                        )}
                      </div>
                    </div>

                    <div className="flex items-center justify-between text-[11px] text-slate-400">
                      <span>{alert.client_name}</span>
                      <span className="font-mono text-slate-300">₹{alert.current_ltp?.toFixed(2)}</span>
                    </div>

                    <div className="flex items-center justify-between text-[10px] text-slate-400 pt-1 border-t border-[#1E293B]/60">
                      <span>SLBM Yield: <b className="text-indigo-400 font-mono">{alert.annualised_yield?.toFixed(2)}%</b></span>
                      <span>Lending Fee: <b className="text-white font-mono">₹{alert.slbm_ltp?.toFixed(2)}</b></span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
