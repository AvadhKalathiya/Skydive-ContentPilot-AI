"use client";

import React, { useEffect, useState } from "react";
import { AlertTriangle, Loader2, Mic, RotateCcw, Send, Square } from "lucide-react";
import { useRecorder } from "@/hooks/useRecorder";
import { apiClient, ApiError } from "@/lib/api";
import { TaskOut } from "@/lib/types";

interface VoiceWorkspacePanelProps {
  projectId?: string;
  onTaskCreated: (task: TaskOut) => void;
}

export function VoiceWorkspacePanel({ projectId, onTaskCreated }: VoiceWorkspacePanelProps) {
  const recorder = useRecorder();
  const [commandText, setCommandText] = useState("");
  const [inputMode, setInputMode] = useState<"voice" | "text">("text");
  const [transcribing, setTranscribing] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    if (recorder.state !== "recorded" || !recorder.audioBlob) return;

    let cancelled = false;
    const runTranscription = async () => {
      setTranscribing(true);
      setErrorMessage(null);
      setStatusMessage("Converting speech to text locally with faster-whisper...");
      try {
        const res = await apiClient.transcribeAudio(recorder.audioBlob!, "recording.webm", "en");
        if (cancelled) return;
        if (res.transcript) {
          setCommandText(res.transcript);
          setInputMode("voice");
          setStatusMessage(
            res.warning || "Transcript ready. Review or edit below before creating your task."
          );
        } else {
          setStatusMessage(null);
          setErrorMessage(res.warning || "No speech detected. Please try again or type your command.");
        }
      } catch (err) {
        if (cancelled) return;
        setStatusMessage(null);
        setErrorMessage(
          err instanceof ApiError
            ? err.message
            : "Local transcription failed. You can retry or enter your command manually."
        );
      } finally {
        if (!cancelled) setTranscribing(false);
      }
    };

    runTranscription();
    return () => {
      cancelled = true;
    };
  }, [recorder.state, recorder.audioBlob]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = commandText.trim();
    if (!trimmed) {
      setErrorMessage("Please record a voice command or enter a text command first.");
      return;
    }

    setSubmitting(true);
    setErrorMessage(null);
    setStatusMessage("Extracting structured intent...");

    try {
      const task = await apiClient.createTask({
        project_id: projectId,
        input_mode: inputMode,
        command_text: trimmed,
        transcript: inputMode === "voice" ? trimmed : undefined,
      });
      setStatusMessage("Task created. Please review and confirm the extracted intent.");
      onTaskCreated(task);
    } catch (err) {
      setStatusMessage(null);
      setErrorMessage(
        err instanceof ApiError ? err.message : "Failed to create task. Check that the backend is running."
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <section
      aria-label="Voice Command Workspace"
      className="rounded-2xl border border-borderLight bg-surface p-6 space-y-5 shadow-sm"
    >
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-base font-semibold text-ink">Tell ContentPilot what you want to create</h2>
          <p className="text-xs text-slate mt-0.5">
            Speak a niche, topic, region, and deliverables, or type your command directly.
          </p>
        </div>

        <div className="flex items-center gap-2">
          {recorder.state === "recording" ? (
            <button
              type="button"
              onClick={recorder.stopRecording}
              className="inline-flex items-center gap-2 rounded-xl bg-red-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-red-700 transition-colors"
            >
              <Square className="h-4 w-4" aria-hidden="true" />
              <span>Stop Recording ({recorder.durationSeconds}s)</span>
            </button>
          ) : (
            <button
              type="button"
              onClick={recorder.startRecording}
              disabled={transcribing || submitting}
              className="inline-flex items-center gap-2 rounded-xl bg-brandBlue px-4 py-2.5 text-sm font-medium text-white hover:bg-brandBlueHover disabled:opacity-60 transition-colors"
            >
              <Mic className="h-4 w-4" aria-hidden="true" />
              <span>Start Recording</span>
            </button>
          )}

          {(recorder.state === "recorded" || recorder.state === "error" || commandText) && (
            <button
              type="button"
              onClick={() => {
                recorder.reset();
                setCommandText("");
                setInputMode("text");
                setErrorMessage(null);
                setStatusMessage(null);
              }}
              aria-label="Clear command"
              className="inline-flex items-center gap-1.5 rounded-xl border border-borderLight bg-surface px-3 py-2.5 text-sm font-medium text-ink hover:bg-canvas"
            >
              <RotateCcw className="h-4 w-4" aria-hidden="true" />
              <span>Clear</span>
            </button>
          )}
        </div>
      </div>

      {recorder.state === "recording" && (
        <div
          role="status"
          className="flex items-center gap-2.5 rounded-xl border border-blue-200 bg-brandBlueSoft px-4 py-3 text-sm text-brandBlue"
        >
          <span className="h-2.5 w-2.5 rounded-full bg-red-500 animate-pulse" />
          <span>Listening... Speak clearly into your microphone ({recorder.durationSeconds}s).</span>
        </div>
      )}

      {transcribing && (
        <div
          role="status"
          className="flex items-center gap-2.5 rounded-xl border border-blue-200 bg-brandBlueSoft px-4 py-3 text-sm text-brandBlue"
        >
          <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
          <span>Converting speech to text locally...</span>
        </div>
      )}

      {(recorder.error || errorMessage) && (
        <div
          role="alert"
          className="flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
        >
          <AlertTriangle className="h-4 w-4 mt-0.5 shrink-0" aria-hidden="true" />
          <span>{recorder.error || errorMessage}</span>
        </div>
      )}

      {statusMessage && !errorMessage && !transcribing && (
        <div role="status" className="rounded-xl border border-borderLight bg-canvas px-4 py-2.5 text-xs text-slate">
          {statusMessage}
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-3">
        <div>
          <label htmlFor="command-input" className="block text-xs font-medium text-ink mb-1.5">
            Command / Editable Transcript
          </label>
          <textarea
            id="command-input"
            rows={3}
            value={commandText}
            onChange={(e) => {
              setCommandText(e.target.value);
              if (recorder.state !== "recorded") setInputMode("text");
            }}
            placeholder='Example: "Research trending AI agent topics in India from the last 7 days and prepare a LinkedIn post and Instagram caption."'
            className="w-full rounded-xl border border-borderLight bg-surface px-3.5 py-2.5 text-sm text-ink placeholder:text-slate/60 focus:border-brandBlue focus:outline-none focus:ring-2 focus:ring-brandBlue/20"
          />
        </div>

        <div className="flex items-center justify-between gap-4">
          <span className="text-xs text-slate">
            Mode: <strong className="text-ink">{inputMode === "voice" ? "Voice Transcript" : "Text Command"}</strong>
          </span>
          <button
            type="submit"
            disabled={submitting || transcribing || !commandText.trim()}
            className="inline-flex items-center gap-2 rounded-xl bg-brandBlue px-4 py-2.5 text-sm font-medium text-white hover:bg-brandBlueHover disabled:opacity-50 transition-colors"
          >
            {submitting ? (
              <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
            ) : (
              <Send className="h-4 w-4" aria-hidden="true" />
            )}
            <span>{submitting ? "Extracting Intent..." : "Extract Intent & Create Task"}</span>
          </button>
        </div>
      </form>
    </section>
  );
}
