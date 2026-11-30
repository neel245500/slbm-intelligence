"use client";

import React, { useState } from "react";
import { Settings, Shield, Bell, Database, CheckCircle2, Sliders, Globe } from "lucide-react";

export function SettingsView() {
  const [level1Threshold, setLevel1Threshold] = useState(0.5);
  const [level2Threshold, setLevel2Threshold] = useState(1.0);
  const [level3Threshold, setLevel3Threshold] = useState(2.0);
  const [refreshInterval, setRefreshInterval] = useState(15);
  const [defaultHaircut, setDefaultHaircut] = useState(10.0);
  const [saved, setSaved] = useState(false);

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  };

  return (
    <div className="space-y-6 pb-12 max-w-4xl">
      {/* Title */}
      <div>
        <h2 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
          Terminal & Surveillance Settings
          <span className="px-2 py-0.5 text-[10px] font-bold rounded bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
            System Config
          </span>
        </h2>
        <p className="text-xs text-slate-400 mt-0.5">
          Configure alert calculation engine thresholds, market polling cadence & default institutional haircut buffers
        </p>
      </div>

      <form onSubmit={handleSave} className="space-y-6">
        {/* Section 1: Alert Thresholds */}
        <div className="p-5 rounded-xl bg-[#0D1322] border border-[#1E293B] space-y-4">
          <div className="flex items-center space-x-2 text-white font-semibold text-sm pb-3 border-b border-[#1E293B]">
            <Sliders className="w-4 h-4 text-indigo-400" />
            <span>Underlying Stock Price Alert Engine Thresholds</span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
            <div>
              <label className="block text-slate-400 mb-1 font-medium">Level 1 Alert Threshold (%)</label>
              <input
                type="number"
                step="0.05"
                value={level1Threshold}
                onChange={(e) => setLevel1Threshold(Number(e.target.value))}
                className="w-full bg-[#080C16] border border-[#1E293B] rounded-lg px-3 py-2 text-white font-mono focus:outline-none focus:border-indigo-500"
              />
              <p className="text-[10px] text-slate-500 mt-1">Default: ±0.50% from Previous Close</p>
            </div>

            <div>
              <label className="block text-slate-400 mb-1 font-medium">Level 2 Alert Threshold (%)</label>
              <input
                type="number"
                step="0.05"
                value={level2Threshold}
                onChange={(e) => setLevel2Threshold(Number(e.target.value))}
                className="w-full bg-[#080C16] border border-[#1E293B] rounded-lg px-3 py-2 text-white font-mono focus:outline-none focus:border-indigo-500"
              />
              <p className="text-[10px] text-slate-500 mt-1">Default: ±1.00% from Previous Close</p>
            </div>

            <div>
              <label className="block text-slate-400 mb-1 font-medium">Level 3 Alert Threshold (%)</label>
              <input
                type="number"
                step="0.05"
                value={level3Threshold}
                onChange={(e) => setLevel3Threshold(Number(e.target.value))}
                className="w-full bg-[#080C16] border border-[#1E293B] rounded-lg px-3 py-2 text-white font-mono focus:outline-none focus:border-indigo-500"
              />
              <p className="text-[10px] text-slate-500 mt-1">Default: ±2.00% from Previous Close</p>
            </div>
          </div>
        </div>

        {/* Section 2: Market Data Polling & Calculation Defaults */}
        <div className="p-5 rounded-xl bg-[#0D1322] border border-[#1E293B] space-y-4">
          <div className="flex items-center space-x-2 text-white font-semibold text-sm pb-3 border-b border-[#1E293B]">
            <Database className="w-4 h-4 text-emerald-400" />
            <span>Market Data & Risk Preferences</span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
            <div>
              <label className="block text-slate-400 mb-1 font-medium">Background Polling Interval (Seconds)</label>
              <input
                type="number"
                value={refreshInterval}
                onChange={(e) => setRefreshInterval(Number(e.target.value))}
                className="w-full bg-[#080C16] border border-[#1E293B] rounded-lg px-3 py-2 text-white font-mono focus:outline-none focus:border-indigo-500"
              />
              <p className="text-[10px] text-slate-500 mt-1">Recommended: 15–30s during market hours</p>
            </div>

            <div>
              <label className="block text-slate-400 mb-1 font-medium">Default Collateral Haircut (%)</label>
              <input
                type="number"
                step="0.5"
                value={defaultHaircut}
                onChange={(e) => setDefaultHaircut(Number(e.target.value))}
                className="w-full bg-[#080C16] border border-[#1E293B] rounded-lg px-3 py-2 text-white font-mono focus:outline-none focus:border-indigo-500"
              />
              <p className="text-[10px] text-slate-500 mt-1">Default buffer applied to collateral valuations</p>
            </div>
          </div>
        </div>

        {/* Save button */}
        <div className="flex items-center justify-between">
          {saved && (
            <span className="flex items-center space-x-1.5 text-xs text-emerald-400 font-semibold">
              <CheckCircle2 className="w-4 h-4" />
              <span>Settings updated successfully.</span>
            </span>
          )}
          <button
            type="submit"
            className="ml-auto px-5 py-2.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-bold transition shadow-glow"
          >
            Save Changes
          </button>
        </div>
      </form>
    </div>
  );
}
