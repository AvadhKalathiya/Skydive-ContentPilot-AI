import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { IntentConfirmationCard } from "@/components/workflow/IntentConfirmationCard";
import DesignStudioPage from "@/app/design-studio/page";
import ContentStudioPage from "@/app/content-studio/page";
import { apiClient, ApiError } from "@/lib/api";
import { TaskOut } from "@/lib/types";

let mockTaskIdParam: string | null = null;

vi.mock("next/navigation", () => ({
  usePathname: () => "/design-studio",
  useSearchParams: () => new URLSearchParams(mockTaskIdParam ? `taskId=${mockTaskIdParam}` : ""),
}));

vi.mock("@/lib/api", () => ({
  ApiError: class extends Error {
    status: number;
    constructor(message: string, status = 400) {
      super(message);
      this.status = status;
    }
  },
  apiClient: {
    getHealth: vi.fn(() => Promise.resolve({ ollama_available: false, paid_apis_enabled: false })),
    confirmIntent: vi.fn(),
    listTasks: vi.fn(),
    getTask: vi.fn(),
    getTaskContent: vi.fn(),
    approveContent: vi.fn(),
    getDesignWorkflows: vi.fn(),
    getDesignPrompts: vi.fn(),
    openBrowserTab: vi.fn(),
    renderHtmlDesign: vi.fn(),
    importDesignAsset: vi.fn(),
    getAssetPreviewUrl: vi.fn(() => "/preview.png"),
  },
}));

const baseTask: TaskOut = {
  id: "task-sel-1",
  project_id: "proj-1",
  title: "AI Engineering Trends",
  niche: "AI Engineering",
  region: "India",
  research_period: "Last 7 days",
  platforms: ["LinkedIn"],
  language: "English",
  tone: "Professional",
  status: "waiting_for_user",
  current_stage: "intent_confirmation",
  confirmed_command: "Research AI trends",
  intent_confirmed: false,
  missing_fields: [],
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString(),
  specification: {
    niche: "AI Engineering",
    topic: null,
    topic_discovery: true,
    region: "India",
    research_period: "Last 7 days",
    audience: "Developers",
    platforms: ["LinkedIn"],
    language: "English",
    tone: "Professional",
    deliverables: ["research_report", "linkedin_post", "canva_design", "html_css_design"],
    approval_required: true,
  },
};

describe("Design workflow selection in IntentConfirmationCard", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("restores previously saved selection and allows selection/deselection", async () => {
    vi.mocked(apiClient.confirmIntent).mockResolvedValueOnce({ ...baseTask, intent_confirmed: true });
    const onConfirmed = vi.fn();
    render(<IntentConfirmationCard task={baseTask} onConfirmed={onConfirmed} />);

    const canvaCb = screen.getByRole("checkbox", { name: /canva — user-assisted/i });
    const chatgptCb = screen.getByRole("checkbox", { name: /chatgpt image — user-assisted/i });
    const htmlCb = screen.getByRole("checkbox", { name: /html\/css — automated/i });

    expect(canvaCb).toBeChecked();
    expect(chatgptCb).not.toBeChecked();
    expect(htmlCb).toBeChecked();

    fireEvent.click(chatgptCb);
    expect(chatgptCb).toBeChecked();

    fireEvent.click(canvaCb);
    expect(canvaCb).not.toBeChecked();

    fireEvent.click(screen.getByRole("button", { name: /confirm & queue research/i }));
    await waitFor(() =>
      expect(apiClient.confirmIntent).toHaveBeenCalledWith(
        baseTask.id,
        expect.objectContaining({
          specification: expect.objectContaining({
            deliverables: ["research_report", "linkedin_post", "html_css_design", "chatgpt_image"],
          }),
        })
      )
    );
  });

  it("requires at least one design workflow to be selected", () => {
    render(<IntentConfirmationCard task={baseTask} onConfirmed={vi.fn()} />);

    const canvaCb = screen.getByRole("checkbox", { name: /canva — user-assisted/i });
    const htmlCb = screen.getByRole("checkbox", { name: /html\/css — automated/i });

    fireEvent.click(canvaCb);
    fireEvent.click(htmlCb);

    expect(screen.getByText(/at least one design workflow must remain selected/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /confirm & queue research/i })).toBeDisabled();
  });
});

describe("Selection-aware DesignStudioPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("disables unselected cards, keeps selected actions functional, and shows status/errors", async () => {
    vi.mocked(apiClient.listTasks).mockResolvedValue([baseTask]);
    vi.mocked(apiClient.getDesignWorkflows).mockResolvedValue([
      { id: "wf-1", workflow_type: "canva", status: "waiting_for_user", asset_id: null },
      { id: "wf-2", workflow_type: "html_css", status: "completed", asset_id: "asset-html-1" },
    ]);
    vi.mocked(apiClient.getDesignPrompts).mockResolvedValue({});
    vi.mocked(apiClient.renderHtmlDesign).mockRejectedValueOnce(new ApiError("Renderer busy", 500));

    render(<DesignStudioPage />);

    await waitFor(() => expect(screen.getByText(baseTask.title)).toBeInTheDocument());

    // ChatGPT is unselected -> marked optional & button disabled
    expect(screen.getByText(/unselected \/ optional for this task/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /open chatgpt tab/i })).toBeDisabled();

    // Canva and HTML/CSS are selected -> buttons enabled
    expect(screen.getByRole("button", { name: /open canva tab/i })).toBeEnabled();
    const renderBtn = screen.getByRole("button", { name: /generate local design/i });
    expect(renderBtn).toBeEnabled();

    // Triggering render surfaces error feedback accurately
    fireEvent.click(renderBtn);
    await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent("Renderer busy"));
  });
});

describe("ContentStudioPage taskId navigation and human approval gate", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockTaskIdParam = "task-exact-42";
  });

  it("loads exact taskId from URL and requires explicit human approval", async () => {
    const targetTask: TaskOut = { ...baseTask, id: "task-exact-42", title: "Exact Target Task" };
    vi.mocked(apiClient.getTask).mockResolvedValueOnce(targetTask);
    vi.mocked(apiClient.getTaskContent).mockResolvedValueOnce({
      task_id: "task-exact-42",
      status: "awaiting_approval",
      version: 1,
      content: {
        selected_topic: "AI Agents",
        headline: "AI Agents in India",
        hook: "Hook text",
        verified_facts: ["Fact 1"],
        ai_interpretation: ["Insight 1"],
        linkedin_post: "Post body",
        instagram_caption: "Caption body",
        hashtags: ["#AI"],
        call_to_action: "Comment below",
      },
    });

    render(<ContentStudioPage />);

    await waitFor(() => expect(screen.getByText(/Task: Exact Target Task/i)).toBeInTheDocument());
    expect(apiClient.getTask).toHaveBeenCalledWith("task-exact-42");
    expect(apiClient.approveContent).not.toHaveBeenCalled();
    expect(screen.getByRole("button", { name: /approve content & generate design/i })).toBeEnabled();
  });
});
