"use client";

import React from "react";
import { Check } from "lucide-react";
import { TaskOut, WorkflowEventOut } from "@/lib/types";

const STAGES = [
  { key: "voice_command", label: "1. Voice Command" },
  { key: "intent_confirmation", label: "2. Intent Understanding" },
  { key: "research_ready", label: "3. Trend Research" },
  { key: "content_generation", label: "4. Analysis & Content" },
  { key: "design_workflows", label: "5. Three Design Workflows" },
  { key: "asset_validation", label: "6. Import & Quality Check" },
  { key: "final_output", label: "7. Final Output" },
];

function getStageIndex(task: TaskOut | null): number {
  if (!task) return 0;
  if (task.status === "completed") return 7;
  switch (task.current_stage) {
    case "intent_confirmation":
      return 1;
    case "research_ready":
    case "researching":
      return 2;
    case "content_generation":
    case "content_approval":
      return 3;
    case "design_workflows":
      return 4;
    case "asset_validation":
      return 5;
    case "final_output":
      return 6;
    default:
      return task.intent_confirmed ? 2 : 1;
  }
}

export function WorkflowStepper({ task, events }: { task: TaskOut | null; events?: WorkflowEventOut[] }) {
  const activeIdx = getStageIndex(task);

  return (
    <div className="rounded-2xl border border-borderLight bg-surface p-5 space-y-5">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold text-ink">Seven-Step Workflow Progress</h2>
        <span className="text-xs text-slate">
          {task ? `Stage ${Math.min(activeIdx + 1, 7)} of 7` : "No active task"}
        </span>
      </div>

      <ol className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-7 gap-2.5">
        {STAGES.map((stage, idx) => {
          const isDone = task ? idx < activeIdx : false;
          const isCurrent = task ? idx === activeIdx : idx === 0;
          return (
            <li
              key={stage.key}
              className={`rounded-xl border p-3 text-xs transition-colors ${
                isDone
                  ? "border-green-200 bg-green-50/60 text-green-800"
                  : isCurrent
                  ? "border-brandBlue bg-brandBlueSoft text-brandBlue font-medium"
                  : "border-borderLight bg-canvas text-slate"
              }`}
            >
              <div className="flex items-center gap-1.5">
                {isDone && <Check className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />}
                <span className="truncate">{stage.label}</span>
              </div>
            </li>
          );
        })}
      </ol>

      {events && events.length > 0 && (
        <div className="border-t border-borderLight pt-4">
          <h3 className="text-xs font-semibold text-slate uppercase tracking-wider mb-2">
            Recent Activity Log
          </h3>
          <ul className="space-y-1.5 text-xs text-slate">
            {events.slice(-5).map((ev) => (
              <li key={ev.id} className="flex items-center justify-between gap-4">
                <span className="text-ink font-medium">{ev.event_type}</span>
                <span>{new Date(ev.created_at).toLocaleTimeString()}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
