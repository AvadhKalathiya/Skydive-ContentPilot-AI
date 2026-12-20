import {
  BrandSettingsSchema,
  ContentTaskSpec,
  HealthResponse,
  ProjectOut,
  TaskOut,
  VoiceTranscribeResponse,
  WorkflowEventOut,
} from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://127.0.0.1:8000";

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(message: string, status = 500, code = "API_ERROR") {
    super(message);
    this.status = status;
    this.code = code;
  }
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    let code = "API_ERROR";
    try {
      const body = await res.json();
      if (body?.detail?.message) {
        message = body.detail.message;
        code = body.detail.code || code;
      } else if (typeof body?.detail === "string") {
        message = body.detail;
      }
    } catch {
      // ignore non-JSON error body
    }
    throw new ApiError(message, res.status, code);
  }

  return (await res.json()) as T;
}

export const apiClient = {
  getHealth(): Promise<HealthResponse> {
    return requestJson<HealthResponse>("/api/v1/health");
  },

  listProjects(): Promise<ProjectOut[]> {
    return requestJson<ProjectOut[]>("/api/v1/projects");
  },

  createProject(payload: { name: string; description?: string; default_niche?: string }): Promise<ProjectOut> {
    return requestJson<ProjectOut>("/api/v1/projects", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  listTasks(projectId?: string): Promise<TaskOut[]> {
    const query = projectId ? `?project_id=${encodeURIComponent(projectId)}` : "";
    return requestJson<TaskOut[]>(`/api/v1/tasks${query}`);
  },

  getTask(taskId: string): Promise<TaskOut> {
    return requestJson<TaskOut>(`/api/v1/tasks/${encodeURIComponent(taskId)}`);
  },

  createTask(payload: {
    project_id?: string;
    input_mode: "voice" | "text";
    command_text: string;
    transcript?: string;
    title?: string;
  }): Promise<TaskOut> {
    return requestJson<TaskOut>("/api/v1/tasks", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  confirmIntent(
    taskId: string,
    payload: { confirmed_command: string; specification: ContentTaskSpec }
  ): Promise<TaskOut> {
    return requestJson<TaskOut>(`/api/v1/tasks/${encodeURIComponent(taskId)}/confirm-intent`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  getTaskEvents(taskId: string): Promise<WorkflowEventOut[]> {
    return requestJson<WorkflowEventOut[]>(`/api/v1/tasks/${encodeURIComponent(taskId)}/events/list`);
  },

  async transcribeAudio(audioBlob: Blob, filename = "recording.webm", languageHint = "en"): Promise<VoiceTranscribeResponse> {
    const formData = new FormData();
    formData.append("file", audioBlob, filename);
    formData.append("language_hint", languageHint);

    const res = await fetch(`${API_BASE}/api/v1/voice/transcribe`, {
      method: "POST",
      body: formData,
    });

    if (!res.ok) {
      let message = `Transcription failed (${res.status})`;
      let code = "TRANSCRIPTION_FAILED";
      try {
        const body = await res.json();
        if (body?.detail?.message) {
          message = body.detail.message;
          code = body.detail.code || code;
        }
      } catch {
        // ignore
      }
      throw new ApiError(message, res.status, code);
    }

    return (await res.json()) as VoiceTranscribeResponse;
  },

  getSettings(): Promise<BrandSettingsSchema> {
    return requestJson<BrandSettingsSchema>("/api/v1/settings");
  },

  updateSettings(payload: BrandSettingsSchema): Promise<BrandSettingsSchema> {
    return requestJson<BrandSettingsSchema>("/api/v1/settings", {
      method: "PUT",
      body: JSON.stringify(payload),
    });
  },

  getDesignWorkflows(taskId: string): Promise<{ id: string; workflow_type: string; status: string; asset_id?: string | null; error_message?: string | null }[]> {
    return requestJson(`/api/v1/tasks/${encodeURIComponent(taskId)}/design-workflows`);
  },

  openBrowserTab(taskId: string, tabType: "canva" | "chatgpt" | "local_preview", url?: string) {
    return requestJson(`/api/v1/tasks/${encodeURIComponent(taskId)}/browser/tabs/open`, {
      method: "POST",
      body: JSON.stringify({ tab_type: tabType, url }),
    });
  },

  stopBrowser(taskId: string) {
    return requestJson(`/api/v1/tasks/${encodeURIComponent(taskId)}/browser/stop`, {
      method: "POST",
    });
  },

  renderHtmlDesign(taskId: string, payload: { template_id?: string; width?: number; height?: number; output_format?: string } = {}) {
    return requestJson(`/api/v1/tasks/${encodeURIComponent(taskId)}/html-design/render`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async importDesignAsset(taskId: string, workflowType: "canva" | "chatgpt", file: File) {
    const formData = new FormData();
    formData.append("workflow_type", workflowType);
    formData.append("file", file);
    const res = await fetch(`${API_BASE}/api/v1/tasks/${encodeURIComponent(taskId)}/assets/import`, {
      method: "POST",
      body: formData,
    });
    if (!res.ok) {
      let msg = `Import failed (${res.status})`;
      try {
        const b = await res.json();
        if (b?.detail?.message) msg = b.detail.message;
      } catch {}
      throw new ApiError(msg, res.status, "ASSET_VALIDATION_FAILED");
    }
    return res.json();
  },

  runResearch(taskId: string) {
    return requestJson(`/api/v1/tasks/${encodeURIComponent(taskId)}/run-research`, { method: "POST" });
  },

  getTaskResearch(taskId: string) {
    return requestJson<{
      task_id: string;
      selected_topic: string | null;
      sources: { id: string; title: string; url: string; domain: string; retrieved_at: string; summary?: string }[];
      findings: { id: string; source_id: string; finding_text: string; relevance: string }[];
    }>(`/api/v1/tasks/${encodeURIComponent(taskId)}/research`);
  },

  getTaskContent(taskId: string) {
    return requestJson<{
      task_id: string;
      version?: number;
      status: string;
      content: {
        selected_topic: string;
        headline: string;
        hook: string;
        verified_facts: string[];
        ai_interpretation: string[];
        linkedin_post: string;
        instagram_caption: string;
        hashtags: string[];
        call_to_action: string;
      } | null;
    }>(`/api/v1/tasks/${encodeURIComponent(taskId)}/content`);
  },

  approveContent(taskId: string) {
    return requestJson(`/api/v1/tasks/${encodeURIComponent(taskId)}/approve-content`, { method: "POST" });
  },

  exportTask(taskId: string) {
    return requestJson(`/api/v1/tasks/${encodeURIComponent(taskId)}/export`, { method: "POST" });
  },

  getQualityReport(taskId: string) {
    return requestJson<{
      task_id: string;
      overall_status: string;
      outputs: Record<string, string>;
      missing_assets: string[];
      warnings: string[];
      exported_at: string;
    }>(`/api/v1/tasks/${encodeURIComponent(taskId)}/quality-report`);
  },

  getTaskFiles(taskId: string) {
    return requestJson<{ relative_path: string; size_bytes: number; sha256: string }[]>(
      `/api/v1/tasks/${encodeURIComponent(taskId)}/files`
    );
  },

  updateTaskContent(
    taskId: string,
    payload: { headline: string; hook: string; linkedin_post: string; instagram_caption: string; call_to_action: string }
  ) {
    return requestJson<{ task_id: string; version: number; status: string; content: Record<string, unknown> }>(
      `/api/v1/tasks/${encodeURIComponent(taskId)}/content`,
      { method: "PUT", body: JSON.stringify(payload) }
    );
  },

  getDesignPrompts(taskId: string) {
    return requestJson<{
      canva?: { headline?: string; layout?: string; instructions?: string } | null;
      chatgpt?: { prompt?: string } | null;
      html_css?: { title?: string; subtitle?: string } | null;
    }>(`/api/v1/tasks/${encodeURIComponent(taskId)}/design-prompts`);
  },

  getAssetPreviewUrl(taskId: string, assetId: string) {
    return `${API_BASE}/api/v1/tasks/${encodeURIComponent(taskId)}/assets/${encodeURIComponent(assetId)}/preview`;
  },
};
