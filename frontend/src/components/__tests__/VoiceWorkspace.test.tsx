import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { VoiceWorkspacePanel } from "@/components/voice/VoiceWorkspacePanel";
import { IntentConfirmationCard } from "@/components/workflow/IntentConfirmationCard";
import { apiClient } from "@/lib/api";
import { TaskOut } from "@/lib/types";

vi.mock("@/lib/api", () => ({
  ApiError: class extends Error {},
  apiClient: {
    createTask: vi.fn(),
    transcribeAudio: vi.fn(),
    confirmIntent: vi.fn(),
  },
}));

describe("VoiceWorkspacePanel", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders microphone button and text command fallback", () => {
    render(<VoiceWorkspacePanel onTaskCreated={vi.fn()} />);
    expect(screen.getByRole("button", { name: /start recording/i })).toBeInTheDocument();
    expect(screen.getByLabelText(/command \/ editable transcript/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /extract intent/i })).toBeDisabled();
  });

  it("submits text command and invokes onTaskCreated", async () => {
    const mockTask: TaskOut = {
      id: "task-1",
      project_id: "proj-1",
      title: "AI Agents",
      niche: "AI Engineering",
      platforms: ["LinkedIn", "Instagram"],
      language: "English",
      status: "waiting_for_user",
      current_stage: "intent_confirmation",
      intent_confirmed: false,
      missing_fields: [],
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };
    vi.mocked(apiClient.createTask).mockResolvedValueOnce(mockTask);
    const onTaskCreated = vi.fn();

    render(<VoiceWorkspacePanel onTaskCreated={onTaskCreated} />);
    const textarea = screen.getByLabelText(/command \/ editable transcript/i);
    fireEvent.change(textarea, { target: { value: "Research trending AI agent topics in India" } });

    const submitBtn = screen.getByRole("button", { name: /extract intent/i });
    expect(submitBtn).toBeEnabled();
    fireEvent.click(submitBtn);

    await waitFor(() => expect(onTaskCreated).toHaveBeenCalledWith(mockTask));
  });

  it("shows error when microphone permission is denied", async () => {
    const deniedErr = new Error("Permission denied");
    deniedErr.name = "NotAllowedError";
    Object.defineProperty(navigator, "mediaDevices", {
      value: { getUserMedia: vi.fn().mockRejectedValueOnce(deniedErr) },
      configurable: true,
    });
    (globalThis as unknown as { MediaRecorder: unknown }).MediaRecorder = vi.fn();

    render(<VoiceWorkspacePanel onTaskCreated={vi.fn()} />);
    fireEvent.click(screen.getByRole("button", { name: /start recording/i }));

    await waitFor(() =>
      expect(screen.getByRole("alert")).toHaveTextContent(/microphone permission was denied/i)
    );
  });
});

describe("IntentConfirmationCard", () => {
  it("allows editing niche and confirming intent", async () => {
    const task: TaskOut = {
      id: "task-2",
      project_id: "proj-1",
      title: "AI Agents",
      niche: "AI Engineering",
      region: "India",
      research_period: "Last 7 days",
      platforms: ["LinkedIn"],
      language: "English",
      tone: "Professional",
      status: "waiting_for_user",
      current_stage: "intent_confirmation",
      confirmed_command: "Research AI agents in India",
      intent_confirmed: false,
      missing_fields: [],
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };
    const confirmedTask = { ...task, status: "queued", intent_confirmed: true };
    vi.mocked(apiClient.confirmIntent).mockResolvedValueOnce(confirmedTask);
    const onConfirmed = vi.fn();

    render(<IntentConfirmationCard task={task} onConfirmed={onConfirmed} />);
    const nicheInput = screen.getByLabelText(/niche/i);
    fireEvent.change(nicheInput, { target: { value: "Agentic AI" } });
    fireEvent.click(screen.getByRole("button", { name: /confirm & queue research/i }));

    await waitFor(() => expect(onConfirmed).toHaveBeenCalledWith(confirmedTask));
  });
});
