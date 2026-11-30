"use client";

import React, { useState, useEffect } from "react";
import {
  UploadCloud,
  FileSpreadsheet,
  Download,
  CheckCircle2,
  AlertTriangle,
  AlertCircle,
  ArrowRight,
  RefreshCw,
  FileText,
  Clock,
  Layers,
} from "lucide-react";
import { api } from "@/lib/api";
import { formatNumber, formatDate } from "@/lib/utils";

export function UploadView({ onUploadComplete }: { onUploadComplete?: () => void }) {
  const [file, setFile] = useState<File | null>(null);
  const [loadingPreview, setLoadingPreview] = useState(false);
  const [loadingConfirm, setLoadingConfirm] = useState(false);
  const [previewData, setPreviewData] = useState<any>(null);
  const [uploadResult, setUploadResult] = useState<any>(null);
  const [history, setHistory] = useState<any[]>([]);

  useEffect(() => {
    fetchHistory();
  }, []);

  const fetchHistory = async () => {
    try {
      const data = await api.listUploadHistory();
      setHistory(data);
    } catch (e) {
      console.error(e);
    }
  };

  const handleFileChange = async (selectedFile: File) => {
    setFile(selectedFile);
    setUploadResult(null);

    const formData = new FormData();
    formData.append("file", selectedFile);

    try {
      setLoadingPreview(true);
      const res = await api.previewUpload(formData);
      setPreviewData(res);
    } catch (err: any) {
      alert(err.message || "Preview failed");
    } finally {
      setLoadingPreview(false);
    }
  };

  const handleConfirm = async () => {
    if (!file) return;
    const formData = new FormData();
    formData.append("file", file);

    try {
      setLoadingConfirm(true);
      const res = await api.confirmUpload(formData);
      setUploadResult(res);
      setPreviewData(null);
      setFile(null);
      fetchHistory();
      if (onUploadComplete) onUploadComplete();
    } catch (err: any) {
      alert(err.message || "Upload confirmation failed");
    } finally {
      setLoadingConfirm(false);
    }
  };

  return (
    <div className="space-y-6 pb-12">
      {/* Title */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
            Institutional Portfolio Import
            <span className="px-2 py-0.5 text-[10px] font-bold rounded bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
              Multi-Client Batch
            </span>
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Bulk ingest client holdings with automatic column detection, row validation & diff tracking
          </p>
        </div>

        {/* Template download button */}
        <a
          href={api.getTemplateUrl()}
          download
          className="flex items-center space-x-2 px-3.5 py-2 rounded-lg bg-[#121A2D] hover:bg-[#1A253D] text-indigo-300 border border-[#1E293B] hover:border-indigo-500/30 text-xs font-semibold transition"
        >
          <Download className="w-4 h-4" />
          <span>Download Excel Template (.xlsx)</span>
        </a>
      </div>

      {/* Upload Drag & Drop Area */}
      <div className="rounded-xl bg-[#0D1322] border-2 border-dashed border-[#1E293B] hover:border-indigo-500/50 p-8 text-center transition">
        <input
          type="file"
          id="portfolio-file"
          accept=".xlsx,.xls,.csv"
          className="hidden"
          onChange={(e) => {
            if (e.target.files && e.target.files[0]) {
              handleFileChange(e.target.files[0]);
            }
          }}
        />

        <label htmlFor="portfolio-file" className="cursor-pointer flex flex-col items-center space-y-3">
          <div className="w-12 h-12 rounded-xl bg-indigo-600/10 border border-indigo-500/20 text-indigo-400 flex items-center justify-center">
            <UploadCloud className="w-6 h-6" />
          </div>

          <div>
            <p className="text-sm font-semibold text-white">
              {file ? file.name : "Click to select or drag and drop institutional portfolio file"}
            </p>
            <p className="text-xs text-slate-400 mt-1">
              Supports Excel (.xlsx, .xls) and CSV with multi-client accounts
            </p>
          </div>

          <span className="px-3 py-1 rounded bg-[#121A2D] text-[11px] font-medium text-slate-300 border border-[#1E293B]">
            Browse Files
          </span>
        </label>
      </div>

      {/* Loading state */}
      {loadingPreview && (
        <div className="p-6 rounded-xl bg-[#0D1322] border border-[#1E293B] flex items-center justify-center space-x-3 text-slate-300">
          <RefreshCw className="w-5 h-5 animate-spin text-indigo-400" />
          <span className="text-xs font-medium">Parsing columns & validating portfolio records...</span>
        </div>
      )}

      {/* Validation Preview Card */}
      {previewData && (
        <div className="rounded-xl bg-[#0D1322] border border-[#1E293B] overflow-hidden space-y-4 p-5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-3 border-b border-[#1E293B] gap-3">
            <div>
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                Import Preview & Pre-flight Validation
                {previewData.can_proceed ? (
                  <span className="px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 text-[10px] font-bold">
                    Ready to Commit
                  </span>
                ) : (
                  <span className="px-2 py-0.5 rounded bg-rose-500/10 text-rose-400 border border-rose-500/20 text-[10px] font-bold">
                    Missing Required Columns
                  </span>
                )}
              </h3>
              <p className="text-xs text-slate-400">
                Total Rows: <b className="text-white font-mono">{previewData.total_rows}</b> | Valid:{" "}
                <b className="text-emerald-400 font-mono">{previewData.valid_rows}</b> | Flagged:{" "}
                <b className="text-amber-400 font-mono">{previewData.invalid_rows}</b>
              </p>
            </div>

            <button
              onClick={handleConfirm}
              disabled={!previewData.can_proceed || loadingConfirm}
              className="flex items-center space-x-2 px-4 py-2 bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white rounded-lg text-xs font-bold transition shadow-glow"
            >
              {loadingConfirm ? (
                <>
                  <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                  <span>Committing to Database...</span>
                </>
              ) : (
                <>
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  <span>Confirm & Save Holdings</span>
                </>
              )}
            </button>
          </div>

          {/* Detected Column Mapping Badges */}
          <div className="bg-[#080C16] p-3 rounded-lg border border-[#1E293B] text-xs space-y-1">
            <span className="text-[10px] uppercase font-bold text-slate-400">Mapped Headers:</span>
            <div className="flex flex-wrap gap-2 pt-1">
              {Object.entries(previewData.column_mapping).map(([orig, std]: any) => (
                <span
                  key={orig}
                  className="px-2 py-0.5 rounded bg-[#121A2D] text-slate-300 border border-[#1E293B] text-[11px] font-mono"
                >
                  {orig} → <b className="text-indigo-400">{std}</b>
                </span>
              ))}
            </div>
          </div>

          {/* Preview Rows Table */}
          <div className="border border-[#1E293B] rounded-lg overflow-x-auto max-h-80 bg-[#080C16]">
            <table className="w-full text-left text-xs">
              <thead className="sticky top-0 bg-[#121A2D] text-slate-400 border-b border-[#1E293B]">
                <tr>
                  <th className="px-4 py-2.5">Row</th>
                  <th className="px-4 py-2.5">Client Code</th>
                  <th className="px-4 py-2.5">Symbol</th>
                  <th className="px-4 py-2.5 text-right">Total Quantity</th>
                  <th className="px-4 py-2.5 text-right">Available Qty</th>
                  <th className="px-4 py-2.5 text-right">Avg Price</th>
                  <th className="px-4 py-2.5">Status</th>
                  <th className="px-4 py-2.5">Validation Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1E293B]">
                {previewData.preview_rows.map((row: any) => (
                  <tr key={row.row_number} className="hover:bg-[#121A2D]/50 transition">
                    <td className="px-4 py-2 font-mono text-slate-400">#{row.row_number}</td>
                    <td className="px-4 py-2 font-mono font-bold text-white">{row.client_code}</td>
                    <td className="px-4 py-2 font-mono font-bold text-indigo-400">{row.symbol}</td>
                    <td className="px-4 py-2 text-right font-mono text-slate-200">
                      {formatNumber(row.quantity)}
                    </td>
                    <td className="px-4 py-2 text-right font-mono text-emerald-400 font-semibold">
                      {formatNumber(row.available_quantity)}
                    </td>
                    <td className="px-4 py-2 text-right font-mono text-slate-400">
                      ₹{row.average_purchase_price?.toFixed(2)}
                    </td>
                    <td className="px-4 py-2">
                      <span
                        className={`px-1.5 py-0.5 rounded text-[10px] font-bold font-mono ${
                          row.validation_status === "VALID"
                            ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/20"
                            : row.validation_status === "WARNING"
                            ? "bg-amber-500/10 text-amber-400 border border-amber-500/20"
                            : "bg-rose-500/10 text-rose-400 border border-rose-500/20"
                        }`}
                      >
                        {row.validation_status}
                      </span>
                    </td>
                    <td className="px-4 py-2 text-slate-400 text-[11px] truncate max-w-xs">
                      {row.validation_message}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Upload Confirmation Diffs Card */}
      {uploadResult && uploadResult.diffs && uploadResult.diffs.length > 0 && (
        <div className="rounded-xl bg-[#0D1322] border border-emerald-500/30 p-5 space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-[#1E293B]">
            <div>
              <h3 className="text-sm font-bold text-emerald-400 flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4" />
                Import Committed: Comparison vs Historical Holdings
              </h3>
              <p className="text-xs text-slate-400">
                Tracked deltas between previous and newly imported portfolio positions
              </p>
            </div>
          </div>

          <div className="border border-[#1E293B] rounded-lg overflow-x-auto bg-[#080C16]">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#121A2D] text-slate-400 border-b border-[#1E293B]">
                <tr>
                  <th className="px-4 py-2.5">Client</th>
                  <th className="px-4 py-2.5">Symbol</th>
                  <th className="px-4 py-2.5 text-right">Previous Qty</th>
                  <th className="px-4 py-2.5 text-right">New Qty</th>
                  <th className="px-4 py-2.5 text-right">Delta Total</th>
                  <th className="px-4 py-2.5 text-right">New Available Qty</th>
                  <th className="px-4 py-2.5 text-right">Delta Available</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1E293B]">
                {uploadResult.diffs.map((d: any, i: number) => (
                  <tr key={i} className="hover:bg-[#121A2D]/50 transition">
                    <td className="px-4 py-2 font-mono font-bold text-white">{d.client_code}</td>
                    <td className="px-4 py-2 font-mono text-indigo-400">{d.symbol}</td>
                    <td className="px-4 py-2 text-right font-mono text-slate-400">{formatNumber(d.prev_quantity)}</td>
                    <td className="px-4 py-2 text-right font-mono text-slate-200 font-bold">{formatNumber(d.new_quantity)}</td>
                    <td className="px-4 py-2 text-right font-mono font-bold">
                      <span className={d.change_quantity >= 0 ? "text-emerald-400" : "text-rose-400"}>
                        {d.change_quantity > 0 ? "+" : ""}{formatNumber(d.change_quantity)}
                      </span>
                    </td>
                    <td className="px-4 py-2 text-right font-mono text-emerald-400">{formatNumber(d.new_available_quantity)}</td>
                    <td className="px-4 py-2 text-right font-mono font-bold">
                      <span className={d.change_available_quantity >= 0 ? "text-emerald-400" : "text-rose-400"}>
                        {d.change_available_quantity > 0 ? "+" : ""}{formatNumber(d.change_available_quantity)}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Historical Uploads Table */}
      <div className="rounded-xl bg-[#0D1322] border border-[#1E293B] overflow-hidden">
        <div className="px-5 py-4 border-b border-[#1E293B] flex items-center justify-between bg-[#121A2D]">
          <div>
            <h3 className="text-sm font-semibold text-white">Historical Portfolio Uploads</h3>
            <p className="text-[11px] text-slate-400">Audit trail of institutional portfolio ingestion</p>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#080C16] text-slate-400 border-b border-[#1E293B]">
              <tr>
                <th className="px-5 py-3">Timestamp</th>
                <th className="px-5 py-3">Filename</th>
                <th className="px-5 py-3">Format</th>
                <th className="px-5 py-3 text-right">Total Rows</th>
                <th className="px-5 py-3 text-right">Valid Rows</th>
                <th className="px-5 py-3 text-right">Errors</th>
                <th className="px-5 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1E293B]">
              {history.map((h) => (
                <tr key={h.id} className="hover:bg-[#121A2D] transition">
                  <td className="px-5 py-3 font-mono text-slate-400">{formatDate(h.created_at)}</td>
                  <td className="px-5 py-3 font-medium text-white flex items-center space-x-2">
                    <FileText className="w-3.5 h-3.5 text-slate-400" />
                    <span>{h.filename}</span>
                  </td>
                  <td className="px-5 py-3 font-mono text-slate-400">{h.file_format}</td>
                  <td className="px-5 py-3 text-right font-mono text-slate-300">{h.total_rows}</td>
                  <td className="px-5 py-3 text-right font-mono text-emerald-400">{h.valid_rows}</td>
                  <td className="px-5 py-3 text-right font-mono text-rose-400">{h.error_count}</td>
                  <td className="px-5 py-3">
                    <span className="px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 text-[10px] font-bold">
                      {h.status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
