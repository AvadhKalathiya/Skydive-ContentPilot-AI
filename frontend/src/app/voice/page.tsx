"use client";

import React, { useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { VoiceWorkspacePanel } from "@/components/voice/VoiceWorkspacePanel";
import { IntentConfirmationCard } from "@/components/workflow/IntentConfirmationCard";
import { WorkflowStepper } from "@/components/workflow/WorkflowStepper";
import { apiClient } from "@/lib/api";
import { TaskOut, WorkflowEventOut } from "@/lib/types";

export default function VoicePage() {
  const [task, setTask] = useState<TaskOut | null>(null);
  const [events, setEvents] = useState<WorkflowEventOut[]>([]);

  const handleTaskCreated = async (created: TaskOut) => {
    setTask(created);
    try {
      setEvents(await apiClient.getTaskEvents(created.id));
    } catch {
      setEvents([]);
    }
  };

  const handleConfirmed = async (updated: TaskOut) => {
    setTask(updated);
    try {
      setEvents(await apiClient.getTaskEvents(updated.id));
    } catch {
      // ignore
    }
  };

  return (
    <AppShell
      title="Create with Voice"
      subtitle="Record a spoken command, edit the local transcript, and confirm your structured task"
    >
      <div className="space-y-6">
        <VoiceWorkspacePanel onTaskCreated={handleTaskCreated} />

        {task && <IntentConfirmationCard task={task} onConfirmed={handleConfirmed} />}

        <WorkflowStepper task={task} events={events} />
      </div>
    </AppShell>
  );
}
