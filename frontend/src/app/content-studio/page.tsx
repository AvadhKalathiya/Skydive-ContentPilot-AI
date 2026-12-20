"use client";

import React, { Suspense, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { CheckCircle2, Loader2, Save } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { StatusBadge } from "@/components/workflow/StatusBadge";
import { apiClient, ApiError } from "@/lib/api";
import { TaskOut } from "@/lib/types";

function ContentStudioInner() {
  const searchParams = useSearchParams();
  const taskIdParam = searchParams.get("taskId");
  const [task, setTask] = useState<TaskOut | null>(null);
  const [contentStatus, setContentStatus] = useState("not_started");
  const [version, setVersion] = useState<number>(1);
  const [brief, setBrief] = useState<{
    selected_topic: string;
    headline: string;
    hook: string;
    verified_facts: string[];
    ai_interpretation: string[];
    linkedin_post: string;
    instagram_caption: string;
    hashtags: string[];
    call_to_action: string;
  } | null>(null);
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [approving, setApproving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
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
        const res = await apiClient.getTaskContent(target.id);
        setContentStatus(res.status);
        setVersion(res.version || 1);
        setBrief(res.content);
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

  const handleSaveEdits = async () => {
    if (!task || !brief) return;
    setSaving(true);
    setSavedMsg(null);
    setError(null);
    try {
      const res = await apiClient.updateTaskContent(task.id, {
        headline: brief.headline,
        hook: brief.hook,
        linkedin_post: brief.linkedin_post,
        instagram_caption: brief.instagram_caption,
        call_to_action: brief.call_to_action,
      });
      setVersion(res.version);
      setContentStatus(res.status);
      setSavedMsg(`Saved as version ${res.version}.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save content edits.");
    } finally {
      setSaving(false);
    }
  };

  const handleApprove = async () => {
    if (!task) return;
    setApproving(true);
    setError(null);
    try {
      await apiClient.approveContent(task.id);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to approve content.");
    } finally {
      setApproving(false);
    }
  };

  return (
    <AppShell title="Content Studio" subtitle="Review, edit, and approve your Master Content Brief">
      <div className="space-y-5">
        <div className="rounded-2xl border border-borderLight bg-surface p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-base font-semibold text-ink">
                Master Content Brief (A04 & A05) {brief ? `— v${version}` : ""}
              </h2>
              {task && <p className="text-xs text-slate mt-0.5">Task: {task.title}</p>}
            </div>
            <div className="flex flex-wrap items-center gap-3">
              {task && <StatusBadge status={contentStatus} />}
              {brief && (
                <button
                  type="button"
                  disabled={saving}
                  onClick={handleSaveEdits}
                  className="inline-flex items-center gap-2 rounded-xl border border-borderLight bg-surface px-3.5 py-2 text-xs font-medium text-ink hover:bg-canvas disabled:opacity-50"
                >
                  {saving ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Save className="h-3.5 w-3.5" />}
                  <span>Save Changes</span>
                </button>
              )}
              {brief && contentStatus !== "approved" && (
                <button
                  type="button"
                  disabled={approving}
                  onClick={handleApprove}
                  className="inline-flex items-center gap-2 rounded-xl bg-brandBlue px-4 py-2 text-xs font-medium text-white hover:bg-brandBlueHover disabled:opacity-50"
                >
                  {approving ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <CheckCircle2 className="h-3.5 w-3.5" />}
                  <span>{approving ? "Rendering Local Design..." : "Approve Content & Generate Design"}</span>
                </button>
              )}
              {contentStatus === "approved" && (
                <Link
                  href={task ? `/design-studio?taskId=${encodeURIComponent(task.id)}` : "/design-studio"}
                  className="rounded-xl bg-brandBlue px-4 py-2 text-xs font-medium text-white hover:bg-brandBlueHover"
                >
                  Open Design Studio →
                </Link>
              )}
            </div>
          </div>

          {savedMsg && (
            <div role="status" className="rounded-xl border border-green-200 bg-green-50 px-4 py-2.5 text-xs text-green-800">
              {savedMsg}
            </div>
          )}

          {error && (
            <div role="alert" className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
              {error}
            </div>
          )}

          {!brief ? (
            <p className="text-sm text-slate">
              No generated content brief yet. Run research in{" "}
              <Link href="/research" className="text-brandBlue font-medium hover:underline">
                Research Workspace
              </Link>{" "}
              first.
            </p>
          ) : (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 pt-2">
              <div className="space-y-4">
                <div>
                  <label htmlFor="brief-headline" className="block text-xs font-semibold text-slate uppercase">
                    Headline
                  </label>
                  <input
                    id="brief-headline"
                    type="text"
                    value={brief.headline}
                    onChange={(e) => setBrief({ ...brief, headline: e.target.value })}
                    className="mt-1 w-full rounded-xl border border-borderLight bg-surface px-3 py-2 text-sm font-semibold text-ink focus:border-brandBlue focus:outline-none"
                  />
                </div>
                <div>
                  <label htmlFor="brief-linkedin" className="block text-xs font-semibold text-slate uppercase">
                    LinkedIn Post
                  </label>
                  <textarea
                    id="brief-linkedin"
                    rows={6}
                    value={brief.linkedin_post}
                    onChange={(e) => setBrief({ ...brief, linkedin_post: e.target.value })}
                    className="mt-1 w-full rounded-xl border border-borderLight bg-surface p-3 text-xs text-ink focus:border-brandBlue focus:outline-none"
                  />
                </div>
                <div>
                  <label htmlFor="brief-instagram" className="block text-xs font-semibold text-slate uppercase">
                    Instagram Caption
                  </label>
                  <textarea
                    id="brief-instagram"
                    rows={4}
                    value={brief.instagram_caption}
                    onChange={(e) => setBrief({ ...brief, instagram_caption: e.target.value })}
                    className="mt-1 w-full rounded-xl border border-borderLight bg-surface p-3 text-xs text-ink focus:border-brandBlue focus:outline-none"
                  />
                </div>
              </div>

              <div className="space-y-4">
                <div className="rounded-xl border border-green-200 bg-green-50/50 p-4 space-y-2">
                  <div className="text-xs font-semibold text-green-800 uppercase">
                    Verified Facts (Source-Backed)
                  </div>
                  <ul className="list-disc pl-4 space-y-1 text-xs text-ink">
                    {brief.verified_facts.map((f, i) => (
                      <li key={i}>{f}</li>
                    ))}
                  </ul>
                </div>

                <div className="rounded-xl border border-blue-200 bg-brandBlueSoft/50 p-4 space-y-2">
                  <div className="text-xs font-semibold text-brandBlue uppercase">
                    AI-Generated Interpretation
                  </div>
                  <ul className="list-disc pl-4 space-y-1 text-xs text-ink">
                    {brief.ai_interpretation.map((f, i) => (
                      <li key={i}>{f}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
}

export default function ContentStudioPage() {
  return (
    <Suspense fallback={<AppShell title="Content Studio" subtitle="Loading task content..."><div /></AppShell>}>
      <ContentStudioInner />
    </Suspense>
  );
}
