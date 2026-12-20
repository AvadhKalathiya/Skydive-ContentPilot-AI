"use client";

import React, { useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, Loader2 } from "lucide-react";
import { apiClient, ApiError } from "@/lib/api";
import { ContentTaskSpec, TaskOut } from "@/lib/types";
import { StatusBadge } from "./StatusBadge";

const DESIGN_WORKFLOW_OPTIONS = [
  {
    id: "canva_design",
    label: "Canva — User-Assisted",
    description: "Prepares design brief & opens Canva; you customize, download, and import.",
  },
  {
    id: "chatgpt_image",
    label: "ChatGPT Image — User-Assisted",
    description: "Prepares image prompt & opens ChatGPT; you generate, download, and import.",
  },
  {
    id: "html_css_design",
    label: "HTML/CSS — Automated",
    description: "Automatically builds HTML/CSS locally and renders a validated PNG via Playwright.",
  },
] as const;

const DESIGN_DELIVERABLE_IDS = new Set<string>(DESIGN_WORKFLOW_OPTIONS.map((o) => o.id));

interface IntentConfirmationCardProps {
  task: TaskOut;
  onConfirmed: (updated: TaskOut) => void;
}

export function IntentConfirmationCard({ task, onConfirmed }: IntentConfirmationCardProps) {
  const [command, setCommand] = useState(task.confirmed_command || task.transcript || "");
  const [spec, setSpec] = useState<ContentTaskSpec>(
    task.specification || {
      niche: task.niche,
      topic: task.selected_topic || null,
      topic_discovery: !task.selected_topic,
      region: task.region || "Global",
      research_period: task.research_period || "Last 7 days",
      audience: "Technology professionals",
      platforms: (task.platforms as ("LinkedIn" | "Instagram")[]) || ["LinkedIn", "Instagram"],
      language: task.language || "English",
      tone: task.tone || "Professional",
      deliverables: [
        "research_report",
        "linkedin_post",
        "instagram_caption",
        "canva_design",
        "chatgpt_image",
        "html_css_design",
      ],
      approval_required: true,
    }
  );
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setCommand(task.confirmed_command || task.transcript || "");
    if (task.specification) {
      setSpec(task.specification);
    }
  }, [task]);

  const togglePlatform = (platform: "LinkedIn" | "Instagram") => {
    const exists = spec.platforms.includes(platform);
    const next = exists ? spec.platforms.filter((p) => p !== platform) : [...spec.platforms, platform];
    if (next.length > 0) {
      setSpec({ ...spec, platforms: next });
    }
  };

  const selectedDesigns = spec.deliverables.filter((d) => DESIGN_DELIVERABLE_IDS.has(d));

  const toggleDesignWorkflow = (deliverableId: string) => {
    const exists = spec.deliverables.includes(deliverableId);
    const next = exists
      ? spec.deliverables.filter((d) => d !== deliverableId)
      : [...spec.deliverables, deliverableId];
    setSpec({ ...spec, deliverables: next });
    if (next.some((d) => DESIGN_DELIVERABLE_IDS.has(d))) {
      setError(null);
    }
  };

  const handleConfirm = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!spec.deliverables.some((d) => DESIGN_DELIVERABLE_IDS.has(d))) {
      setError("Select at least one design workflow (Canva, ChatGPT Image, or HTML/CSS).");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      const updated = await apiClient.confirmIntent(task.id, {
        confirmed_command: command,
        specification: spec,
      });
      onConfirmed(updated);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to confirm task intent.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <section
      aria-label="Intent Confirmation"
      className="rounded-2xl border border-borderLight bg-surface p-6 space-y-5 shadow-sm"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-ink">Confirm Your Content Task</h2>
          <p className="text-xs text-slate mt-0.5">
            Verify or edit the extracted task parameters before research begins.
          </p>
        </div>
        <StatusBadge status={task.status} />
      </div>

      {task.error_summary && (
        <div
          role="status"
          className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-800"
        >
          <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" aria-hidden="true" />
          <span>{task.error_summary}</span>
        </div>
      )}

      {task.clarification_question && (
        <div
          role="alert"
          className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800"
        >
          <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" aria-hidden="true" />
          <span>{task.clarification_question}</span>
        </div>
      )}

      {error && (
        <div role="alert" className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <form onSubmit={handleConfirm} className="space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <div>
            <label htmlFor="intent-niche" className="block text-xs font-medium text-ink mb-1">
              Niche
            </label>
            <input
              id="intent-niche"
              type="text"
              required
              value={spec.niche}
              onChange={(e) => setSpec({ ...spec, niche: e.target.value })}
              className="w-full rounded-lg border border-borderLight bg-surface px-3 py-2 text-sm text-ink focus:border-brandBlue focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="intent-topic" className="block text-xs font-medium text-ink mb-1">
              Specific Topic (leave blank to discover)
            </label>
            <input
              id="intent-topic"
              type="text"
              value={spec.topic || ""}
              onChange={(e) =>
                setSpec({
                  ...spec,
                  topic: e.target.value.trim() ? e.target.value : null,
                  topic_discovery: !e.target.value.trim(),
                })
              }
              placeholder="Discover trending topics"
              className="w-full rounded-lg border border-borderLight bg-surface px-3 py-2 text-sm text-ink focus:border-brandBlue focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="intent-region" className="block text-xs font-medium text-ink mb-1">
              Region
            </label>
            <input
              id="intent-region"
              type="text"
              value={spec.region}
              onChange={(e) => setSpec({ ...spec, region: e.target.value })}
              className="w-full rounded-lg border border-borderLight bg-surface px-3 py-2 text-sm text-ink focus:border-brandBlue focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="intent-period" className="block text-xs font-medium text-ink mb-1">
              Research Period
            </label>
            <input
              id="intent-period"
              type="text"
              value={spec.research_period}
              onChange={(e) => setSpec({ ...spec, research_period: e.target.value })}
              className="w-full rounded-lg border border-borderLight bg-surface px-3 py-2 text-sm text-ink focus:border-brandBlue focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="intent-audience" className="block text-xs font-medium text-ink mb-1">
              Target Audience
            </label>
            <input
              id="intent-audience"
              type="text"
              value={spec.audience}
              onChange={(e) => setSpec({ ...spec, audience: e.target.value })}
              className="w-full rounded-lg border border-borderLight bg-surface px-3 py-2 text-sm text-ink focus:border-brandBlue focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="intent-tone" className="block text-xs font-medium text-ink mb-1">
              Tone
            </label>
            <input
              id="intent-tone"
              type="text"
              value={spec.tone}
              onChange={(e) => setSpec({ ...spec, tone: e.target.value })}
              className="w-full rounded-lg border border-borderLight bg-surface px-3 py-2 text-sm text-ink focus:border-brandBlue focus:outline-none"
            />
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-4 pt-1">
          <span className="text-xs font-medium text-ink">Platforms:</span>
          {(["LinkedIn", "Instagram"] as const).map((plat) => (
            <label key={plat} className="inline-flex items-center gap-2 text-sm text-ink cursor-pointer">
              <input
                type="checkbox"
                checked={spec.platforms.includes(plat)}
                onChange={() => togglePlatform(plat)}
                className="rounded border-borderLight text-brandBlue focus:ring-brandBlue"
              />
              <span>{plat}</span>
            </label>
          ))}
        </div>

        <div className="space-y-2 pt-2 border-t border-borderLight">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-xs font-medium text-ink">Design Workflows (select at least one):</span>
            <span className="text-[11px] text-slate">
              Automated runs locally via Playwright; User-Assisted opens Canva/ChatGPT for manual export &amp; import.
            </span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {DESIGN_WORKFLOW_OPTIONS.map((opt) => {
              const checked = spec.deliverables.includes(opt.id);
              return (
                <label
                  key={opt.id}
                  className={`flex items-start gap-2.5 rounded-xl border p-3 cursor-pointer transition-colors ${
                    checked
                      ? "border-brandBlue bg-brandBlueSoft/40"
                      : "border-borderLight bg-canvas hover:bg-surface"
                  }`}
                >
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={() => toggleDesignWorkflow(opt.id)}
                    className="mt-0.5 rounded border-borderLight text-brandBlue focus:ring-brandBlue"
                  />
                  <div className="space-y-0.5">
                    <div className="text-xs font-semibold text-ink">{opt.label}</div>
                    <div className="text-[11px] text-slate leading-snug">{opt.description}</div>
                  </div>
                </label>
              );
            })}
          </div>
          {selectedDesigns.length === 0 && (
            <p className="text-xs text-red-600 font-medium">
              At least one design workflow must remain selected.
            </p>
          )}
        </div>

        <div className="flex items-center justify-between pt-2 border-t border-borderLight">
          <div className="text-xs text-slate">
            {task.intent_confirmed ? (
              <span className="inline-flex items-center gap-1.5 text-green-700 font-medium">
                <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                Intent confirmed — ready for Research stage
              </span>
            ) : (
              <span>Waiting for user confirmation before starting research.</span>
            )}
          </div>

          <button
            type="submit"
            disabled={saving || selectedDesigns.length === 0}
            className="inline-flex items-center gap-2 rounded-xl bg-brandBlue px-4 py-2.5 text-sm font-medium text-white hover:bg-brandBlueHover disabled:opacity-50 transition-colors"
          >
            {saving && <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />}
            <span>{task.intent_confirmed ? "Update & Re-Confirm" : "Confirm & Queue Research"}</span>
          </button>
        </div>
      </form>
    </section>
  );
}
