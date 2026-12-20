import { test, expect } from "@playwright/test";

test.describe("Skydive ContentPilot AI Dashboard E2E", () => {
  test("dashboard loads with light theme, creates text task, confirms intent, and persists", async ({ page }) => {
    await page.goto("/dashboard");

    await expect(page.getByRole("heading", { name: "Overview" })).toBeVisible();
    await expect(page.getByText("What would you like to create today?")).toBeVisible();

    // Verify light theme background (#F7F9FC -> rgb(247, 249, 252))
    const bgColor = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
    expect(bgColor).toBe("rgb(247, 249, 252)");

    // Submit text command
    const textarea = page.getByLabel(/command \/ editable transcript/i);
    await textarea.fill("Research trending AI agent topics in India from the last 7 days for LinkedIn.");
    await page.getByRole("button", { name: /extract intent & create task/i }).click();

    // Intent Confirmation appears
    await expect(page.getByRole("heading", { name: /confirm your content task/i })).toBeVisible();
    await page.getByRole("button", { name: /confirm & queue research/i }).click();

    await expect(page.getByText(/intent confirmed/i)).toBeVisible();

    // Navigate to History and verify task appears
    await page.getByRole("link", { name: /project history/i }).click();
    await expect(page.getByRole("heading", { name: "Project History" })).toBeVisible();
    await expect(page.getByText(/AI Engineering/i).first()).toBeVisible();
  });

  test("microphone recording captures audio and transcribes via backend API", async ({ page }) => {
    await page.goto("/voice");

    const recordBtn = page.getByRole("button", { name: /start recording/i });
    await recordBtn.click();

    // Should enter recording state using Chromium fake media stream
    await expect(page.getByText(/listening\.\.\./i)).toBeVisible();
    await page.waitForTimeout(1200);

    const stopBtn = page.getByRole("button", { name: /stop recording/i });
    await stopBtn.click();

    // Wait for transcription API call to populate the editable transcript
    const textarea = page.getByLabel(/command \/ editable transcript/i);
    await expect(textarea).not.toHaveValue("", { timeout: 15_000 });
  });

  test("brand settings page loads and saves to SQLite", async ({ page }) => {
    await page.goto("/settings");
    await expect(page.getByRole("heading", { name: "Brand Settings" })).toBeVisible();

    const brandInput = page.getByLabel(/brand name/i);
    await brandInput.fill("Skydive Pilot Studio");
    await page.getByRole("button", { name: /save settings/i }).click();

    await expect(page.getByText(/settings saved to sqlite/i)).toBeVisible();
  });

  test("full browser journey from Research to Content Approval to Design Studio and Export", async ({ page }) => {
    await page.goto("/dashboard");
    const textarea = page.getByLabel(/command \/ editable transcript/i);
    await textarea.fill("Research AI Agents in India for LinkedIn.");
    await page.getByRole("button", { name: /extract intent & create task/i }).click();
    await page.getByRole("button", { name: /confirm & queue research/i }).click();
    await expect(page.getByText(/intent confirmed/i)).toBeVisible();

    // Research page
    await page.getByRole("link", { name: "Research", exact: true }).click();
    await page.getByRole("button", { name: /run research & generate content/i }).click();
    await expect(page.getByText(/collected sources \(3\)/i)).toBeVisible({ timeout: 15_000 });

    // Content Studio approval -> triggers A06-A08
    await page.getByRole("link", { name: /review in content studio/i }).click();
    await expect(page.getByText(/verified facts \(source-backed\)/i)).toBeVisible();
    await page.getByRole("button", { name: /approve content & generate design/i }).click();
    await expect(page.getByRole("link", { name: /open design studio/i })).toBeVisible({ timeout: 20_000 });

    // Asset Manager export & quality report
    await page.getByRole("link", { name: /asset manager/i }).click();
    await page.getByRole("button", { name: /run final export & quality check/i }).click();
    await expect(page.getByText(/html_css_design/i).first()).toBeVisible();
  });
});
