"use client";

import React, { useState, useEffect } from "react";
import {
  CalendarDays,
  Calendar,
  AlertCircle,
  Building,
  CheckCircle,
  ArrowRight,
  Calculator,
  Download,
  Clock,
  Layers,
} from "lucide-react";
import { api } from "@/lib/api";
import { formatINR, formatNumber } from "@/lib/utils";

export function CalendarView({ onOpenCalculator }: { onOpenCalculator: (sym?: string, fee?: number, ltp?: number) => void }) {
  const [calendarMonths, setCalendarMonths] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedMonthIndex, setSelectedMonthIndex] = useState<number>(0);

  useEffect(() => {
    fetchCalendar();
  }, []);

  const fetchCalendar = async () => {
    try {
      setLoading(true);
      const data = await api.getTwoMonthCalendar();
      setCalendarMonths(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const activeMonth = calendarMonths[selectedMonthIndex];

  return (
    <div className="space-y-6 pb-12">
      {/* Title */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
            Two-Month Contract Opportunity Calendar
            <span className="px-2 py-0.5 text-[10px] font-bold rounded bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
              Tenor Horizon
            </span>
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Monitor upcoming reverse-leg settlement dates, corporate action flags & client lending income forecasts
          </p>
        </div>
      </div>

      {/* Month Selector Tabs */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        {calendarMonths.map((m, idx) => {
          const isSelected = selectedMonthIndex === idx;
          return (
            <div
              key={m.contract_month}
              onClick={() => setSelectedMonthIndex(idx)}
              className={`cursor-pointer rounded-xl p-5 border transition ${
                isSelected
                  ? "bg-[#10172A] border-indigo-500 shadow-glow"
                  : "bg-[#0D1322] border-[#1E293B] hover:border-slate-600"
              }`}
            >
              <div className="flex items-center justify-between">
                <div>
                  <span className="text-[10px] uppercase font-bold text-indigo-400 tracking-wider">
                    Contract Cycle
                  </span>
                  <h3 className="text-lg font-black text-white font-mono mt-0.5">{m.contract_month}</h3>
                </div>
                <div className="text-right">
                  <span className="text-[10px] text-slate-400 uppercase">Est. Monthly Income</span>
                  <p className="text-base font-bold font-mono text-emerald-400">
                    {formatINR(m.estimated_monthly_income)}
                  </p>
                </div>
              </div>

              <div className="grid grid-cols-3 gap-2 mt-4 pt-3 border-t border-[#1E293B] text-xs">
                <div>
                  <span className="text-[10px] text-slate-400">Contracts</span>
                  <p className="font-mono font-bold text-white">{m.total_contracts}</p>
                </div>
                <div>
                  <span className="text-[10px] text-slate-400">Series B Contracts</span>
                  <p className="font-mono font-bold text-indigo-400">{m.series_b_contracts_count}</p>
                </div>
                <div>
                  <span className="text-[10px] text-slate-400">Client Eligible Shares</span>
                  <p className="font-mono font-bold text-slate-200">{formatNumber(m.total_client_eligible_shares)}</p>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Detailed Contracts Table for Active Month */}
      {activeMonth && (
        <div className="rounded-xl bg-[#0D1322] border border-[#1E293B] overflow-hidden">
          <div className="px-5 py-4 border-b border-[#1E293B] flex items-center justify-between bg-[#121A2D]">
            <div>
              <h3 className="text-sm font-semibold text-white">
                Contracts for <span className="text-indigo-400 font-mono">{activeMonth.contract_month}</span>
              </h3>
              <p className="text-[11px] text-slate-400">Reverse-leg settlement schedules & lending parameters</p>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#080C16] text-slate-400 border-b border-[#1E293B]">
                <tr>
                  <th className="px-4 py-3 font-medium">Scrip</th>
                  <th className="px-4 py-3 font-medium">Series</th>
                  <th className="px-4 py-3 font-medium">Expiry Date</th>
                  <th className="px-4 py-3 font-medium">Settlement Date</th>
                  <th className="px-4 py-3 font-medium text-right">Lending Fee</th>
                  <th className="px-4 py-3 font-medium text-right text-indigo-400 font-bold">Ann. Yield</th>
                  <th className="px-4 py-3 font-medium text-right">Liquidity</th>
                  <th className="px-4 py-3 font-medium text-right bg-emerald-500/5">Client Lendable Qty</th>
                  <th className="px-4 py-3 font-medium text-right text-emerald-400">Potential Income</th>
                  <th className="px-4 py-3 font-medium text-center">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1E293B]">
                {activeMonth.contracts.map((c: any) => (
                  <tr key={c.contract_id} className="hover:bg-[#121A2D] transition">
                    <td className="px-4 py-3 font-bold text-white font-mono text-sm">{c.symbol}</td>
                    <td className="px-4 py-3 font-mono">
                      <span className="px-1.5 py-0.5 rounded bg-indigo-500/10 text-indigo-300 border border-indigo-500/30 text-[10px] font-bold">
                        {c.contract_series}
                      </span>
                    </td>
                    <td className="px-4 py-3 font-mono text-slate-300">{c.expiry_date}</td>
                    <td className="px-4 py-3 font-mono text-slate-400">{c.settlement_date}</td>

                    <td className="px-4 py-3 text-right font-mono font-bold text-white">
                      ₹{c.lending_fee?.toFixed(2)}
                    </td>
                    <td className="px-4 py-3 text-right font-mono font-bold text-indigo-400">
                      {c.annualised_yield?.toFixed(2)}%
                    </td>

                    <td className="px-4 py-3 text-right font-mono text-slate-300">
                      {c.liquidity_score?.toFixed(0)}/100
                    </td>

                    <td className="px-4 py-3 text-right font-mono text-slate-200 bg-emerald-500/5 font-semibold">
                      {formatNumber(c.client_available_shares)}
                    </td>

                    <td className="px-4 py-3 text-right font-mono font-bold text-emerald-400">
                      {formatINR(c.potential_income)}
                    </td>

                    <td className="px-4 py-3 text-center">
                      <button
                        onClick={() => onOpenCalculator(c.symbol, c.lending_fee, 2025.0)}
                        className="p-1.5 rounded-lg bg-indigo-600/10 text-indigo-400 hover:bg-indigo-600/20 border border-indigo-500/20 transition"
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
      )}
    </div>
  );
}
