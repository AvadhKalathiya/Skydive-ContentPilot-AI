"use client";

import React, { Suspense, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Copy, ExternalLink, Loader2, Palette, Sparkles, Upload } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { StatusBadge } from "@/components/workflow/StatusBadge";
import { apiClient, ApiError } from "@/lib/api";
import { TaskOut } from "@/lib/types";

function DesignStudioInner() {
  const searchParams = useSearchParams();
  const taskIdParam = searchParams.get("taskId");
  const [task, setTask] = useState<TaskOut | null>(null);
  const [workflows, setWorkflows] = useState<Record<string, { status: string; asset_id?: string | null }>>({
    canva: { status: "not_started" },
    chatgpt: { status: "not_started" },
    html_css: { status: "not_started" },
  });
  const [prompts, setPrompts] = useState<{
    canva?: { headline?: string; instructions?: string } | null;
    chatgpt?: { prompt?: string } | null;
  }>({});
  const [busy, setBusy] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadLatest = useCallback(async () => {
    try {
      let target: TaskOut | null = null;
      if (taskIdParam) {
        target = await apiClient.getTask(taskIdParam);
      } else {
        const tasks = await apiClient.listTasks();
        target = tasks[0] || null;
      }
      setTask(target);
      if (target) {
        const [list, pData] = await Promise.all([
          apiClient.getDesignWorkflows(target.id),
          apiClient.getDesignPrompts(target.id).catch(() => ({})),
        ]);
        const map: Record<string, { status: string; asset_id?: string | null }> = {
          canva: { status: "not_started" },
          chatgpt: { status: "not_started" },
          html_css: { status: "not_started" },
        };
        list.forEach((w) => {
          map[w.workflow_type] = { status: w.status, asset_id: w.asset_id };
        });
        setWorkflows(map);
        setPrompts(pData);
      }
    } catch {
      // ignore initial offline
    }
  }, [taskIdParam]);

  useEffect(() => {
    loadLatest();
  }, [loadLatest]);

  const copyText = async (text: string, label: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setMessage(`${label} copied to clipboard.`);
    } catch {
      setError("Clipboard copy failed; please copy manually.");
    }
  };

  const selectedDeliverables = task?.specification?.deliverables ?? [
    "canva_design",
    "chatgpt_image",
    "html_css_design",
  ];
  const isCanvaSelected = selectedDeliverables.includes("canva_design");
  const isChatGptSelected = selectedDeliverables.includes("chatgpt_image");
  const isHtmlCssSelected = selectedDeliverables.includes("html_css_design");

  const handleOpenExternal = async (type: "canva" | "chatgpt") => {
    if (!task) return;
    if ((type === "canva" && !isCanvaSelected) || (type === "chatgpt" && !isChatGptSelected)) {
      setError(`${type === "canva" ? "Canva" : "ChatGPT"} workflow is not selected for this task.`);
      return;
    }
    setBusy(type);
    setError(null);
    setMessage(null);
    try {
      await apiClient.openBrowserTab(task.id, type);
      setMessage(
        `${type === "canva" ? "Canva" : "ChatGPT"} opened in the controlled browser. Complete your design, download it, and import it below.`
      );
      await loadLatest();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : `Failed to open ${type}.`);
    } finally {
      setBusy(null);
    }
  };

  const handleRenderLocal = async () => {
    if (!task) return;
    if (!isHtmlCssSelected) {
      setError("HTML/CSS workflow is not selected for this task.");
      return;
    }
    setBusy("html_css");
    setError(null);
    setMessage(null);
    try {
      await apiClient.renderHtmlDesign(task.id, {
        template_id: "editorial_card",
        width: 1080,
        height: 1080,
        output_format: "png",
      });
      setMessage("Local HTML/CSS graphic rendered and validated with Pillow.");
      await loadLatest();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to render local HTML/CSS design.");
    } finally {
      setBusy(null);
    }
  };

  const handleImport = async (type: "canva" | "chatgpt", file: File | null) => {
    if (!task || !file) return;
    if ((type === "canva" && !isCanvaSelected) || (type === "chatgpt" && !isChatGptSelected)) {
      setError(`Cannot import ${type === "canva" ? "Canva" : "ChatGPT"} asset: workflow is not selected for this task.`);
      return;
    }
    setBusy(`import_${type}`);
    setError(null);
    setMessage(null);
    try {
      const res = await apiClient.importDesignAsset(task.id, type, file);
      setMessage(
        `${type === "canva" ? "Canva" : "ChatGPT"} image imported & validated (${res.width}x${res.height}).`
      );
      await loadLatest();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Image validation failed.");
    } finally {
      setBusy(null);
    }
  };

  return (
    <AppShell
      title="Design Studio"
      subtitle="Three coordinated design workspaces: Canva, ChatGPT, and Local HTML/CSS"
    >
      <div className="space-y-5">
        {!task ? (
          <div className="rounded-2xl border border-borderLight bg-surface p-6 text-sm text-slate">
            No active task found.{" "}
            <Link href="/voice" className="text-brandBlue font-medium hover:underline">
              Create a task
            </Link>{" "}
            first.
          </div>
        ) : (
          <div className="rounded-2xl border border-borderLight bg-surface p-5 flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="text-xs text-slate uppercase font-medium">Active Project Task</div>
              <div className="text-base font-semibold text-ink">{task.title}</div>
            </div>
            <StatusBadge status={task.status} />
          </div>
        )}

        {message && (
          <div role="status" className="rounded-xl border border-blue-200 bg-brandBlueSoft px-4 py-3 text-sm text-brandBlue">
            {message}
          </div>
        )}

        {error && (
          <div role="alert" className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          {/* Card 1: Canva */}
          <div
            aria-disabled={!isCanvaSelected}
            className={`rounded-2xl border border-borderLight bg-surface p-5 flex flex-col justify-between space-y-4 ${
              !isCanvaSelected ? "opacity-60" : ""
            }`}
          >
            <div className="space-y-3">
              <div className="flex items-center justify-between gap-2">
                <h2 className="text-sm font-semibold text-ink flex items-center gap-2">
                  <Palette className="h-4 w-4 text-brandBlue" aria-hidden="true" />
                  <span>Canva (User-Assisted)</span>
                </h2>
                <StatusBadge status={isCanvaSelected ? workflows.canva.status : "optional"} />
              </div>
              {!isCanvaSelected && (
                <div className="text-[11px] font-medium text-slate">
                  Unselected / Optional for this task
                </div>
              )}
              <p className="text-xs text-slate leading-relaxed">
                Choose a template, customize your design in Canva, download it, and import it here.
              </p>
              {prompts.canva?.instructions && (
                <div className="rounded-xl border border-borderLight bg-canvas p-3 text-xs text-ink space-y-2">
                  <p className="line-clamp-3">{prompts.canva.instructions}</p>
                  <button
                    type="button"
                    onClick={() => copyText(prompts.canva?.instructions || "", "Canva design brief")}
                    className="inline-flex items-center gap-1 text-brandBlue font-medium hover:underline"
                  >
                    <Copy className="h-3 w-3" /> Copy Brief
                  </button>
                </div>
              )}
              {task && workflows.canva.asset_id && (
                /* eslint-disable-next-line @next/next/no-img-element */
                <img
                  src={apiClient.getAssetPreviewUrl(task.id, workflows.canva.asset_id)}
                  alt="Canva imported design preview"
                  className="w-full h-40 object-contain rounded-xl border border-borderLight bg-canvas"
                />
              )}
            </div>
            <div className="space-y-2 pt-2 border-t border-borderLight">
              <button
                type="button"
                disabled={!task || !isCanvaSelected || busy !== null}
                onClick={() => handleOpenExternal("canva")}
                className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-brandBlue px-3.5 py-2 text-xs font-medium text-white hover:bg-brandBlueHover disabled:opacity-50"
              >
                {busy === "canva" ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <ExternalLink className="h-3.5 w-3.5" />}
                <span>Open Canva Tab</span>
              </button>
              <label
                className={`w-full inline-flex items-center justify-center gap-2 rounded-xl border border-borderLight bg-surface px-3.5 py-2 text-xs font-medium text-ink ${
                  !task || !isCanvaSelected || busy !== null ? "opacity-50 cursor-not-allowed" : "hover:bg-canvas cursor-pointer"
                }`}
              >
                <Upload className="h-3.5 w-3.5" />
                <span>{busy === "import_canva" ? "Validating..." : "Import Canva Download"}</span>
                <input
                  type="file"
                  accept="image/png,image/jpeg,image/webp"
                  className="hidden"
                  disabled={!task || !isCanvaSelected || busy !== null}
                  onChange={(e) => handleImport("canva", e.target.files?.[0] || null)}
                />
              </label>
            </div>
          </div>

          {/* Card 2: ChatGPT */}
          <div
            aria-disabled={!isChatGptSelected}
            className={`rounded-2xl border border-borderLight bg-surface p-5 flex flex-col justify-between space-y-4 ${
              !isChatGptSelected ? "opacity-60" : ""
            }`}
          >
            <div className="space-y-3">
              <div className="flex items-center justify-between gap-2">
                <h2 className="text-sm font-semibold text-ink flex items-center gap-2">
                  <Sparkles className="h-4 w-4 text-brandBlue" aria-hidden="true" />
                  <span>ChatGPT (User-Assisted)</span>
                </h2>
                <StatusBadge status={isChatGptSelected ? workflows.chatgpt.status : "optional"} />
              </div>
              {!isChatGptSelected && (
                <div className="text-[11px] font-medium text-slate">
                  Unselected / Optional for this task
                </div>
              )}
              <p className="text-xs text-slate leading-relaxed">
                Submit the prepared image prompt in ChatGPT, download the generated image, and import it here.
              </p>
              {prompts.chatgpt?.prompt && (
                <div className="rounded-xl border border-borderLight bg-canvas p-3 text-xs text-ink space-y-2">
                  <p className="line-clamp-3">{prompts.chatgpt.prompt}</p>
                  <button
                    type="button"
                    onClick={() => copyText(prompts.chatgpt?.prompt || "", "ChatGPT image prompt")}
                    className="inline-flex items-center gap-1 text-brandBlue font-medium hover:underline"
                  >
                    <Copy className="h-3 w-3" /> Copy Prompt
                  </button>
                </div>
              )}
              {task && workflows.chatgpt.asset_id && (
                /* eslint-disable-next-line @next/next/no-img-element */
                <img
                  src={apiClient.getAssetPreviewUrl(task.id, workflows.chatgpt.asset_id)}
                  alt="ChatGPT imported image preview"
                  className="w-full h-40 object-contain rounded-xl border border-borderLight bg-canvas"
                />
              )}
            </div>
            <div className="space-y-2 pt-2 border-t border-borderLight">
              <button
                type="button"
                disabled={!task || !isChatGptSelected || busy !== null}
                onClick={() => handleOpenExternal("chatgpt")}
                className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-brandBlue px-3.5 py-2 text-xs font-medium text-white hover:bg-brandBlueHover disabled:opacity-50"
              >
                {busy === "chatgpt" ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <ExternalLink className="h-3.5 w-3.5" />}
                <span>Open ChatGPT Tab</span>
              </button>
              <label
                className={`w-full inline-flex items-center justify-center gap-2 rounded-xl border border-borderLight bg-surface px-3.5 py-2 text-xs font-medium text-ink ${
                  !task || !isChatGptSelected || busy !== null ? "opacity-50 cursor-not-allowed" : "hover:bg-canvas cursor-pointer"
                }`}
              >
                <Upload className="h-3.5 w-3.5" />
                <span>{busy === "import_chatgpt" ? "Validating..." : "Import ChatGPT Download"}</span>
                <input
                  type="file"
                  accept="image/png,image/jpeg,image/webp"
                  className="hidden"
                  disabled={!task || !isChatGptSelected || busy !== null}
                  onChange={(e) => handleImport("chatgpt", e.target.files?.[0] || null)}
                />
              </label>
            </div>
          </div>

          {/* Card 3: Local HTML/CSS */}
          <div
            aria-disabled={!isHtmlCssSelected}
            className={`rounded-2xl border border-borderLight bg-surface p-5 flex flex-col justify-between space-y-4 ${
              !isHtmlCssSelected ? "opacity-60" : ""
            }`}
          >
            <div className="space-y-3">
              <div className="flex items-center justify-between gap-2">
                <h2 className="text-sm font-semibold text-ink">HTML/CSS (Automated)</h2>
                <StatusBadge status={isHtmlCssSelected ? workflows.html_css.status : "optional"} />
              </div>
              {!isHtmlCssSelected && (
                <div className="text-[11px] font-medium text-slate">
                  Unselected / Optional for this task
                </div>
              )}
              <p className="text-xs text-slate leading-relaxed">
                Generate a local 1080×1080 PNG graphic automatically using HTML, CSS, Playwright, and Pillow.
              </p>
              {task && workflows.html_css.asset_id && (
                /* eslint-disable-next-line @next/next/no-img-element */
                <img
                  src={apiClient.getAssetPreviewUrl(task.id, workflows.html_css.asset_id)}
                  alt="Local HTML/CSS generated design preview"
                  className="w-full h-40 object-contain rounded-xl border border-borderLight bg-canvas"
                />
              )}
            </div>
            <div className="space-y-2 pt-2 border-t border-borderLight">
              <button
                type="button"
                disabled={!task || !isHtmlCssSelected || busy !== null}
                onClick={handleRenderLocal}
                className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-brandBlue px-3.5 py-2 text-xs font-medium text-white hover:bg-brandBlueHover disabled:opacity-50"
              >
                {busy === "html_css" && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                <span>{busy === "html_css" ? "Rendering PNG..." : "Generate Local Design"}</span>
              </button>
            </div>
          </div>
        </div>
      </div>
    </AppShell>
  );
}

export default function DesignStudioPage() {
  return (
    <Suspense fallback={<AppShell title="Design Studio" subtitle="Loading design workspaces..."><div /></AppShell>}>
      <DesignStudioInner />
    </Suspense>
  );
}
