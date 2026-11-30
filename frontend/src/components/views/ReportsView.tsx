"use client";

import React, { useState } from "react";
import {
  FileSpreadsheet,
  Download,
  FileText,
  Layers,
  Zap,
  Activity,
  ArrowUpRight,
  Calculator,
  Calendar,
  CheckCircle2,
} from "lucide-react";
import { api } from "@/lib/api";

interface Props {
  selectedClientId: string;
}

export function ReportsView({ selectedClientId }: Props) {
  const reports = [
    {
      id: "client_portfolio",
      title: "Client Portfolio Holdings Report",
      description: "Complete asset inventory, custody breakdown, free lendable quantities vs locked shares.",
      icon: Layers,
      formats: ["excel", "pdf"],
    },
    {
      id: "client_opportunity",
      title: "Client-wise SLBM Opportunity Report",
      description: "Cross-sectional matching of client holdings against active NSE SLBM contracts with yield analysis.",
      icon: Zap,
      formats: ["excel", "pdf"],
    },
    {
      id: "series_b",
      title: "Series B Opportunity Report",
      description: "Dedicated report of reverse-leg Series B lending opportunities across the next 2 calendar months.",
      icon: Calendar,
      formats: ["excel", "pdf"],
    },
    {
      id: "liquidity",
      title: "Liquidity Analysis Report",
      description: "8-factor institutional liquidity scoring, bid-offer spreads, depth metrics & category rankings.",
      icon: Activity,
      formats: ["excel", "pdf"],
    },
    {
      id: "movement",
      title: "Underlying Price Movement & Surveillance Report",
      description: "Audit trail of 0.5%, 1.0%, and 2.0% underlying price movement triggers and SLBM snapshots.",
      icon: ArrowUpRight,
      formats: ["pdf"],
    },
    {
      id: "lending_income",
      title: "Lending Income & Yield Forecast",
      description: "Institutional gross vs net returns after custody charges, STT, exchange fees and haircuts.",
      icon: Calculator,
      formats: ["excel", "pdf"],
    },
    {
      id: "monthly_performance",
      title: "Monthly Portfolio Performance Report",
      description: "Consolidated monthly lending volume trends, realized fees, and collateral utilization.",
      icon: FileSpreadsheet,
      formats: ["excel", "pdf"],
    },
  ];

  return (
    <div className="space-y-6 pb-12">
      {/* Title */}
      <div>
        <h2 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
          Financial & Compliance Reports
          <span className="px-2 py-0.5 text-[10px] font-bold rounded bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
            Export Center
          </span>
        </h2>
        <p className="text-xs text-slate-400 mt-0.5">
          Generate institutional compliance, risk assessment and portfolio revenue statements in Excel (.xlsx) and PDF
        </p>
      </div>

      {/* Reports Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {reports.map((report) => {
          const Icon = report.icon;
          return (
            <div
              key={report.id}
              className="rounded-xl bg-[#0D1322] border border-[#1E293B] p-5 flex flex-col justify-between hover:border-indigo-500/30 transition space-y-4"
            >
              <div className="space-y-2.5">
                <div className="w-10 h-10 rounded-xl bg-indigo-600/10 border border-indigo-500/20 text-indigo-400 flex items-center justify-center">
                  <Icon className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-white">{report.title}</h3>
                  <p className="text-xs text-slate-400 mt-1 leading-relaxed">{report.description}</p>
                </div>
              </div>

              {/* Download Buttons */}
              <div className="pt-3 border-t border-[#1E293B] flex items-center space-x-2">
                {report.formats.includes("excel") && (
                  <a
                    href={api.getReportDownloadUrl(report.id, "excel", selectedClientId || undefined)}
                    className="flex-1 flex items-center justify-center space-x-1.5 py-2 rounded-lg bg-[#121A2D] hover:bg-[#1A253D] text-slate-200 border border-[#1E293B] hover:border-emerald-500/30 text-xs font-semibold transition"
                  >
                    <FileSpreadsheet className="w-3.5 h-3.5 text-emerald-400" />
                    <span>Excel (.xlsx)</span>
                  </a>
                )}
                {report.formats.includes("pdf") && (
                  <a
                    href={api.getReportDownloadUrl(report.id, "pdf", selectedClientId || undefined)}
                    className="flex-1 flex items-center justify-center space-x-1.5 py-2 rounded-lg bg-[#121A2D] hover:bg-[#1A253D] text-slate-200 border border-[#1E293B] hover:border-rose-500/30 text-xs font-semibold transition"
                  >
                    <FileText className="w-3.5 h-3.5 text-rose-400" />
                    <span>PDF</span>
                  </a>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
