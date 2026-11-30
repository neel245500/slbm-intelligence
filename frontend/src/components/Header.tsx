"use client";

import React, { useState, useEffect } from "react";
import {
  Bell,
  Calculator,
  RefreshCw,
  Search,
  Wifi,
  WifiOff,
  Filter,
  CheckCircle2,
  ExternalLink,
} from "lucide-react";
import { api } from "@/lib/api";

interface Props {
  onOpenCalculator: () => void;
  selectedClientId: string;
  setSelectedClientId: (id: string) => void;
  clients: any[];
  unreadAlertsCount: number;
  onNavigateToAlerts: () => void;
}

export function Header({
  onOpenCalculator,
  selectedClientId,
  setSelectedClientId,
  clients,
  unreadAlertsCount,
  onNavigateToAlerts,
}: Props) {
  const [freshness, setFreshness] = useState<any>(null);
  const [refreshing, setRefreshing] = useState(false);

  const fetchFreshness = async () => {
    try {
      const data = await api.getFreshness();
      setFreshness(data);
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    fetchFreshness();
    const interval = setInterval(fetchFreshness, 15000);
    return () => clearInterval(interval);
  }, []);

  const handleManualRefresh = async () => {
    setRefreshing(true);
    await fetchFreshness();
    setTimeout(() => setRefreshing(false), 800);
  };

  return (
    <header className="h-14 border-b border-[#1E293B] bg-[#0A0F1D]/80 backdrop-blur px-6 flex items-center justify-between z-20 shrink-0">
      {/* Left: Client Scope Selector & Terminal Freshness */}
      <div className="flex items-center space-x-4">
        {/* Client quick filter */}
        <div className="flex items-center space-x-2 bg-[#121A2D] border border-[#1E293B] rounded-lg px-2.5 py-1.5 text-xs">
          <Filter className="w-3.5 h-3.5 text-slate-400" />
          <span className="text-slate-400 font-medium">Client Scope:</span>
          <select
            value={selectedClientId}
            onChange={(e) => setSelectedClientId(e.target.value)}
            className="bg-transparent text-white font-medium focus:outline-none cursor-pointer"
          >
            <option value="" className="bg-[#0D1322] text-white">
              All Clients (Consolidated)
            </option>
            {clients.map((c) => (
              <option key={c.id} value={c.id} className="bg-[#0D1322] text-white">
                {c.client_code} — {c.name}
              </option>
            ))}
          </select>
        </div>

        {/* NSE Market Status indicator */}
        <div className="hidden md:flex items-center space-x-2 text-xs bg-[#0D1322] border border-[#1E293B] rounded-lg px-2.5 py-1.5">
          <span className="relative flex h-2 w-2">
            <span
              className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 ${
                freshness?.status === "FRESH" ? "bg-emerald-400" : "bg-amber-400"
              }`}
            ></span>
            <span
              className={`relative inline-flex rounded-full h-2 w-2 ${
                freshness?.status === "FRESH" ? "bg-emerald-500" : "bg-amber-500"
              }`}
            ></span>
          </span>
          <span className="text-slate-400">NSE SLBM Data:</span>
          <span className="font-mono font-semibold text-slate-200">
            {freshness?.status || "CONNECTED"}
          </span>
          {freshness?.seconds_ago !== null && freshness?.seconds_ago !== undefined && (
            <span className="text-[10px] text-slate-400 font-mono">
              ({freshness.seconds_ago}s ago)
            </span>
          )}
        </div>
      </div>

      {/* Right Actions */}
      <div className="flex items-center space-x-3">
        {/* Refresh button */}
        <button
          onClick={handleManualRefresh}
          title="Refresh Market Watch"
          className="p-2 rounded-lg bg-[#121A2D] border border-[#1E293B] text-slate-300 hover:text-white hover:bg-slate-800 transition"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${refreshing ? "animate-spin text-indigo-400" : ""}`} />
        </button>

        {/* Lending Calculator trigger button */}
        <button
          onClick={onOpenCalculator}
          className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-indigo-600/20 border border-indigo-500/30 text-indigo-300 hover:bg-indigo-600/30 text-xs font-semibold transition"
        >
          <Calculator className="w-3.5 h-3.5" />
          <span>Yield Calculator</span>
        </button>

        {/* Alert Notification bell */}
        <button
          onClick={onNavigateToAlerts}
          className="relative p-2 rounded-lg bg-[#121A2D] border border-[#1E293B] text-slate-300 hover:text-white hover:bg-slate-800 transition"
        >
          <Bell className="w-4 h-4" />
          {unreadAlertsCount > 0 && (
            <span className="absolute -top-1 -right-1 flex h-4 w-4 items-center justify-center rounded-full bg-rose-500 text-[10px] font-bold text-white shadow">
              {unreadAlertsCount}
            </span>
          )}
        </button>
      </div>
    </header>
  );
}
