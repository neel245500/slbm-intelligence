"use client";

import React, { useState, useEffect } from "react";
import {
  BellRing,
  Search,
  Filter,
  CheckCircle,
  Download,
  Send,
  ArrowUpRight,
  ArrowDownRight,
  AlertTriangle,
  Settings,
  Layers,
  Zap,
} from "lucide-react";
import { api } from "@/lib/api";
import { formatINR, formatNumber, formatPct, formatDate } from "@/lib/utils";

interface Props {
  selectedClientId: string;
}

export function AlertsView({ selectedClientId }: Props) {
  const [alerts, setAlerts] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [severityFilter, setSeverityFilter] = useState<string>("");
  const [search, setSearch] = useState("");
  const [showTelegramModal, setShowTelegramModal] = useState(false);

  // Telegram preferences state
  const [botToken, setBotToken] = useState("");
  const [chatId, setChatId] = useState("");
  const [telegramEnabled, setTelegramEnabled] = useState(false);
  const [minAlertLevel, setMinAlertLevel] = useState("LEVEL_1");

  useEffect(() => {
    fetchAlerts();
    fetchPrefs();
  }, [selectedClientId, severityFilter, search]);

  const fetchAlerts = async () => {
    try {
      setLoading(true);
      const data = await api.listAlerts({
        client_id: selectedClientId || undefined,
        severity: severityFilter || undefined,
      });
      setAlerts(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const fetchPrefs = async () => {
    try {
      const p = await api.getNotificationPreferences();
      setChatId(p.telegram_chat_id || "");
      setTelegramEnabled(p.telegram_enabled);
      setMinAlertLevel(p.min_alert_level || "LEVEL_1");
    } catch (e) {
      console.error(e);
    }
  };

  const handleMarkRead = async (id: string) => {
    try {
      await api.markAlertRead(id);
      setAlerts((prev) => prev.map((a) => (a.id === id ? { ...a, is_read: true } : a)));
    } catch (e) {
      console.error(e);
    }
  };

  const handleMarkAllRead = async () => {
    try {
      await api.markAllAlertsRead(selectedClientId || undefined);
      setAlerts((prev) => prev.map((a) => ({ ...a, is_read: true })));
    } catch (e) {
      console.error(e);
    }
  };

  const handleSaveTelegram = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.updateNotificationPreferences({
        telegram_bot_token: botToken || undefined,
        telegram_chat_id: chatId || undefined,
        telegram_enabled: telegramEnabled,
        min_alert_level: minAlertLevel,
      });
      setShowTelegramModal(false);
      alert("Telegram alert settings saved successfully.");
    } catch (err: any) {
      alert(err.message || "Failed to update notification preferences.");
    }
  };

  const filtered = alerts.filter(
    (a) =>
      !search ||
      a.symbol.toLowerCase().includes(search.toLowerCase()) ||
      a.client_name?.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="space-y-6 pb-12">
      {/* Title */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
            Underlying Price Movement & Alerts Center
            <span className="px-2 py-0.5 text-[10px] font-bold rounded bg-rose-500/10 text-rose-400 border border-rose-500/20">
              Surveillance Engine
            </span>
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            0.50% (Level 1), 1.00% (Level 2), and 2.00% (Level 3) real-time threshold detections with institutional orderbook context
          </p>
        </div>

        <div className="flex items-center space-x-2">
          <button
            onClick={() => setShowTelegramModal(true)}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-[#121A2D] hover:bg-[#1A253D] text-indigo-300 border border-[#1E293B] text-xs font-semibold transition"
          >
            <Send className="w-3.5 h-3.5" />
            <span>Telegram Bot Setup</span>
          </button>

          <button
            onClick={handleMarkAllRead}
            className="px-3 py-1.5 rounded-lg bg-[#121A2D] hover:bg-[#1A253D] text-slate-300 border border-[#1E293B] text-xs font-semibold transition"
          >
            Mark All Read
          </button>

          <a
            href={api.getAlertsExportUrl(selectedClientId || undefined)}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold transition shadow-glow"
          >
            <Download className="w-3.5 h-3.5" />
            <span>Export to Excel</span>
          </a>
        </div>
      </div>

      {/* Filter Tabs */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex items-center space-x-2">
          <button
            onClick={() => setSeverityFilter("")}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition ${
              severityFilter === ""
                ? "bg-indigo-600/20 text-indigo-300 border-indigo-500/40"
                : "bg-[#0D1322] text-slate-400 border-[#1E293B] hover:text-white"
            }`}
          >
            All Alerts ({alerts.length})
          </button>
          <button
            onClick={() => setSeverityFilter("LEVEL_1")}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition ${
              severityFilter === "LEVEL_1"
                ? "badge-level-1 font-bold"
                : "bg-[#0D1322] text-slate-400 border-[#1E293B] hover:text-white"
            }`}
          >
            Level 1 (≥ 0.50%)
          </button>
          <button
            onClick={() => setSeverityFilter("LEVEL_2")}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition ${
              severityFilter === "LEVEL_2"
                ? "badge-level-2 font-bold"
                : "bg-[#0D1322] text-slate-400 border-[#1E293B] hover:text-white"
            }`}
          >
            Level 2 (≥ 1.00%)
          </button>
          <button
            onClick={() => setSeverityFilter("LEVEL_3")}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition ${
              severityFilter === "LEVEL_3"
                ? "badge-level-3 font-bold"
                : "bg-[#0D1322] text-slate-400 border-[#1E293B] hover:text-white"
            }`}
          >
            Level 3 (≥ 2.00%)
          </button>
        </div>

        <div className="relative w-64">
          <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-slate-400" />
          <input
            type="text"
            placeholder="Search symbol, client..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-8 pr-3 py-1.5 bg-[#0D1322] border border-[#1E293B] rounded-lg text-xs text-white focus:outline-none focus:border-indigo-500"
          />
        </div>
      </div>

      {/* Alerts Feed */}
      <div className="space-y-3">
        {filtered.map((alert) => {
          const isUp = alert.movement_direction === "UP";
          return (
            <div
              key={alert.id}
              className={`rounded-xl border transition p-4 space-y-3 ${
                alert.is_read
                  ? "bg-[#0D1322]/60 border-[#1E293B] opacity-80"
                  : "bg-[#0D1322] border-indigo-500/30 shadow-lg"
              }`}
            >
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div className="flex items-center space-x-3">
                  <span
                    className={`px-2 py-0.5 rounded text-[10px] font-bold font-mono ${
                      alert.severity === "LEVEL_3"
                        ? "badge-level-3"
                        : alert.severity === "LEVEL_2"
                        ? "badge-level-2"
                        : "badge-level-1"
                    }`}
                  >
                    {alert.severity}
                  </span>

                  <span className="text-base font-extrabold text-white font-mono">{alert.symbol}</span>

                  <span
                    className={`inline-flex items-center space-x-0.5 text-xs font-mono font-bold ${
                      isUp ? "text-emerald-400" : "text-rose-400"
                    }`}
                  >
                    {isUp ? <ArrowUpRight className="w-4 h-4" /> : <ArrowDownRight className="w-4 h-4" />}
                    <span>{formatPct(alert.movement_pct)}</span>
                  </span>

                  <span className="text-xs text-slate-400">
                    ({alert.client_name} • {alert.client_code})
                  </span>
                </div>

                <div className="flex items-center space-x-3 text-xs">
                  <span className="text-slate-400 font-mono text-[11px]">{formatDate(alert.created_at)}</span>
                  {!alert.is_read && (
                    <button
                      onClick={() => handleMarkRead(alert.id)}
                      className="px-2 py-1 rounded bg-[#121A2D] hover:bg-slate-800 text-slate-300 text-[11px] font-medium border border-[#1E293B]"
                    >
                      Acknowledge
                    </button>
                  )}
                </div>
              </div>

              {/* Comprehensive Context Grid (As Required by Section 8) */}
              <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-2 pt-2 border-t border-[#1E293B]/60 text-xs">
                <div>
                  <span className="text-[10px] text-slate-400 uppercase">Underlying LTP</span>
                  <p className="font-mono font-bold text-white">₹{alert.current_underlying_ltp?.toFixed(2)}</p>
                </div>
                <div>
                  <span className="text-[10px] text-slate-400 uppercase">Prev. Close</span>
                  <p className="font-mono text-slate-300">₹{alert.prev_close?.toFixed(2)}</p>
                </div>
                <div>
                  <span className="text-[10px] text-slate-400 uppercase">Client Lendable Qty</span>
                  <p className="font-mono font-bold text-emerald-400">{formatNumber(alert.available_shares)}</p>
                </div>
                <div>
                  <span className="text-[10px] text-slate-400 uppercase">SLBM Lending Fee</span>
                  <p className="font-mono font-bold text-white">₹{alert.slbm_ltp?.toFixed(2)}</p>
                </div>
                <div>
                  <span className="text-[10px] text-slate-400 uppercase">Best Bid / Offer</span>
                  <p className="font-mono text-slate-300">
                    ₹{alert.best_bid?.toFixed(2)} / ₹{alert.best_offer?.toFixed(2)}
                  </p>
                </div>
                <div>
                  <span className="text-[10px] text-slate-400 uppercase">Annualised Yield</span>
                  <p className="font-mono font-extrabold text-indigo-400">{alert.annualised_yield?.toFixed(2)}%</p>
                </div>
                <div>
                  <span className="text-[10px] text-slate-400 uppercase">Liquidity Score</span>
                  <p className="font-mono text-cyan-400 font-bold">{alert.liquidity_score?.toFixed(0)}/100</p>
                </div>
                <div>
                  <span className="text-[10px] text-slate-400 uppercase">Series / Expiry</span>
                  <p className="font-mono text-slate-300">
                    {alert.contract_series} • {alert.contract_expiry || "Near"}
                  </p>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Telegram Configuration Modal */}
      {showTelegramModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4">
          <div className="w-full max-w-md bg-[#0D1322] border border-[#1E293B] rounded-xl shadow-2xl p-6 space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-[#1E293B]">
              <div className="flex items-center space-x-2 text-white">
                <Send className="w-4 h-4 text-indigo-400" />
                <h3 className="text-base font-bold">Telegram Alert Integration</h3>
              </div>
              <button onClick={() => setShowTelegramModal(false)} className="text-slate-400 hover:text-white">
                ✕
              </button>
            </div>

            <form onSubmit={handleSaveTelegram} className="space-y-4 text-xs">
              <div>
                <label className="block text-slate-400 mb-1">Telegram Bot Token</label>
                <input
                  type="password"
                  placeholder="e.g. 123456789:ABCdefGhIJKlmNoPQRsTUVwxyZ"
                  value={botToken}
                  onChange={(e) => setBotToken(e.target.value)}
                  className="w-full bg-[#080C16] border border-[#1E293B] rounded-lg px-3 py-2 text-white font-mono focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div>
                <label className="block text-slate-400 mb-1">Telegram Chat ID</label>
                <input
                  type="text"
                  placeholder="e.g. -1001928374829 or @your_channel"
                  value={chatId}
                  onChange={(e) => setChatId(e.target.value)}
                  className="w-full bg-[#080C16] border border-[#1E293B] rounded-lg px-3 py-2 text-white font-mono focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div>
                <label className="block text-slate-400 mb-1">Minimum Alert Severity Level</label>
                <select
                  value={minAlertLevel}
                  onChange={(e) => setMinAlertLevel(e.target.value)}
                  className="w-full bg-[#080C16] border border-[#1E293B] rounded-lg px-3 py-2 text-white focus:outline-none focus:border-indigo-500"
                >
                  <option value="LEVEL_1">Level 1 (All movements ≥ 0.50%)</option>
                  <option value="LEVEL_2">Level 2 (Significant movements ≥ 1.00%)</option>
                  <option value="LEVEL_3">Level 3 (Major spikes ≥ 2.00%)</option>
                </select>
              </div>

              <div className="flex items-center space-x-2 pt-2">
                <input
                  type="checkbox"
                  id="telegram-enabled"
                  checked={telegramEnabled}
                  onChange={(e) => setTelegramEnabled(e.target.checked)}
                  className="rounded border-[#1E293B] text-indigo-600 focus:ring-0"
                />
                <label htmlFor="telegram-enabled" className="text-slate-300 font-medium">
                  Enable Telegram Real-time Push Notifications
                </label>
              </div>

              <div className="flex justify-end space-x-2 pt-3 border-t border-[#1E293B]">
                <button
                  type="button"
                  onClick={() => setShowTelegramModal(false)}
                  className="px-4 py-2 rounded-lg bg-[#121A2D] text-slate-300 hover:text-white"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-semibold"
                >
                  Save Configuration
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
