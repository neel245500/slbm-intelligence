"use client";

import React, { useState, useEffect } from "react";
import {
  Users,
  Plus,
  Search,
  Building,
  Shield,
  Layers,
  Zap,
  MoreVertical,
  CheckCircle,
  Archive,
  Edit2,
  X,
  FileSpreadsheet,
} from "lucide-react";
import { api } from "@/lib/api";
import { formatINR, formatNumber } from "@/lib/utils";

export function ClientsView({ onSelectClient }: { onSelectClient: (id: string) => void }) {
  const [clients, setClients] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [selectedClient, setSelectedClient] = useState<any>(null);
  const [showAddModal, setShowAddModal] = useState(false);
  const [showEditModal, setShowEditModal] = useState(false);

  // Form State
  const [formData, setFormData] = useState({
    client_code: "",
    name: "",
    email: "",
    phone: "",
    demat_account_no: "",
    custodian_name: "HDFC Custody",
    approved_lending_limit: 100000000,
    haircut_preference_pct: 10.0,
  });

  useEffect(() => {
    fetchClients();
  }, [search]);

  const fetchClients = async () => {
    try {
      setLoading(true);
      const data = await api.listClients({ search });
      setClients(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateClient = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.createClient(formData);
      setShowAddModal(false);
      setFormData({
        client_code: "",
        name: "",
        email: "",
        phone: "",
        demat_account_no: "",
        custodian_name: "HDFC Custody",
        approved_lending_limit: 100000000,
        haircut_preference_pct: 10.0,
      });
      fetchClients();
    } catch (err: any) {
      alert(err.message || "Failed to create client.");
    }
  };

  const handleUpdateClient = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedClient) return;
    try {
      await api.updateClient(selectedClient.id, formData);
      setShowEditModal(false);
      fetchClients();
      if (selectedClient) {
        const updated = await api.getClientDetails(selectedClient.id);
        setSelectedClient(updated);
      }
    } catch (err: any) {
      alert(err.message || "Failed to update client.");
    }
  };

  const handleArchive = async (id: string) => {
    if (confirm("Are you sure you want to archive this institutional client?")) {
      try {
        await api.archiveClient(id);
        setSelectedClient(null);
        fetchClients();
      } catch (err: any) {
        alert(err.message);
      }
    }
  };

  const openDrilldown = async (client: any) => {
    try {
      const details = await api.getClientDetails(client.id);
      setSelectedClient(details);
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div className="space-y-6 pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
            Institutional Client Management
            <span className="px-2 py-0.5 text-[10px] font-bold rounded bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
              Multi-Tenant Isolation
            </span>
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Strict client portfolio segregation, Demat mandates & credit limit controls
          </p>
        </div>

        <button
          onClick={() => setShowAddModal(true)}
          className="flex items-center space-x-2 px-3.5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold shadow-glow transition"
        >
          <Plus className="w-4 h-4" />
          <span>Onboard Client</span>
        </button>
      </div>

      {/* Search & Stats Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="relative w-full sm:w-80">
          <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-400" />
          <input
            type="text"
            placeholder="Search by code, fund name, custodian..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-9 pr-3 py-2 bg-[#0D1322] border border-[#1E293B] rounded-lg text-xs text-white placeholder-slate-400 focus:outline-none focus:border-indigo-500"
          />
        </div>

        <div className="text-xs text-slate-400 font-medium">
          Total Active Clients: <span className="text-white font-mono font-bold">{clients.length}</span>
        </div>
      </div>

      {/* Main Clients Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {clients.map((c) => (
          <div
            key={c.id}
            className="rounded-xl bg-[#0D1322] border border-[#1E293B] p-5 hover:border-indigo-500/40 hover:bg-[#10172A] transition space-y-4"
          >
            <div className="flex items-start justify-between">
              <div>
                <span className="px-2 py-0.5 rounded bg-indigo-500/10 text-indigo-300 border border-indigo-500/20 text-[10px] font-mono font-bold">
                  {c.client_code}
                </span>
                <h3 className="text-sm font-bold text-white mt-1.5">{c.name}</h3>
                <p className="text-[11px] text-slate-400">{c.custodian_name || "Self Custody"}</p>
              </div>

              <div className="flex items-center space-x-1">
                <button
                  onClick={() => {
                    setSelectedClient(c);
                    setFormData({
                      client_code: c.client_code,
                      name: c.name,
                      email: c.email || "",
                      phone: c.phone || "",
                      demat_account_no: c.demat_account_no || "",
                      custodian_name: c.custodian_name || "HDFC Custody",
                      approved_lending_limit: c.approved_lending_limit || 100000000,
                      haircut_preference_pct: c.haircut_preference_pct || 10.0,
                    });
                    setShowEditModal(true);
                  }}
                  className="p-1.5 text-slate-400 hover:text-white rounded hover:bg-[#1E293B] transition"
                  title="Edit Client"
                >
                  <Edit2 className="w-3.5 h-3.5" />
                </button>
                <button
                  onClick={() => handleArchive(c.id)}
                  className="p-1.5 text-slate-400 hover:text-rose-400 rounded hover:bg-rose-500/10 transition"
                  title="Archive Client"
                >
                  <Archive className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>

            {/* Metrics Breakdown */}
            <div className="grid grid-cols-2 gap-2 pt-3 border-t border-[#1E293B] text-xs">
              <div>
                <span className="text-[10px] text-slate-400 uppercase">Holdings Count</span>
                <p className="font-mono font-bold text-white">{c.total_stocks_count} Scrips</p>
              </div>
              <div>
                <span className="text-[10px] text-slate-400 uppercase">Active Opps</span>
                <p className="font-mono font-bold text-emerald-400">{c.active_opportunities_count} Matches</p>
              </div>
              <div>
                <span className="text-[10px] text-slate-400 uppercase">Portfolio Value</span>
                <p className="font-mono text-slate-200">{formatINR(c.total_portfolio_value)}</p>
              </div>
              <div>
                <span className="text-[10px] text-slate-400 uppercase">Lendable Value</span>
                <p className="font-mono text-indigo-400 font-semibold">{formatINR(c.total_available_value)}</p>
              </div>
            </div>

            {/* Actions */}
            <div className="pt-2 flex items-center justify-between">
              <button
                onClick={() => openDrilldown(c)}
                className="w-full py-2 bg-[#121A2D] hover:bg-indigo-600/20 hover:text-indigo-300 text-slate-300 rounded-lg text-xs font-semibold border border-[#1E293B] hover:border-indigo-500/30 transition text-center"
              >
                Inspect Portfolio & Opportunities →
              </button>
            </div>
          </div>
        ))}
      </div>

      {/* Drilldown Drawer / Modal */}
      {selectedClient && (
        <div className="fixed inset-0 z-50 flex items-center justify-end bg-black/70 backdrop-blur-sm">
          <div className="w-full max-w-3xl h-full bg-[#0D1322] border-l border-[#1E293B] p-6 space-y-6 overflow-y-auto">
            <div className="flex items-center justify-between pb-4 border-b border-[#1E293B]">
              <div>
                <span className="px-2 py-0.5 rounded bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 text-xs font-mono font-bold">
                  {selectedClient.client_code}
                </span>
                <h3 className="text-lg font-bold text-white mt-1">{selectedClient.name}</h3>
                <p className="text-xs text-slate-400">
                  Demat: {selectedClient.demat_account_no || "IN300128-1092839"} | Custodian: {selectedClient.custodian_name}
                </p>
              </div>
              <button
                onClick={() => setSelectedClient(null)}
                className="p-2 text-slate-400 hover:text-white rounded-lg hover:bg-[#1E293B]"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Summary Metrics */}
            <div className="grid grid-cols-3 gap-3">
              <div className="p-3 bg-[#080C16] border border-[#1E293B] rounded-lg">
                <span className="text-[10px] text-slate-400 uppercase">Total Holdings Value</span>
                <p className="text-base font-bold font-mono text-white mt-0.5">
                  {formatINR(selectedClient.total_portfolio_value)}
                </p>
              </div>
              <div className="p-3 bg-[#080C16] border border-[#1E293B] rounded-lg">
                <span className="text-[10px] text-slate-400 uppercase">Available for Lending</span>
                <p className="text-base font-bold font-mono text-emerald-400 mt-0.5">
                  {formatINR(selectedClient.total_available_value)}
                </p>
              </div>
              <div className="p-3 bg-[#080C16] border border-[#1E293B] rounded-lg">
                <span className="text-[10px] text-slate-400 uppercase">Approved Limit</span>
                <p className="text-base font-bold font-mono text-indigo-400 mt-0.5">
                  {formatINR(selectedClient.approved_lending_limit)}
                </p>
              </div>
            </div>

            {/* Client Holdings Table (Strictly segregated!) */}
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <h4 className="text-sm font-semibold text-white">Client Portfolio Holdings</h4>
                <span className="text-xs text-slate-400 font-mono">
                  {selectedClient.holdings?.length || 0} Assets
                </span>
              </div>

              <div className="border border-[#1E293B] rounded-lg overflow-hidden bg-[#080C16]">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-[#1E293B] text-slate-400 bg-[#121A2D]">
                      <th className="px-4 py-2.5 font-medium">Scrip</th>
                      <th className="px-4 py-2.5 font-medium text-right">Total Shares</th>
                      <th className="px-4 py-2.5 font-medium text-right">Lendable Shares</th>
                      <th className="px-4 py-2.5 font-medium text-right">Avg Cost</th>
                      <th className="px-4 py-2.5 font-medium text-right">Market Value</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#1E293B]">
                    {selectedClient.holdings?.map((h: any, i: number) => (
                      <tr key={i} className="hover:bg-[#121A2D]/60 transition">
                        <td className="px-4 py-2.5 font-bold text-white font-mono">{h.symbol}</td>
                        <td className="px-4 py-2.5 text-right font-mono text-slate-300">
                          {formatNumber(h.quantity)}
                        </td>
                        <td className="px-4 py-2.5 text-right font-mono text-emerald-400 font-semibold">
                          {formatNumber(h.available_quantity)}
                        </td>
                        <td className="px-4 py-2.5 text-right font-mono text-slate-400">
                          ₹{h.average_purchase_price?.toFixed(2)}
                        </td>
                        <td className="px-4 py-2.5 text-right font-mono text-slate-200">
                          {formatINR(h.total_value)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Add Client Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4">
          <div className="w-full max-w-lg bg-[#0D1322] border border-[#1E293B] rounded-xl shadow-2xl p-6 space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-[#1E293B]">
              <h3 className="text-base font-bold text-white">Onboard New Institutional Client</h3>
              <button onClick={() => setShowAddModal(false)} className="text-slate-400 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleCreateClient} className="space-y-4 text-xs">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-400 mb-1">Client Code (e.g. CLI-005)</label>
                  <input
                    type="text"
                    required
                    value={formData.client_code}
                    onChange={(e) => setFormData({ ...formData, client_code: e.target.value.toUpperCase() })}
                    className="w-full bg-[#080C16] border border-[#1E293B] rounded-lg px-3 py-2 text-white font-mono focus:outline-none focus:border-indigo-500"
                  />
                </div>
                <div>
                  <label className="block text-slate-400 mb-1">Legal Client / Fund Name</label>
                  <input
                    type="text"
                    required
                    value={formData.name}
                    onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                    className="w-full bg-[#080C16] border border-[#1E293B] rounded-lg px-3 py-2 text-white focus:outline-none focus:border-indigo-500"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-400 mb-1">Contact Email</label>
                  <input
                    type="email"
                    value={formData.email}
                    onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                    className="w-full bg-[#080C16] border border-[#1E293B] rounded-lg px-3 py-2 text-white focus:outline-none focus:border-indigo-500"
                  />
                </div>
                <div>
                  <label className="block text-slate-400 mb-1">Phone</label>
                  <input
                    type="text"
                    value={formData.phone}
                    onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                    className="w-full bg-[#080C16] border border-[#1E293B] rounded-lg px-3 py-2 text-white focus:outline-none focus:border-indigo-500"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-400 mb-1">Demat Account No</label>
                  <input
                    type="text"
                    value={formData.demat_account_no}
                    onChange={(e) => setFormData({ ...formData, demat_account_no: e.target.value })}
                    className="w-full bg-[#080C16] border border-[#1E293B] rounded-lg px-3 py-2 text-white font-mono focus:outline-none focus:border-indigo-500"
                  />
                </div>
                <div>
                  <label className="block text-slate-400 mb-1">Designated Custodian</label>
                  <input
                    type="text"
                    value={formData.custodian_name}
                    onChange={(e) => setFormData({ ...formData, custodian_name: e.target.value })}
                    className="w-full bg-[#080C16] border border-[#1E293B] rounded-lg px-3 py-2 text-white focus:outline-none focus:border-indigo-500"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-400 mb-1">Approved Lending Limit (₹)</label>
                  <input
                    type="number"
                    value={formData.approved_lending_limit}
                    onChange={(e) => setFormData({ ...formData, approved_lending_limit: Number(e.target.value) })}
                    className="w-full bg-[#080C16] border border-[#1E293B] rounded-lg px-3 py-2 text-white font-mono focus:outline-none focus:border-indigo-500"
                  />
                </div>
                <div>
                  <label className="block text-slate-400 mb-1">Haircut Buffer (%)</label>
                  <input
                    type="number"
                    step="0.5"
                    value={formData.haircut_preference_pct}
                    onChange={(e) => setFormData({ ...formData, haircut_preference_pct: Number(e.target.value) })}
                    className="w-full bg-[#080C16] border border-[#1E293B] rounded-lg px-3 py-2 text-white font-mono focus:outline-none focus:border-indigo-500"
                  />
                </div>
              </div>

              <div className="flex justify-end space-x-2 pt-3 border-t border-[#1E293B]">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="px-4 py-2 rounded-lg bg-[#121A2D] text-slate-300 hover:text-white"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-semibold"
                >
                  Create Client
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
