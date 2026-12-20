"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { FolderPlus, Loader2, Mic, RefreshCw } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { VoiceWorkspacePanel } from "@/components/voice/VoiceWorkspacePanel";
import { IntentConfirmationCard } from "@/components/workflow/IntentConfirmationCard";
import { StatusBadge } from "@/components/workflow/StatusBadge";
import { WorkflowStepper } from "@/components/workflow/WorkflowStepper";
import { apiClient, ApiError } from "@/lib/api";
import { ProjectOut, TaskOut, WorkflowEventOut } from "@/lib/types";

export default function DashboardPage() {
  const [projects, setProjects] = useState<ProjectOut[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState<string>("");
  const [tasks, setTasks] = useState<TaskOut[]>([]);
  const [activeTask, setActiveTask] = useState<TaskOut | null>(null);
  const [events, setEvents] = useState<WorkflowEventOut[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [showNewProject, setShowNewProject] = useState(false);
  const [newProjectName, setNewProjectName] = useState("");
  const [creatingProject, setCreatingProject] = useState(false);

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [projList, taskList] = await Promise.all([
        apiClient.listProjects(),
        apiClient.listTasks(),
      ]);
      setProjects(projList);
      if (projList.length > 0 && !selectedProjectId) {
        setSelectedProjectId(projList[0].id);
      }
      setTasks(taskList);
      if (taskList.length > 0) {
        const latest = taskList[0];
        setActiveTask(latest);
        const evs = await apiClient.getTaskEvents(latest.id);
        setEvents(evs);
      }
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Unable to connect to the FastAPI backend on http://127.0.0.1:8000."
      );
    } finally {
      setLoading(false);
    }
  }, [selectedProjectId]);

  useEffect(() => {
    loadWorkspace();
  }, [loadWorkspace]);

  const handleTaskCreated = async (task: TaskOut) => {
    setActiveTask(task);
    setTasks((prev) => [task, ...prev]);
    try {
      const evs = await apiClient.getTaskEvents(task.id);
      setEvents(evs);
    } catch {
      // ignore event load failure
    }
  };

  const handleIntentConfirmed = async (updated: TaskOut) => {
    setActiveTask(updated);
    setTasks((prev) => prev.map((t) => (t.id === updated.id ? updated : t)));
    try {
      const evs = await apiClient.getTaskEvents(updated.id);
      setEvents(evs);
    } catch {
      // ignore
    }
  };

  const handleCreateProject = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newProjectName.trim()) return;
    setCreatingProject(true);
    try {
      const proj = await apiClient.createProject({ name: newProjectName.trim() });
      setProjects((prev) => [proj, ...prev]);
      setSelectedProjectId(proj.id);
      setNewProjectName("");
      setShowNewProject(false);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create project.");
    } finally {
      setCreatingProject(false);
    }
  };

  return (
    <AppShell
      title="Overview"
      subtitle="Voice-first AI content workspace — local-first, zero mandatory paid APIs"
    >
      <div className="space-y-6">
        {/* Top Greeting & Project Selector */}
        <section className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div>
            <h2 className="text-2xl font-semibold text-ink">What would you like to create today?</h2>
            <p className="text-sm text-slate mt-1">
              Start with a voice or text command to create a researched, multi-design content package.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <select
              aria-label="Active Project Workspace"
              value={selectedProjectId}
              onChange={(e) => setSelectedProjectId(e.target.value)}
              className="rounded-xl border border-borderLight bg-surface px-3 py-2 text-sm text-ink focus:border-brandBlue focus:outline-none"
            >
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>

            <button
              type="button"
              onClick={() => setShowNewProject((v) => !v)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-borderLight bg-surface px-3.5 py-2 text-sm font-medium text-ink hover:bg-canvas"
            >
              <FolderPlus className="h-4 w-4 text-brandBlue" aria-hidden="true" />
              <span>New Project</span>
            </button>

            <Link
              href="/voice"
              className="inline-flex items-center gap-1.5 rounded-xl bg-brandBlue px-4 py-2 text-sm font-medium text-white hover:bg-brandBlueHover"
            >
              <Mic className="h-4 w-4" aria-hidden="true" />
              <span>Voice Workspace</span>
            </Link>
          </div>
        </section>

        {showNewProject && (
          <form
            onSubmit={handleCreateProject}
            className="rounded-2xl border border-borderLight bg-surface p-4 flex flex-col sm:flex-row items-stretch sm:items-center gap-3"
          >
            <input
              type="text"
              required
              placeholder="Project workspace name (e.g., Q1 AI Engineering)"
              value={newProjectName}
              onChange={(e) => setNewProjectName(e.target.value)}
              className="flex-1 rounded-xl border border-borderLight px-3.5 py-2 text-sm text-ink focus:border-brandBlue focus:outline-none"
            />
            <button
              type="submit"
              disabled={creatingProject}
              className="rounded-xl bg-brandBlue px-4 py-2 text-sm font-medium text-white hover:bg-brandBlueHover disabled:opacity-50"
            >
              {creatingProject ? "Creating..." : "Create Workspace"}
            </button>
          </form>
        )}

        {error && (
          <div
            role="alert"
            className="flex items-center justify-between gap-4 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
          >
            <span>{error}</span>
            <button
              type="button"
              onClick={loadWorkspace}
              className="inline-flex items-center gap-1.5 rounded-lg border border-red-200 bg-white px-3 py-1 text-xs font-medium text-red-700 hover:bg-red-50"
            >
              <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
              Retry
            </button>
          </div>
        )}

        {/* Voice Command Panel */}
        <VoiceWorkspacePanel
          projectId={selectedProjectId || undefined}
          onTaskCreated={handleTaskCreated}
        />

        {/* Active Task + Intent Confirmation */}
        {activeTask && (
          <div className="space-y-4">
            <div className="rounded-2xl border border-borderLight bg-surface p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <div className="text-xs font-medium text-slate uppercase tracking-wider">Current Task</div>
                <div className="text-base font-semibold text-ink mt-0.5">{activeTask.title}</div>
                <div className="text-xs text-slate mt-1">
                  Niche: {activeTask.niche} • Region: {activeTask.region || "Global"} • Platforms:{" "}
                  {activeTask.platforms.join(", ")}
                </div>
              </div>
              <div className="flex items-center gap-3">
                <StatusBadge status={activeTask.status} />
                <span className="text-xs text-slate">
                  Stage: {activeTask.current_stage || "intent_confirmation"}
                </span>
              </div>
            </div>

            <IntentConfirmationCard task={activeTask} onConfirmed={handleIntentConfirmed} />
          </div>
        )}

        {/* Workflow Summary */}
        <WorkflowStepper task={activeTask} events={events} />

        {/* Recent Tasks */}
        <section className="rounded-2xl border border-borderLight bg-surface p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-ink">Recent Tasks</h2>
            <Link href="/history" className="text-xs font-medium text-brandBlue hover:underline">
              View All History
            </Link>
          </div>

          {loading ? (
            <div className="flex items-center gap-2 text-sm text-slate py-4">
              <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
              <span>Loading workspace tasks...</span>
            </div>
          ) : tasks.length === 0 ? (
            <p className="text-sm text-slate py-2">
              No tasks yet. Record a voice command or enter text above to create your first content task.
            </p>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {tasks.slice(0, 6).map((t) => (
                <button
                  key={t.id}
                  type="button"
                  onClick={async () => {
                    setActiveTask(t);
                    try {
                      setEvents(await apiClient.getTaskEvents(t.id));
                    } catch {
                      setEvents([]);
                    }
                  }}
                  className={`text-left rounded-xl border p-4 transition-colors ${
                    activeTask?.id === t.id
                      ? "border-brandBlue bg-brandBlueSoft/40"
                      : "border-borderLight bg-surface hover:bg-canvas"
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="text-sm font-semibold text-ink line-clamp-1">{t.title}</div>
                    <StatusBadge status={t.status} />
                  </div>
                  <div className="text-xs text-slate mt-1.5">
                    {t.niche} • {t.region || "Global"}
                  </div>
                  <div className="text-[11px] text-slate mt-2">
                    Created {new Date(t.created_at).toLocaleString()}
                  </div>
                </button>
              ))}
            </div>
          )}
        </section>
      </div>
    </AppShell>
  );
}
