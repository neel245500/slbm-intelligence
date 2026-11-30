"use client";

import React, { useState, useEffect } from "react";
import {
  Layers,
  Search,
  Filter,
  ArrowUpRight,
  ArrowDownRight,
  Calculator,
  Download,
  ShieldCheck,
  CheckCircle2,
  Plus,
  Edit2,
  Trash2,
  X,
  AlertTriangle,
  RotateCcw,
} from "lucide-react";
import { api } from "@/lib/api";
import { formatINR, formatNumber, formatPct } from "@/lib/utils";

interface Props {
  selectedClientId: string;
  onOpenCalculator: (sym?: string, fee?: number, ltp?: number) => void;
}

export function HoldingsView({ selectedClientId, onOpenCalculator }: Props) {
  const [holdings, setHoldings] = useState<any[]>([]);
  const [clients, setClients] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");

  // Modals
  const [showAddModal, setShowAddModal] = useState(false);
  const [showEditModal, setShowEditModal] = useState(false);
  const [showPurgeModal, setShowPurgeModal] = useState(false);
  const [editingHolding, setEditingHolding] = useState<any>(null);

  // Form State
  const [formData, setFormData] = useState({
    client_id: "",
    symbol: "",
    isin: "",
    quantity: 1000,
    available_quantity: 1000,
    average_purchase_price: 100.0,
  });

  const [saving, setSaving] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");

  useEffect(() => {
    fetchHoldings();
    fetchClients();
  }, [selectedClientId, search]);

  const fetchHoldings = async () => {
    try {
      setLoading(true);
      const data = await api.listHoldings({
        client_id: selectedClientId || undefined,
        search: search || undefined,
      });
      setHoldings(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const fetchClients = async () => {
    try {
      const data = await api.listClients();
      setClients(data);
      if (data.length > 0 && !formData.client_id) {
        setFormData((prev) => ({ ...prev, client_id: selectedClientId || data[0].id }));
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handleOpenAdd = () => {
    setErrorMsg("");
    setFormData({
      client_id: selectedClientId || (clients[0]?.id || ""),
      symbol: "",
      isin: "",
      quantity: 1000,
      available_quantity: 1000,
      average_purchase_price: 100.0,
    });
    setShowAddModal(true);
  };

  const handleOpenEdit = (h: any) => {
    setErrorMsg("");
    setEditingHolding(h);
    setFormData({
      client_id: h.client_id,
      symbol: h.symbol,
      isin: h.isin || "",
      quantity: h.quantity,
      available_quantity: h.available_quantity,
      average_purchase_price: h.average_purchase_price || 0.0,
    });
    setShowEditModal(true);
  };

  const handleAddSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!formData.client_id) {
      setErrorMsg("Please select a client.");
      return;
    }
    if (!formData.symbol.trim()) {
      setErrorMsg("Stock symbol is required.");
      return;
    }
    if (Number(formData.available_quantity) > Number(formData.quantity)) {
      setErrorMsg("Available shares for lending cannot exceed total shares held.");
      return;
    }

    try {
      setSaving(true);
      setErrorMsg("");
      await api.addHolding({
        client_id: formData.client_id,
        symbol: formData.symbol.trim().toUpperCase(),
        isin: formData.isin.trim() || undefined,
        quantity: Number(formData.quantity),
        available_quantity: Number(formData.available_quantity),
        average_purchase_price: Number(formData.average_purchase_price),
      });
      setShowAddModal(false);
      await fetchHoldings();
    } catch (err: any) {
      setErrorMsg(err.message || "Failed to add holding.");
    } finally {
      setSaving(false);
    }
  };

  const handleEditSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingHolding) return;
    if (Number(formData.available_quantity) > Number(formData.quantity)) {
      setErrorMsg("Available shares for lending cannot exceed total shares held.");
      return;
    }

    try {
      setSaving(true);
      setErrorMsg("");
      await api.updateHolding(editingHolding.id, {
        quantity: Number(formData.quantity),
        available_quantity: Number(formData.available_quantity),
        average_purchase_price: Number(formData.average_purchase_price),
        isin: formData.isin.trim() || undefined,
      });
      setShowEditModal(false);
      setEditingHolding(null);
      await fetchHoldings();
    } catch (err: any) {
      setErrorMsg(err.message || "Failed to update holding.");
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteHolding = async (id: string, symbol: string) => {
    if (!confirm(`Are you sure you want to delete ${symbol} from this client's portfolio?`)) {
      return;
    }
    try {
      await api.deleteHolding(id);
      await fetchHoldings();
    } catch (err: any) {
      alert(err.message || "Failed to delete holding.");
    }
  };

  const handlePurgeDemo = async () => {
    try {
      setSaving(true);
      await api.purgeDemoData();
      setShowPurgeModal(false);
      await fetchClients();
      await fetchHoldings();
      alert("Demo data successfully purged. Database is now in a clean state.");
    } catch (err: any) {
      alert(err.message || "Failed to purge demo data.");
    } finally {
      setSaving(false);
    }
  };

  const totalPortfolioValue = holdings.reduce((acc, h) => acc + (h.market_value || 0), 0);
  const totalShares = holdings.reduce((acc, h) => acc + (h.quantity || 0), 0);
  const totalAvailableShares = holdings.reduce((acc, h) => acc + (h.available_quantity || 0), 0);

  return (
    <div className="space-y-6 pb-12">
      {/* Title */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
            Institutional Portfolio Holdings
            <span className="px-2 py-0.5 text-[10px] font-bold rounded bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
              Manual & Excel Ingestion
            </span>
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Strict isolation of client inventories with explicit separation of Total Holdings vs Available Lending Shares
          </p>
        </div>

        <div className="flex items-center flex-wrap gap-2">
          <button
            onClick={handleOpenAdd}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold transition shadow-glow"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>+ Add Stock Manually</span>
          </button>

          <button
            onClick={() => setShowPurgeModal(true)}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 border border-rose-500/20 text-xs font-semibold transition"
            title="Wipe demo portfolios and start completely clean"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            <span>Clear Demo Data</span>
          </button>

          <a
            href={api.getReportDownloadUrl("client_portfolio", "excel", selectedClientId || undefined)}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-[#121A2D] hover:bg-[#1A253D] text-slate-300 border border-[#1E293B] text-xs font-semibold transition"
          >
            <Download className="w-3.5 h-3.5" />
            <span>Export Excel</span>
          </a>
        </div>
      </div>

      {/* Aggregate Stats Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-4 gap-3">
        <div className="p-4 rounded-xl bg-[#0D1322] border border-[#1E293B]">
          <span className="text-[11px] text-slate-400 uppercase font-medium">Aggregated Market Value</span>
          <p className="text-xl font-bold font-mono text-white mt-1">{formatINR(totalPortfolioValue)}</p>
        </div>
        <div className="p-4 rounded-xl bg-[#0D1322] border border-[#1E293B]">
          <span className="text-[11px] text-slate-400 uppercase font-medium">Total Shares Held</span>
          <p className="text-xl font-bold font-mono text-slate-200 mt-1">{formatNumber(totalShares)}</p>
        </div>
        <div className="p-4 rounded-xl bg-[#0D1322] border border-[#1E293B]">
          <span className="text-[11px] text-slate-400 uppercase font-medium">Free Available for Lending</span>
          <p className="text-xl font-bold font-mono text-emerald-400 mt-1">{formatNumber(totalAvailableShares)}</p>
        </div>
        <div className="p-4 rounded-xl bg-[#0D1322] border border-[#1E293B]">
          <span className="text-[11px] text-slate-400 uppercase font-medium">Lending Capacity Ratio</span>
          <p className="text-xl font-bold font-mono text-indigo-400 mt-1">
            {totalShares > 0 ? ((totalAvailableShares / totalShares) * 100).toFixed(1) : 0}%
          </p>
        </div>
      </div>

      {/* Search Bar */}
      <div className="relative w-full sm:w-80">
        <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-400" />
        <input
          type="text"
          placeholder="Filter by symbol, ISIN, client code..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="w-full pl-9 pr-3 py-2 bg-[#0D1322] border border-[#1E293B] rounded-lg text-xs text-white placeholder-slate-400 focus:outline-none focus:border-indigo-500"
        />
      </div>

      {/* Holdings Table */}
      <div className="rounded-xl bg-[#0D1322] border border-[#1E293B] overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#121A2D] text-slate-400 border-b border-[#1E293B]">
              <tr>
                <th className="px-5 py-3 font-medium">Client</th>
                <th className="px-5 py-3 font-medium">Symbol</th>
                <th className="px-5 py-3 font-medium">ISIN</th>
                <th className="px-5 py-3 font-medium text-right">Total Shares</th>
                <th className="px-5 py-3 font-medium text-right bg-emerald-500/5 text-emerald-400">Available Lending Qty</th>
                <th className="px-5 py-3 font-medium text-right">Avg Buy Price</th>
                <th className="px-5 py-3 font-medium text-right">Current LTP</th>
                <th className="px-5 py-3 font-medium text-right">Movement</th>
                <th className="px-5 py-3 font-medium text-right">Market Value</th>
                <th className="px-5 py-3 font-medium text-center">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1E293B]">
              {holdings.length === 0 ? (
                <tr>
                  <td colSpan={10} className="px-5 py-8 text-center text-slate-500 font-mono">
                    {loading ? "Loading holdings..." : "No client holdings found. Click '+ Add Stock Manually' or import an Excel portfolio."}
                  </td>
                </tr>
              ) : (
                holdings.map((h) => {
                  const isUp = (h.underlying_change_pct || 0) >= 0;
                  return (
                    <tr key={h.id} className="hover:bg-[#121A2D] transition">
                      <td className="px-5 py-3 font-mono">
                        <span className="text-white font-bold">{h.client_code}</span>
                        <p className="text-[10px] text-slate-400 truncate max-w-[120px]">{h.client_name}</p>
                      </td>
                      <td className="px-5 py-3 font-bold text-white font-mono text-sm">{h.symbol}</td>
                      <td className="px-5 py-3 font-mono text-slate-400 text-[11px]">{h.isin || "—"}</td>
                      <td className="px-5 py-3 text-right font-mono text-slate-300">
                        {formatNumber(h.quantity)}
                      </td>
                      <td className="px-5 py-3 text-right font-mono text-emerald-400 font-bold bg-emerald-500/5">
                        {formatNumber(h.available_quantity)}
                      </td>
                      <td className="px-5 py-3 text-right font-mono text-slate-400">
                        ₹{h.average_purchase_price?.toFixed(2)}
                      </td>
                      <td className="px-5 py-3 text-right font-mono font-semibold text-white">
                        ₹{h.current_market_price?.toFixed(2)}
                      </td>
                      <td className="px-5 py-3 text-right font-mono font-bold">
                        <span className={`inline-flex items-center space-x-0.5 ${isUp ? "text-emerald-400" : "text-rose-400"}`}>
                          {isUp ? <ArrowUpRight className="w-3.5 h-3.5" /> : <ArrowDownRight className="w-3.5 h-3.5" />}
                          <span>{formatPct(h.underlying_change_pct)}</span>
                        </span>
                      </td>
                      <td className="px-5 py-3 text-right font-mono text-slate-200 font-semibold">
                        {formatINR(h.market_value)}
                      </td>
                      <td className="px-5 py-3 text-center">
                        <div className="flex items-center justify-center space-x-1.5">
                          <button
                            onClick={() => handleOpenEdit(h)}
                            className="p-1.5 rounded-lg bg-indigo-600/10 text-indigo-400 hover:bg-indigo-600/20 border border-indigo-500/20 transition"
                            title="Edit Shares"
                          >
                            <Edit2 className="w-3.5 h-3.5" />
                          </button>
                          <button
                            onClick={() => handleDeleteHolding(h.id, h.symbol)}
                            className="p-1.5 rounded-lg bg-rose-500/10 text-rose-400 hover:bg-rose-500/20 border border-rose-500/20 transition"
                            title="Delete Stock"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                          <button
                            onClick={() => onOpenCalculator(h.symbol, 25.0, h.current_market_price)}
                            className="p-1.5 rounded-lg bg-slate-800 text-slate-300 hover:bg-slate-700 border border-slate-700 transition"
                            title="Calculate Lending Yield"
                          >
                            <Calculator className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* ADD HOLDING MODAL */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-[#0D1322] border border-[#1E293B] rounded-2xl w-full max-w-md p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-[#1E293B]">
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                <Plus className="w-4 h-4 text-indigo-400" />
                Add Stock to Client Portfolio
              </h3>
              <button onClick={() => setShowAddModal(false)} className="text-slate-400 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>

            {errorMsg && (
              <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-400 text-xs flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 shrink-0" />
                <span>{errorMsg}</span>
              </div>
            )}

            <form onSubmit={handleAddSubmit} className="space-y-4 text-xs">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Select Client *</label>
                <select
                  value={formData.client_id}
                  onChange={(e) => setFormData({ ...formData, client_id: e.target.value })}
                  className="w-full px-3 py-2 bg-[#121A2D] border border-[#1E293B] rounded-lg text-white focus:outline-none focus:border-indigo-500"
                  required
                >
                  <option value="">-- Choose Client --</option>
                  {clients.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.client_code} — {c.name}
                    </option>
                  ))}
                </select>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Stock Symbol (NSE) *</label>
                  <input
                    type="text"
                    placeholder="e.g. RELIANCE, TCS"
                    value={formData.symbol}
                    onChange={(e) => setFormData({ ...formData, symbol: e.target.value.toUpperCase() })}
                    className="w-full px-3 py-2 bg-[#121A2D] border border-[#1E293B] rounded-lg text-white font-mono focus:outline-none focus:border-indigo-500"
                    required
                  />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">ISIN (Optional)</label>
                  <input
                    type="text"
                    placeholder="e.g. INE002A01018"
                    value={formData.isin}
                    onChange={(e) => setFormData({ ...formData, isin: e.target.value.toUpperCase() })}
                    className="w-full px-3 py-2 bg-[#121A2D] border border-[#1E293B] rounded-lg text-white font-mono focus:outline-none focus:border-indigo-500"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Total Shares Held *</label>
                  <input
                    type="number"
                    min="1"
                    step="1"
                    value={formData.quantity}
                    onChange={(e) => setFormData({ ...formData, quantity: Number(e.target.value) })}
                    className="w-full px-3 py-2 bg-[#121A2D] border border-[#1E293B] rounded-lg text-white font-mono focus:outline-none focus:border-indigo-500"
                    required
                  />
                </div>
                <div>
                  <label className="block text-emerald-400 font-semibold mb-1">Available for Lending *</label>
                  <input
                    type="number"
                    min="0"
                    step="1"
                    value={formData.available_quantity}
                    onChange={(e) => setFormData({ ...formData, available_quantity: Number(e.target.value) })}
                    className="w-full px-3 py-2 bg-[#121A2D] border border-emerald-500/30 rounded-lg text-emerald-400 font-mono focus:outline-none focus:border-emerald-500"
                    required
                  />
                </div>
              </div>

              <div>
                <label className="block text-slate-300 font-semibold mb-1">Average Purchase Price (₹)</label>
                <input
                  type="number"
                  min="0"
                  step="0.05"
                  value={formData.average_purchase_price}
                  onChange={(e) => setFormData({ ...formData, average_purchase_price: Number(e.target.value) })}
                  className="w-full px-3 py-2 bg-[#121A2D] border border-[#1E293B] rounded-lg text-white font-mono focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div className="flex items-center justify-end space-x-2 pt-3 border-t border-[#1E293B]">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="px-4 py-2 rounded-lg bg-[#121A2D] text-slate-300 border border-[#1E293B] hover:bg-[#1A253D] transition font-semibold"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-semibold transition shadow-glow disabled:opacity-50"
                >
                  {saving ? "Saving..." : "Save Holding"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* EDIT HOLDING MODAL */}
      {showEditModal && editingHolding && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-[#0D1322] border border-[#1E293B] rounded-2xl w-full max-w-md p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-[#1E293B]">
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                <Edit2 className="w-4 h-4 text-indigo-400" />
                Edit Holding: {editingHolding.symbol} ({editingHolding.client_code})
              </h3>
              <button onClick={() => setShowEditModal(false)} className="text-slate-400 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>

            {errorMsg && (
              <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-400 text-xs flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 shrink-0" />
                <span>{errorMsg}</span>
              </div>
            )}

            <form onSubmit={handleEditSubmit} className="space-y-4 text-xs">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Total Shares Held *</label>
                  <input
                    type="number"
                    min="1"
                    step="1"
                    value={formData.quantity}
                    onChange={(e) => setFormData({ ...formData, quantity: Number(e.target.value) })}
                    className="w-full px-3 py-2 bg-[#121A2D] border border-[#1E293B] rounded-lg text-white font-mono focus:outline-none focus:border-indigo-500"
                    required
                  />
                </div>
                <div>
                  <label className="block text-emerald-400 font-semibold mb-1">Available for Lending *</label>
                  <input
                    type="number"
                    min="0"
                    step="1"
                    value={formData.available_quantity}
                    onChange={(e) => setFormData({ ...formData, available_quantity: Number(e.target.value) })}
                    className="w-full px-3 py-2 bg-[#121A2D] border border-emerald-500/30 rounded-lg text-emerald-400 font-mono focus:outline-none focus:border-emerald-500"
                    required
                  />
                </div>
              </div>

              <div>
                <label className="block text-slate-300 font-semibold mb-1">Average Purchase Price (₹)</label>
                <input
                  type="number"
                  min="0"
                  step="0.05"
                  value={formData.average_purchase_price}
                  onChange={(e) => setFormData({ ...formData, average_purchase_price: Number(e.target.value) })}
                  className="w-full px-3 py-2 bg-[#121A2D] border border-[#1E293B] rounded-lg text-white font-mono focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div>
                <label className="block text-slate-300 font-semibold mb-1">ISIN</label>
                <input
                  type="text"
                  value={formData.isin}
                  onChange={(e) => setFormData({ ...formData, isin: e.target.value.toUpperCase() })}
                  className="w-full px-3 py-2 bg-[#121A2D] border border-[#1E293B] rounded-lg text-white font-mono focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div className="flex items-center justify-end space-x-2 pt-3 border-t border-[#1E293B]">
                <button
                  type="button"
                  onClick={() => setShowEditModal(false)}
                  className="px-4 py-2 rounded-lg bg-[#121A2D] text-slate-300 border border-[#1E293B] hover:bg-[#1A253D] transition font-semibold"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-semibold transition shadow-glow disabled:opacity-50"
                >
                  {saving ? "Updating..." : "Update Holding"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* PURGE CONFIRM MODAL */}
      {showPurgeModal && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-[#0D1322] border border-rose-500/30 rounded-2xl w-full max-w-md p-6 shadow-2xl space-y-4">
            <div className="flex items-center space-x-3 text-rose-400">
              <div className="p-2.5 rounded-full bg-rose-500/10 border border-rose-500/20">
                <AlertTriangle className="w-5 h-5 text-rose-400" />
              </div>
              <div>
                <h3 className="text-base font-bold text-white">Wipe Demo / Sample Data?</h3>
                <p className="text-xs text-slate-400">This will remove initial sample clients and demo holdings.</p>
              </div>
            </div>

            <p className="text-xs text-slate-300 leading-relaxed">
              Official NSE market contracts, live prices, and your master security listings will remain intact. Only the sample portfolios will be removed so you can input or import clean, real portfolios.
            </p>

            <div className="flex items-center justify-end space-x-2 pt-3 border-t border-[#1E293B]">
              <button
                type="button"
                onClick={() => setShowPurgeModal(false)}
                className="px-4 py-2 rounded-lg bg-[#121A2D] text-slate-300 border border-[#1E293B] hover:bg-[#1A253D] transition font-semibold text-xs"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handlePurgeDemo}
                disabled={saving}
                className="px-4 py-2 rounded-lg bg-rose-600 hover:bg-rose-500 text-white font-semibold transition shadow-glow text-xs disabled:opacity-50"
              >
                {saving ? "Purging..." : "Yes, Wipe Demo Data"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
