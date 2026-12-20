"use client";

import { useCallback, useEffect, useRef, useState } from "react";

export type RecordingState = "idle" | "recording" | "recorded" | "error";

export function useRecorder() {
  const [state, setState] = useState<RecordingState>("idle");
  const [durationSeconds, setDurationSeconds] = useState(0);
  const [audioBlob, setAudioBlob] = useState<Blob | null>(null);
  const [error, setError] = useState<string | null>(null);

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const cleanupMedia = useCallback(() => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
  }, []);

  useEffect(() => {
    return () => cleanupMedia();
  }, [cleanupMedia]);

  const startRecording = useCallback(async () => {
    setError(null);
    setAudioBlob(null);
    setDurationSeconds(0);

    if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      setState("error");
      setError("Microphone recording is not supported in this browser. Use the text command input below.");
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      chunksRef.current = [];

      const mimeType = MediaRecorder.isTypeSupported("audio/webm") ? "audio/webm" : "";
      const recorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream);
      mediaRecorderRef.current = recorder;

      recorder.ondataavailable = (event: BlobEvent) => {
        if (event.data && event.data.size > 0) {
          chunksRef.current.push(event.data);
        }
      };

      recorder.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: recorder.mimeType || "audio/webm" });
        setAudioBlob(blob);
        setState("recorded");
        cleanupMedia();
      };

      recorder.onerror = () => {
        setState("error");
        setError("Microphone recording encountered an error. Please retry or use text input.");
        cleanupMedia();
      };

      recorder.start(250);
      setState("recording");
      timerRef.current = setInterval(() => {
        setDurationSeconds((prev) => prev + 1);
      }, 1000);
    } catch (err) {
      cleanupMedia();
      setState("error");
      const name = err instanceof Error ? err.name : "";
      if (name === "NotAllowedError" || name === "PermissionDeniedError") {
        setError("Microphone permission was denied. Allow microphone access in your browser or use text input.");
      } else if (name === "NotFoundError") {
        setError("No microphone device was found. Connect a microphone or type your command below.");
      } else {
        setError("Could not start microphone recording. You can type your command below instead.");
      }
    }
  }, [cleanupMedia]);

  const stopRecording = useCallback(() => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== "inactive") {
      mediaRecorderRef.current.stop();
    }
  }, []);

  const reset = useCallback(() => {
    cleanupMedia();
    setAudioBlob(null);
    setDurationSeconds(0);
    setError(null);
    setState("idle");
  }, [cleanupMedia]);

  return {
    state,
    durationSeconds,
    audioBlob,
    error,
    startRecording,
    stopRecording,
    reset,
  };
}
