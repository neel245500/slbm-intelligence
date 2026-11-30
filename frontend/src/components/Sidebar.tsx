"use client";

import React from "react";
import {
  LayoutDashboard,
  Users,
  UploadCloud,
  Layers,
  LineChart,
  Target,
  Zap,
  Activity,
  CalendarDays,
  BellRing,
  FileSpreadsheet,
  ShieldAlert,
  Settings,
  ChevronRight,
  LogOut,
  Building2,
  TrendingUp,
} from "lucide-react";
import { removeToken } from "@/lib/api";

export type NavTab =
  | "overview"
  | "clients"
  | "upload"
  | "holdings"
  | "market_watch"
  | "opportunity_scanner"
  | "series_b"
  | "liquidity"
  | "calendar"
  | "alerts"
  | "reports"
  | "users"
  | "settings";

interface Props {
  activeTab: NavTab;
  setActiveTab: (tab: NavTab) => void;
  currentUser: any;
  unreadAlertsCount: number;
}

export function Sidebar({ activeTab, setActiveTab, currentUser, unreadAlertsCount }: Props) {
  const navItems = [
    { id: "overview", label: "Overview", icon: LayoutDashboard },
    { id: "clients", label: "Clients", icon: Users },
    { id: "upload", label: "Portfolio Upload", icon: UploadCloud },
    { id: "holdings", label: "Holdings", icon: Layers },
    { id: "market_watch", label: "NSE SLBM Watch", icon: LineChart },
    { id: "opportunity_scanner", label: "Opportunity Scanner", icon: Target },
    { id: "series_b", label: "Series B Scanner", icon: Zap, badge: "2-Mo" },
    { id: "liquidity", label: "Liquidity Analyzer", icon: Activity },
    { id: "calendar", label: "Contract Calendar", icon: CalendarDays },
    { id: "alerts", label: "Alerts Center", icon: BellRing, count: unreadAlertsCount },
    { id: "reports", label: "Reports", icon: FileSpreadsheet },
    { id: "users", label: "User Management", icon: ShieldAlert, adminOnly: true },
    { id: "settings", label: "Settings", icon: Settings },
  ];

  const handleLogout = () => {
    removeToken();
    window.location.href = "/login";
  };

  return (
    <aside className="w-64 h-screen bg-[#080C16] border-r border-[#1E293B] flex flex-col justify-between shrink-0 select-none">
      {/* Brand Header */}
      <div>
        <div className="p-5 border-b border-[#1E293B] flex items-center space-x-3">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-indigo-500 via-indigo-600 to-blue-700 flex items-center justify-center text-white shadow-glow font-bold text-sm">
            <TrendingUp className="w-5 h-5 text-white" />
          </div>
          <div>
            <h1 className="text-sm font-bold tracking-tight text-white flex items-center gap-1.5">
              SLBM <span className="text-indigo-400 font-extrabold">INTELLIGENCE</span>
            </h1>
            <p className="text-[10px] text-slate-400 font-medium tracking-wide">
              Securities Lending Terminal
            </p>
          </div>
        </div>

        {/* Navigation List */}
        <nav className="p-3 space-y-1 overflow-y-auto max-h-[calc(100vh-210px)]">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;

            // Restrict admin items
            if (item.adminOnly && currentUser?.role !== "super_admin" && currentUser?.role !== "admin") {
              return null;
            }

            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id as NavTab)}
                className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-xs font-medium transition-all duration-150 ${
                  isActive
                    ? "bg-indigo-600/15 text-indigo-400 border border-indigo-500/30 font-semibold"
                    : "text-slate-400 hover:text-slate-200 hover:bg-[#121A2D]"
                }`}
              >
                <div className="flex items-center space-x-2.5">
                  <Icon className={`w-4 h-4 ${isActive ? "text-indigo-400" : "text-slate-400"}`} />
                  <span>{item.label}</span>
                </div>

                <div className="flex items-center space-x-1">
                  {item.badge && (
                    <span className="px-1.5 py-0.5 text-[9px] font-bold rounded bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
                      {item.badge}
                    </span>
                  )}
                  {item.count !== undefined && item.count > 0 && (
                    <span className="px-1.5 py-0.5 text-[10px] font-bold rounded-full bg-rose-500 text-white animate-pulse">
                      {item.count}
                    </span>
                  )}
                </div>
              </button>
            );
          })}
        </nav>
      </div>

      {/* User Footer */}
      <div className="p-3 border-t border-[#1E293B] bg-[#0A0F1D]">
        <div className="flex items-center justify-between p-2 rounded-lg bg-[#121A2D] border border-[#1E293B]">
          <div className="flex items-center space-x-2.5 overflow-hidden">
            <div className="w-8 h-8 rounded-full bg-indigo-900/60 border border-indigo-500/30 flex items-center justify-center text-xs font-bold text-indigo-300 shrink-0">
              {currentUser?.full_name?.charAt(0) || "U"}
            </div>
            <div className="overflow-hidden">
              <p className="text-xs font-medium text-white truncate">
                {currentUser?.full_name || "Institutional User"}
              </p>
              <p className="text-[10px] text-slate-400 capitalize truncate">
                {currentUser?.role?.replace("_", " ") || "Analyst"}
              </p>
            </div>
          </div>

          <button
            onClick={handleLogout}
            title="Log Out"
            className="p-1.5 rounded-lg text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 transition"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </div>
    </aside>
  );
}
