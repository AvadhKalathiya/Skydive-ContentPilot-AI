"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Loader2, PackageCheck } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { StatusBadge } from "@/components/workflow/StatusBadge";
import { apiClient, ApiError } from "@/lib/api";
import { TaskOut } from "@/lib/types";

export default function AssetsPage() {
  const [task, setTask] = useState<TaskOut | null>(null);
  const [report, setReport] = useState<{
    overall_status: string;
    outputs: Record<string, string>;
    missing_assets: string[];
  } | null>(null);
  const [files, setFiles] = useState<{ relative_path: string; size_bytes: number; sha256: string }[]>([]);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const tasks = await apiClient.listTasks();
      const latest = tasks[0] || null;
      setTask(latest);
      if (latest) {
        const [fList, qr] = await Promise.all([
          apiClient.getTaskFiles(latest.id).catch(() => []),
          apiClient.getQualityReport(latest.id).catch(() => null),
        ]);
        setFiles(fList);
        setReport(qr);
      }
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleExport = async () => {
    if (!task) return;
    setExporting(true);
    setError(null);
    try {
      await apiClient.exportTask(task.id);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Export failed.");
    } finally {
      setExporting(false);
    }
  };

  return (
    <AppShell title="Asset Manager" subtitle="Validate assets, inspect quality reports, and export final project folder">
      <div className="space-y-5">
        <div className="rounded-2xl border border-borderLight bg-surface p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-base font-semibold text-ink">Quality Validation & Final Export (A08)</h2>
              {task && <p className="text-xs text-slate mt-0.5">Task: {task.title}</p>}
            </div>
            <div className="flex items-center gap-3">
              {report && <StatusBadge status={report.overall_status} />}
              {task && (
                <button
                  type="button"
                  disabled={exporting}
                  onClick={handleExport}
                  className="inline-flex items-center gap-2 rounded-xl bg-brandBlue px-4 py-2 text-xs font-medium text-white hover:bg-brandBlueHover disabled:opacity-50"
                >
                  {exporting ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <PackageCheck className="h-3.5 w-3.5" />}
                  <span>{exporting ? "Exporting..." : "Run Final Export & Quality Check"}</span>
                </button>
              )}
            </div>
          </div>

          {error && (
            <div role="alert" className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
              {error}
            </div>
          )}

          {report && (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 pt-2">
              {Object.entries(report.outputs).map(([k, v]) => (
                <div key={k} className="rounded-xl border border-borderLight bg-canvas px-4 py-3 flex items-center justify-between text-xs">
                  <span className="font-medium text-ink">{k}</span>
                  <span className={v === "valid" ? "text-green-700 font-semibold" : "text-amber-700 font-semibold"}>
                    {v}
                  </span>
                </div>
              ))}
            </div>
          )}

          {files.length > 0 && (
            <div className="pt-3 border-t border-borderLight">
              <h3 className="text-xs font-semibold text-slate uppercase tracking-wider mb-2">
                Workspace Files ({files.length})
              </h3>
              <ul className="space-y-1 text-xs text-slate">
                {files.map((f) => (
                  <li key={f.relative_path} className="flex items-center justify-between gap-4">
                    <code className="text-ink">{f.relative_path}</code>
                    <span>{f.size_bytes} B</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
}
