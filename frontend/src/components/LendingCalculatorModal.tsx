"use client";

import React, { useState, useEffect } from "react";
import { X, Calculator, ShieldCheck, AlertCircle } from "lucide-react";
import { api } from "@/lib/api";
import { formatINR, formatNumber } from "@/lib/utils";

interface Props {
  isOpen: boolean;
  onClose: () => void;
  initialSymbol?: string;
  initialQuantity?: number;
  initialFee?: number;
  initialPrice?: number;
}

export function LendingCalculatorModal({
  isOpen,
  onClose,
  initialSymbol = "COFORGE",
  initialQuantity = 50000,
  initialFee = 25.0,
  initialPrice = 2025.0,
}: Props) {
  const [symbol, setSymbol] = useState(initialSymbol);
  const [quantity, setQuantity] = useState<number>(initialQuantity);
  const [lendingFee, setLendingFee] = useState<number>(initialFee);
  const [underlyingPrice, setUnderlyingPrice] = useState<number>(initialPrice);
  const [tenorDays, setTenorDays] = useState<number>(30);
  const [haircutPct, setHaircutPct] = useState<number>(10.0);
  const [custodyBps, setCustodyBps] = useState<number>(2.0);
  const [txBps, setTxBps] = useState<number>(5.0);

  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState<boolean>(false);

  useEffect(() => {
    if (initialSymbol) setSymbol(initialSymbol);
    if (initialQuantity) setQuantity(initialQuantity);
    if (initialFee) setLendingFee(initialFee);
    if (initialPrice) setUnderlyingPrice(initialPrice);
  }, [initialSymbol, initialQuantity, initialFee, initialPrice]);

  useEffect(() => {
    if (isOpen) {
      handleCalculate();
    }
  }, [isOpen, quantity, lendingFee, underlyingPrice, tenorDays, haircutPct, custodyBps, txBps]);

  const handleCalculate = async () => {
    try {
      setLoading(true);
      const res = await api.calculateLendingIncome({
        symbol,
        quantity: Number(quantity) || 0,
        lending_fee: Number(lendingFee) || 0,
        underlying_price: Number(underlyingPrice) || 1,
        tenor_days: Number(tenorDays) || 30,
        haircut_pct: Number(haircutPct),
        custody_charges_bps: Number(custodyBps),
        transaction_fee_bps: Number(txBps),
      });
      setResult(res);
    } catch (err) {
      console.error("Calculation failed", err);
    } finally {
      setLoading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4">
      <div className="relative w-full max-w-2xl bg-[#0D1322] border border-[#1E293B] rounded-xl shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-[#1E293B] bg-[#121A2D]">
          <div className="flex items-center space-x-2.5">
            <div className="p-2 rounded-lg bg-indigo-500/10 border border-indigo-500/20 text-indigo-400">
              <Calculator className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-base font-semibold text-white">Lending Income & Yield Engine</h3>
              <p className="text-xs text-slate-400">Institutional Net Return & Haircut Calculator</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 space-y-6 max-h-[80vh] overflow-y-auto">
          {/* Inputs Grid */}
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-400 mb-1">Stock Symbol</label>
              <input
                type="text"
                value={symbol}
                onChange={(e) => setSymbol(e.target.value.toUpperCase())}
                className="w-full bg-[#080C16] border border-[#1E293B] rounded-lg px-3 py-2 text-sm text-white font-mono focus:outline-none focus:border-indigo-500"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-400 mb-1">Lending Shares</label>
              <input
                type="number"
                value={quantity}
                onChange={(e) => setQuantity(Number(e.target.value))}
                className="w-full bg-[#080C16] border border-[#1E293B] rounded-lg px-3 py-2 text-sm text-white font-mono focus:outline-none focus:border-indigo-500"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-400 mb-1">Fee / Share (₹)</label>
              <input
                type="number"
                step="0.05"
                value={lendingFee}
                onChange={(e) => setLendingFee(Number(e.target.value))}
                className="w-full bg-[#080C16] border border-[#1E293B] rounded-lg px-3 py-2 text-sm text-white font-mono focus:outline-none focus:border-indigo-500"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-400 mb-1">Underlying LTP (₹)</label>
              <input
                type="number"
                step="0.5"
                value={underlyingPrice}
                onChange={(e) => setUnderlyingPrice(Number(e.target.value))}
                className="w-full bg-[#080C16] border border-[#1E293B] rounded-lg px-3 py-2 text-sm text-white font-mono focus:outline-none focus:border-indigo-500"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-400 mb-1">Tenor (Days)</label>
              <input
                type="number"
                value={tenorDays}
                onChange={(e) => setTenorDays(Number(e.target.value))}
                className="w-full bg-[#080C16] border border-[#1E293B] rounded-lg px-3 py-2 text-sm text-white font-mono focus:outline-none focus:border-indigo-500"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-400 mb-1">Haircut Buffer (%)</label>
              <input
                type="number"
                step="0.5"
                value={haircutPct}
                onChange={(e) => setHaircutPct(Number(e.target.value))}
                className="w-full bg-[#080C16] border border-[#1E293B] rounded-lg px-3 py-2 text-sm text-white font-mono focus:outline-none focus:border-indigo-500"
              />
            </div>
          </div>

          {/* Results Summary Cards */}
          {result && (
            <div className="space-y-4">
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <div className="p-3.5 rounded-lg bg-[#080C16] border border-[#1E293B]">
                  <p className="text-[11px] text-slate-400 font-medium uppercase tracking-wider">Gross Income</p>
                  <p className="text-lg font-bold text-emerald-400 font-mono mt-1">
                    {formatINR(result.gross_income)}
                  </p>
                </div>
                <div className="p-3.5 rounded-lg bg-[#080C16] border border-[#1E293B]">
                  <p className="text-[11px] text-slate-400 font-medium uppercase tracking-wider">Est. Net Income</p>
                  <p className="text-lg font-bold text-white font-mono mt-1">
                    {formatINR(result.estimated_net_income)}
                  </p>
                </div>
                <div className="p-3.5 rounded-lg bg-[#080C16] border border-[#1E293B]">
                  <p className="text-[11px] text-slate-400 font-medium uppercase tracking-wider">Annualised Yield</p>
                  <p className="text-lg font-bold text-indigo-400 font-mono mt-1">
                    {result.annualised_yield_pct.toFixed(2)}%
                  </p>
                </div>
                <div className="p-3.5 rounded-lg bg-[#080C16] border border-[#1E293B]">
                  <p className="text-[11px] text-slate-400 font-medium uppercase tracking-wider">Total Value</p>
                  <p className="text-lg font-bold text-slate-300 font-mono mt-1">
                    {formatINR(result.total_market_value)}
                  </p>
                </div>
              </div>

              {/* Deductions Breakdown */}
              <div className="p-4 rounded-lg bg-[#080C16]/60 border border-[#1E293B] text-xs space-y-2">
                <div className="flex justify-between text-slate-400 pb-1.5 border-b border-[#1E293B]">
                  <span>Item</span>
                  <span>Amount</span>
                </div>
                <div className="flex justify-between text-slate-300">
                  <span>Gross Lending Income ({formatNumber(result.quantity)} @ ₹{result.lending_fee_per_share})</span>
                  <span className="font-mono text-emerald-400">+{formatINR(result.gross_income)}</span>
                </div>
                <div className="flex justify-between text-slate-400">
                  <span>Custody & Clearing Charges ({custodyBps} bps annualised)</span>
                  <span className="font-mono text-slate-400">-{formatINR(result.custody_charges)}</span>
                </div>
                <div className="flex justify-between text-slate-400">
                  <span>Exchange & Transaction Fees ({txBps} bps)</span>
                  <span className="font-mono text-slate-400">-{formatINR(result.transaction_fees)}</span>
                </div>
                <div className="flex justify-between text-slate-400">
                  <span>GST (18% on fees)</span>
                  <span className="font-mono text-slate-400">-{formatINR(result.gst_amount)}</span>
                </div>
                <div className="flex justify-between font-semibold text-white pt-2 border-t border-[#1E293B]">
                  <span>Estimated Net Lending Return</span>
                  <span className="font-mono text-emerald-400">{formatINR(result.estimated_net_income)}</span>
                </div>
              </div>

              {/* Collateral & Disclaimer */}
              <div className="flex items-start space-x-2 text-[11px] text-slate-400 bg-amber-500/10 border border-amber-500/20 p-3 rounded-lg">
                <AlertCircle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
                <p>{result.disclaimer}</p>
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-end px-6 py-3 border-t border-[#1E293B] bg-[#121A2D]">
          <button
            onClick={onClose}
            className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-semibold transition"
          >
            Done
          </button>
        </div>
      </div>
    </div>
  );
}
