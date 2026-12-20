"use client";

import React from "react";
import { AlertCircle, CheckCircle2, Clock, Loader2, PauseCircle, XCircle } from "lucide-react";

const STATUS_STYLES: Record<string, { label: string; classes: string; Icon: React.ElementType }> = {
  draft: { label: "Draft", classes: "bg-slate/10 text-slate border-slate/20", Icon: Clock },
  queued: { label: "Queued", classes: "bg-blue-50 text-brandBlue border-blue-200", Icon: Clock },
  running: { label: "In Progress", classes: "bg-blue-50 text-brandBlue border-blue-200", Icon: Loader2 },
  waiting_for_user: {
    label: "Waiting for User",
    classes: "bg-amber-50 text-amber-700 border-amber-200",
    Icon: PauseCircle,
  },
  partially_completed: {
    label: "Partially Completed",
    classes: "bg-amber-50 text-amber-700 border-amber-200",
    Icon: AlertCircle,
  },
  completed: { label: "Completed", classes: "bg-green-50 text-green-700 border-green-200", Icon: CheckCircle2 },
  failed: { label: "Failed", classes: "bg-red-50 text-red-700 border-red-200", Icon: XCircle },
  cancelled: { label: "Cancelled", classes: "bg-slate/10 text-slate border-slate/20", Icon: XCircle },
};

export function StatusBadge({ status }: { status: string }) {
  const cfg = STATUS_STYLES[status] || {
    label: status.replace(/_/g, " "),
    classes: "bg-slate/10 text-slate border-slate/20",
    Icon: Clock,
  };
  const Icon = cfg.Icon;
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${cfg.classes}`}
    >
      <Icon className={`h-3.5 w-3.5 ${status === "running" ? "animate-spin" : ""}`} aria-hidden="true" />
      <span>{cfg.label}</span>
    </span>
  );
}
