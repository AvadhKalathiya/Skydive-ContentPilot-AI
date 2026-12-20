export interface HealthResponse {
  status: string;
  app_env: string;
  database: string;
  stt_provider: string;
  llm_provider: string;
  ollama_available: boolean;
  ollama_model: string;
  paid_apis_enabled: boolean;
}

export interface ProjectOut {
  id: string;
  name: string;
  slug: string;
  description?: string | null;
  default_niche?: string | null;
  default_language: string;
  workspace_path: string;
  status: string;
  created_at: string;
  updated_at: string;
  task_count: number;
}

export interface ContentTaskSpec {
  niche: string;
  topic: string | null;
  topic_discovery: boolean;
  region: string;
  research_period: string;
  audience: string;
  platforms: ("LinkedIn" | "Instagram")[];
  language: string;
  tone: string;
  deliverables: string[];
  approval_required: boolean;
}

export interface TaskOut {
  id: string;
  project_id: string;
  title: string;
  niche: string;
  selected_topic?: string | null;
  region?: string | null;
  research_period?: string | null;
  platforms: string[];
  language: string;
  tone?: string | null;
  status: string;
  current_stage?: string | null;
  error_summary?: string | null;
  input_mode?: string | null;
  transcript?: string | null;
  confirmed_command?: string | null;
  specification?: ContentTaskSpec | null;
  intent_confirmed: boolean;
  missing_fields: string[];
  clarification_question?: string | null;
  created_at: string;
  updated_at: string;
}

export interface VoiceTranscribeResponse {
  transcript: string;
  language: string;
  duration_seconds?: number | null;
  status: "completed" | "empty" | "failed";
  requires_user_correction: boolean;
  warning?: string | null;
}

export interface WorkflowEventOut {
  id: string;
  task_id: string;
  event_type: string;
  status?: string | null;
  details: Record<string, unknown>;
  created_at: string;
}

export interface BrandSettingsSchema {
  brand_name: string;
  primary_color: string;
  secondary_color: string;
  background_color: string;
  font_family: string;
  default_dimensions: string;
  default_platform: string;
  preferred_language: string;
  default_tone: string;
}
