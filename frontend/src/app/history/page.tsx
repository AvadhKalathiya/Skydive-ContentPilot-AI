"use client";

import React, { useEffect, useMemo, useState } from "react";
import { Loader2, Search } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { StatusBadge } from "@/components/workflow/StatusBadge";
import { apiClient, ApiError } from "@/lib/api";
import { TaskOut } from "@/lib/types";

export default function HistoryPage() {
  const [tasks, setTasks] = useState<TaskOut[]>([]);
  const [query, setQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiClient
      .listTasks()
      .then((res) => setTasks(res))
      .catch((err) => setError(err instanceof ApiError ? err.message : "Failed to load task history."))
      .finally(() => setLoading(false));
  }, []);

  const filtered = useMemo(() => {
    return tasks.filter((t) => {
      const matchesStatus = statusFilter === "all" || t.status === statusFilter;
      const q = query.trim().toLowerCase();
      const matchesQuery =
        !q ||
        t.title.toLowerCase().includes(q) ||
        t.niche.toLowerCase().includes(q) ||
        (t.selected_topic || "").toLowerCase().includes(q);
      return matchesStatus && matchesQuery;
    });
  }, [tasks, query, statusFilter]);

  return (
    <AppShell title="Project History" subtitle="Search and inspect past content production tasks">
      <div className="rounded-2xl border border-borderLight bg-surface p-6 space-y-5">
        <div className="flex flex-col sm:flex-row gap-3 justify-between">
          <div className="relative flex-1 max-w-md">
            <Search className="h-4 w-4 text-slate absolute left-3 top-1/2 -translate-y-1/2" aria-hidden="true" />
            <input
              type="text"
              placeholder="Search by title, niche, or topic..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              className="w-full rounded-xl border border-borderLight bg-surface pl-9 pr-3 py-2 text-sm text-ink focus:border-brandBlue focus:outline-none"
            />
          </div>

          <select
            aria-label="Filter by status"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-xl border border-borderLight bg-surface px-3 py-2 text-sm text-ink focus:border-brandBlue focus:outline-none"
          >
            <option value="all">All Statuses</option>
            <option value="waiting_for_user">Waiting for User</option>
            <option value="queued">Queued</option>
            <option value="running">In Progress</option>
            <option value="completed">Completed</option>
            <option value="partially_completed">Partially Completed</option>
            <option value="failed">Failed</option>
          </select>
        </div>

        {error && (
          <div role="alert" className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        {loading ? (
          <div className="flex items-center gap-2 text-sm text-slate py-6">
            <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
            <span>Loading tasks...</span>
          </div>
        ) : filtered.length === 0 ? (
          <p className="text-sm text-slate py-6">No matching tasks found.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-borderLight text-xs text-slate uppercase">
                <tr>
                  <th className="py-3 pr-4">Task</th>
                  <th className="py-3 pr-4">Niche / Topic</th>
                  <th className="py-3 pr-4">Region</th>
                  <th className="py-3 pr-4">Stage</th>
                  <th className="py-3 pr-4">Status</th>
                  <th className="py-3">Created</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-borderLight">
                {filtered.map((t) => (
                  <tr key={t.id} className="hover:bg-canvas/60">
                    <td className="py-3 pr-4 font-medium text-ink">{t.title}</td>
                    <td className="py-3 pr-4 text-slate">
                      {t.niche}
                      {t.selected_topic ? ` — ${t.selected_topic}` : ""}
                    </td>
                    <td className="py-3 pr-4 text-slate">{t.region || "Global"}</td>
                    <td className="py-3 pr-4 text-slate">{t.current_stage || "—"}</td>
                    <td className="py-3 pr-4">
                      <StatusBadge status={t.status} />
                    </td>
                    <td className="py-3 text-xs text-slate">
                      {new Date(t.created_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </AppShell>
  );
}
