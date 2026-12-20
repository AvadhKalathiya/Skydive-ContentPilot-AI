"use client";

import React, { Suspense, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { ExternalLink, Loader2, Play } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { StatusBadge } from "@/components/workflow/StatusBadge";
import { apiClient, ApiError } from "@/lib/api";
import { TaskOut } from "@/lib/types";

function ResearchInner() {
  const searchParams = useSearchParams();
  const taskIdParam = searchParams.get("taskId");
  const [task, setTask] = useState<TaskOut | null>(null);
  const [sources, setSources] = useState<{ id: string; title: string; url: string; domain: string; retrieved_at: string; summary?: string }[]>([]);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      let target: TaskOut | null = null;
      if (taskIdParam) {
        target = await apiClient.getTask(taskIdParam);
      } else {
        const list = await apiClient.listTasks();
        target = list[0] || null;
      }
      setTask(target);
      if (target) {
        const res = await apiClient.getTaskResearch(target.id);
        setSources(res.sources);
      }
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      }
    }
  }, [taskIdParam]);

  useEffect(() => {
    load();
  }, [load]);

  const handleRunResearch = async () => {
    if (!task) return;
    setRunning(true);
    setError(null);
    try {
      await apiClient.runResearch(task.id);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Research execution failed.");
    } finally {
      setRunning(false);
    }
  };

  return (
    <AppShell title="Research Workspace" subtitle="Source-backed public trend research and topic analysis">
      <div className="space-y-5">
        <div className="rounded-2xl border border-borderLight bg-surface p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-base font-semibold text-ink">Trend Research (A03)</h2>
              {task && (
                <p className="text-xs text-slate mt-0.5">
                  Task: <strong className="text-ink">{task.title}</strong> ({task.niche}, {task.region || "Global"})
                </p>
              )}
            </div>
            <div className="flex items-center gap-3">
              {task && <StatusBadge status={task.status} />}
              {task && task.intent_confirmed && (
                <button
                  type="button"
                  disabled={running}
                  onClick={handleRunResearch}
                  className="inline-flex items-center gap-2 rounded-xl bg-brandBlue px-4 py-2 text-xs font-medium text-white hover:bg-brandBlueHover disabled:opacity-50"
                >
                  {running ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Play className="h-3.5 w-3.5" />}
                  <span>{running ? "Running Research & Content..." : "Run Research & Generate Content"}</span>
                </button>
              )}
            </div>
          </div>

          {(error || (task?.status === "failed" && task.error_summary)) && (
            <div role="alert" className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
              {error || (
                <span>
                  Stage <strong>{task?.current_stage || "research"}</strong> failed: {task?.error_summary}
                </span>
              )}
            </div>
          )}

          {!task ? (
            <p className="text-sm text-slate">
              No active task yet.{" "}
              <Link href="/voice" className="text-brandBlue font-medium hover:underline">
                Create a voice or text task
              </Link>{" "}
              to begin.
            </p>
          ) : !task.intent_confirmed ? (
            <p className="text-sm text-slate">
              Confirm task intent in{" "}
              <Link href="/dashboard" className="text-brandBlue font-medium hover:underline">
                Overview
              </Link>{" "}
              before running research.
            </p>
          ) : sources.length === 0 ? (
            <p className="text-sm text-slate">
              Intent is confirmed. Click <strong>Run Research & Generate Content</strong> to collect public sources.
            </p>
          ) : (
            <div className="space-y-3 pt-2">
              <div className="flex items-center justify-between">
                <h3 className="text-xs font-semibold text-slate uppercase tracking-wider">
                  Collected Sources ({sources.length})
                </h3>
                <Link href="/content-studio" className="text-xs font-medium text-brandBlue hover:underline">
                  Review in Content Studio →
                </Link>
              </div>
              <div className="divide-y divide-borderLight border border-borderLight rounded-xl">
                {sources.map((s) => (
                  <div key={s.id} className="p-4 flex items-start justify-between gap-4">
                    <div className="space-y-1">
                      <div className="text-sm font-medium text-ink">{s.title}</div>
                      {s.summary && <p className="text-xs text-slate">{s.summary}</p>}
                      <div className="text-[11px] text-slate">
                        {s.domain} • Retrieved {new Date(s.retrieved_at).toLocaleString()}
                      </div>
                    </div>
                    <a
                      href={s.url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-xs font-medium text-brandBlue hover:underline shrink-0"
                    >
                      <span>Source</span>
                      <ExternalLink className="h-3 w-3" />
                    </a>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
}

export default function ResearchPage() {
  return (
    <Suspense fallback={<AppShell title="Research Workspace" subtitle="Loading research..."><div /></AppShell>}>
      <ResearchInner />
    </Suspense>
  );
}
