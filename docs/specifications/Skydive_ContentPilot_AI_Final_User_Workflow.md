# Skydive ContentPilot AI --- Final User Workflow

## Seven-Step Voice-to-Output Workflow

**Document type:** User workflow specification\
**Product:** Skydive ContentPilot AI\
**Version:** V1\
**Workflow model:** Voice-first, semi-autonomous, human-approved
external design actions

------------------------------------------------------------------------

## 1. Workflow Overview

Skydive ContentPilot AI converts one natural-language voice command into
a researched, written, designed, validated, and organized content
package.

The user provides a niche, topic, or content objective by voice. The
system understands the request, researches relevant information,
analyzes the findings, generates platform-ready content, and coordinates
three design workflows:

1.  Canva --- user selects, edits, and downloads a design.
2.  ChatGPT --- user submits a prepared image prompt, reviews, and
    downloads the generated image.
3.  HTML/CSS --- the application generates and renders a design locally.

Finally, the application collects all three design outputs and organizes
them with the research and content files in one project folder.

### Workflow at a glance

``` mermaid
flowchart TD
    A["1. Voice Command"] --> B["2. Voice Transcription & Intent"]
    B --> C["3. Trend Research"]
    C --> D["4. Analysis & Content Generation"]
    D --> E["5. Launch Three Design Workflows"]
    E --> F["Canva: Manual Design"]
    E --> G["ChatGPT: Manual Image Generation"]
    E --> H["HTML/CSS: Automatic Local Design"]
    F --> I["6. Download Import & Quality Check"]
    G --> I
    H --> I
    I --> J["7. Final Output Folder"]
```

## 2. Step 1 --- User Voice Command

**Goal:** Start a content production task using natural spoken language.

### User action

The user opens the ContentPilot dashboard, selects the microphone, and
speaks a command.

Example:

> "Research trending AI agent topics in India. Select the best topic and
> prepare a LinkedIn post, an Instagram caption, and three different
> social media designs."

Other supported command examples:

-   "Create content about the latest AI engineering trends."
-   "Research fintech automation in India and prepare a LinkedIn post."
-   "Use the topic I provide: local LLMs. Create content for LinkedIn
    and Instagram."
-   "Research cybersecurity trends from the last seven days and create a
    professional square post."

### System action

-   Start and stop microphone recording.
-   Capture the user's speech.
-   Send the audio to the local speech recognition service.
-   Display recording and processing status.
-   Create a new task with a unique task ID.

### Output

A recorded audio input associated with a new task.

### Completion condition

Audio is captured successfully and is ready for transcription.

------------------------------------------------------------------------

## 3. Step 2 --- Voice Transcription and Intent Understanding

**Goal:** Convert the user's spoken command into a structured, validated
task.

### System action

1.  faster-whisper transcribes the recorded audio locally.
2.  The transcript appears in the dashboard.
3.  The user can correct transcription errors.
4.  The Intent Agent extracts the task requirements using the local LLM.
5.  Pydantic validates the extracted task object.
6.  The system asks the user to clarify missing or ambiguous essential
    details.
7.  The user confirms the task before research begins.

### Information extracted

-   Niche or industry.
-   Specific topic, if supplied.
-   Region or target market.
-   Research period.
-   Target audience.
-   Content platforms.
-   Tone and language.
-   Requested deliverables.
-   Brand settings, if configured.

### Example structured task

``` json
{
  "niche": "AI Engineering",
  "topic": null,
  "region": "India",
  "research_period": "Last 7 days",
  "audience": "Technology professionals",
  "platforms": ["LinkedIn", "Instagram"],
  "language": "English",
  "tone": "Professional",
  "deliverables": [
    "research",
    "linkedin_post",
    "instagram_caption",
    "canva_design",
    "chatgpt_image",
    "html_css_design"
  ]
}
```

### Decision logic

-   If the user provides a specific topic, research that topic.
-   If the user provides only a niche, discover relevant topics within
    that niche.
-   If the region or period is missing and materially affects the
    research, ask for clarification or use a clearly displayed default.
-   Never silently change the user's requested niche or topic.

### Output

A confirmed and validated task specification.

### Completion condition

The task has sufficient validated information to proceed.

------------------------------------------------------------------------

## 4. Step 3 --- Trend Research Agent

**Goal:** Research the requested niche or topic and collect reliable
supporting information.

### Research sources

-   Public Google Trends website.
-   Public Google Search results.
-   Relevant RSS feeds.
-   Official company and product blogs.
-   Public technology publications.
-   Relevant announcements and research sources.

### System action

1.  Read the validated task specification.
2.  Search for relevant information based on niche, topic, region, and
    period.
3.  Collect source titles, URLs, publication dates, and relevant
    findings.
4.  Identify candidate topics or supporting content angles.
5.  Compare candidates using transparent relevance criteria.
6.  Select a topic or recommend the strongest angle.
7.  Save research findings and source metadata.
8.  Display the research summary in the dashboard.

### Example research result

  Candidate topic   Research assessment
  ----------------- ---------------------
  AI Agents         Strong relevance
  Agentic Coding    Strong relevance
  Local LLMs        Relevant
  AI Automation     Relevant
  Multimodal AI     Relevant

These are illustrative candidates, not live research findings.

### Research rules

-   Prefer primary and official sources.
-   Use at least three independent relevant sources when available.
-   Never fabricate search volume, trend scores, rankings, or growth
    percentages.
-   Distinguish source-backed facts from the agent's interpretation.
-   Record the actual research period and region.
-   Clearly report when current trend evidence is unavailable.
-   Respect website terms, robots.txt, rate limits, and access
    restrictions.

### Output files

``` text
01_Research/
├── research_report.md
├── research.json
├── sources.json
└── topic_analysis.json
```

### Completion condition

The research report, topic analysis, and available source references are
saved and displayed.

------------------------------------------------------------------------

## 5. Step 4 --- Analysis and Content Generation Agent

**Goal:** Convert research into an approved master content brief that
powers all three design workflows.

### System action

The Analysis and Content Agent uses the local Ollama model to:

1.  Summarize the research.
2.  Identify the strongest content angle.
3.  Define the target audience.
4.  Extract important supporting points.
5.  Generate a headline and opening hook.
6.  Write a LinkedIn post.
7.  Write an Instagram caption.
8.  Generate hashtags and a call to action.
9.  Create a Canva design brief.
10. Create a ChatGPT image-generation prompt.
11. Prepare structured content for the HTML/CSS renderer.
12. Preserve links to supporting research sources.

### Master content brief example

``` json
{
  "selected_topic": "AI Agents",
  "audience": "AI and technology professionals",
  "headline": "How AI Agents Are Changing Software Workflows",
  "key_points": [
    "Research-backed point one",
    "Research-backed point two",
    "Research-backed point three"
  ],
  "linkedin_post": "Complete LinkedIn content...",
  "instagram_caption": "Complete Instagram caption...",
  "hashtags": [
    "#AIAgents",
    "#AIEngineering",
    "#Automation"
  ],
  "call_to_action": "What is your experience with AI agents?",
  "canva_design_brief": "Create a premium technology editorial design...",
  "chatgpt_image_prompt": "Create a professional square social media graphic...",
  "html_css_design_content": {
    "title": "AI Agents",
    "subtitle": "The Next Evolution of AI Workflows",
    "supporting_text": "A concise research-backed supporting message."
  }
}
```

### User review and approval

Before opening the design workflows, the dashboard displays:

-   Selected topic.
-   Research summary.
-   LinkedIn post.
-   Instagram caption.
-   Hashtags.
-   Canva design instructions.
-   ChatGPT image prompt.
-   HTML/CSS design content.

The user can edit and approve the master brief.

### Output files

``` text
02_Content/
├── master_content.md
├── linkedin_post.md
├── instagram_caption.md
├── hashtags.txt
└── design_prompts.md
```

### Completion condition

The master content brief is complete and approved by the user.

------------------------------------------------------------------------

## 6. Step 5 --- Launch Three Design Workflows

**Goal:** Use the same approved content brief to produce three different
visual designs.

After approval, ContentPilot opens or prepares three coordinated working
tabs.

### Tab 1 --- Canva Manual Design

**Website:** https://www.canva.com/

#### System action

1.  Open Canva in the browser.
2.  Navigate to the relevant design area where possible.
3.  Display the Canva design brief and copy-ready content in
    ContentPilot.
4.  Let the user search templates.
5.  Let the user select and edit a design.
6.  Let the user download the final image.
7.  Mark the workflow as awaiting import until the downloaded image is
    provided.

#### User action

-   Search for a suitable template.
-   Select a design.
-   Edit and review the content.
-   Download the final PNG or supported image file.

#### Expected output

``` text
03_Designs/
└── 01_Canva/
    └── canva_design.png
```

#### Status values

-   Not started.
-   Opened.
-   Waiting for user.
-   Downloaded/imported.
-   Completed.
-   Failed.

The system must not claim that Canva was edited or a download completed
without evidence.

### Tab 2 --- ChatGPT Image Generation

**Website:** https://chatgpt.com/

#### System action

1.  Open ChatGPT in the second browser tab.
2.  Prepare the image-generation prompt from the approved master brief.
3.  Display the prompt in the ContentPilot dashboard.
4.  Provide a copy action for the prompt.
5.  Let the user submit the prompt in ChatGPT.
6.  Let the user review and select the generated image.
7.  Let the user download the selected image.
8.  Wait for the user to import the image into ContentPilot.

#### User action

-   Submit the prompt.
-   Review the generated image.
-   Regenerate or refine if required.
-   Download the final image.

#### Expected output

``` text
03_Designs/
└── 02_ChatGPT/
    └── chatgpt_generated_image.png
```

#### Status values

-   Not started.
-   Opened.
-   Prompt ready.
-   Waiting for user.
-   Downloaded/imported.
-   Completed.
-   Failed.

Do not assume ChatGPT generation or downloading has occurred simply
because the website was opened.

### Tab 3 --- Local HTML/CSS Design Generator

**Execution:** Local application and browser renderer.

#### System action

1.  Read the approved HTML/CSS design content.
2.  Select a suitable design template.
3.  Generate or populate HTML and CSS.
4.  Apply configured brand colors, fonts, logo, and layout.
5.  Render the design using Playwright.
6.  Capture a PNG screenshot.
7.  Validate image dimensions and text overflow.
8.  Save the HTML, CSS, and PNG files.

#### User action

The user can preview the design and request changes before accepting it.

#### Expected output

``` text
03_Designs/
└── 03_HTML_CSS/
    ├── design.html
    ├── style.css
    └── html_css_design.png
```

#### Status values

-   Not started.
-   Generating.
-   Rendering.
-   Validation failed.
-   Ready for review.
-   Completed.

### Design coordination rules

All three design workflows must use the same approved topic, key
message, and master content brief.

The system must:

-   Track each design workflow independently.
-   Clearly identify which actions require the user.
-   Allow local HTML/CSS generation even if an external website is
    unavailable.
-   Avoid duplicate browser actions.
-   Avoid automatically submitting external actions without approval.
-   Preserve each original output separately.

### Completion condition

The HTML/CSS graphic has been generated, and Canva and ChatGPT workflows
have either produced imported files or are explicitly marked as waiting
for user action.

------------------------------------------------------------------------

## 7. Step 6 --- Download Import and Quality Validation

**Goal:** Collect the Canva and ChatGPT downloads, combine them with the
local HTML/CSS output, and validate the complete asset set.

### User action

The user downloads the Canva and ChatGPT images and returns to
ContentPilot.

The user can:

-   Select a file through the file picker.
-   Drag and drop an image into the relevant design slot.
-   Preview the imported image.
-   Replace an image.
-   Confirm the asset belongs to Canva or ChatGPT.

### System action

1.  Import the selected files.
2.  Match each file to its design workflow.
3.  Validate file type and size.
4.  Confirm that each image can be opened.
5.  Inspect image dimensions.
6.  Check required asset presence.
7.  Confirm the HTML/CSS source files are saved.
8.  Generate a quality report.
9.  Identify missing or invalid assets.

### Quality checks

  Check             Expected result
  ----------------- ------------------------------
  Canva image       Imported and readable
  ChatGPT image     Imported and readable
  HTML/CSS image    Generated and readable
  Image format      Supported PNG or JPEG
  Dimensions        Match configured export size
  Content files     Present
  Research files    Present
  Source links      Preserved
  HTML/CSS source   Saved and reproducible
  Duplicate files   Detected and handled safely

### Missing-file behavior

If the user has not downloaded an external image:

-   Keep its workflow status as waiting for user.
-   Display which asset is missing.
-   Allow the user to continue later.
-   Do not create a fake image or mark the project fully complete.

### Output

A validated asset set and quality report.

------------------------------------------------------------------------

## 8. Step 7 --- Final Output Folder and Completion

**Goal:** Save all research, content, design files, and reports in one
organized project folder.

### Final folder structure

``` text
ContentPilotAI/
└── Final_Projects/
    └── AI_Agents_India_001/
        │
        ├── 01_Research/
        │   ├── research_report.md
        │   ├── research.json
        │   ├── sources.json
        │   └── topic_analysis.json
        │
        ├── 02_Content/
        │   ├── master_content.md
        │   ├── linkedin_post.md
        │   ├── instagram_caption.md
        │   ├── hashtags.txt
        │   └── design_prompts.md
        │
        ├── 03_Designs/
        │   ├── 01_Canva/
        │   │   └── canva_design.png
        │   │
        │   ├── 02_ChatGPT/
        │   │   └── chatgpt_generated_image.png
        │   │
        │   └── 03_HTML_CSS/
        │       ├── design.html
        │       ├── style.css
        │       └── html_css_design.png
        │
        └── 04_Final_Report/
            ├── output_summary.json
            └── quality_report.json
```

### System action

-   Create a unique project folder.
-   Copy validated files into their correct locations.
-   Preserve the original imported files where required.
-   Generate a final output summary.
-   Save the task's completion status and timestamps in SQLite.
-   Display the final project preview and file locations in the
    dashboard.

### Example final dashboard

``` text
CONTENTPILOT AI — TASK COMPLETED

Project: AI Agents India
Task ID: task_001

RESEARCH
  Complete

CONTENT
  Complete

DESIGN OUTPUTS
  Canva design          Imported
  ChatGPT image         Imported
  HTML/CSS design       Generated

QUALITY VALIDATION
  Passed

FINAL PROJECT
  Saved successfully

[Preview Designs] [Open Project Folder]
```

The example shows the intended interface. The application must only
display completion when the corresponding files and states have actually
been verified.

### Completion condition

All required files are saved and validated, or any missing user-assisted
output is clearly marked as pending. A fully completed task requires all
required assets.

------------------------------------------------------------------------

## 9. Workflow Status Model

Use explicit status values for the overall task and each stage.

### Overall task statuses

-   `created`
-   `recording`
-   `transcribing`
-   `awaiting_clarification`
-   `researching`
-   `generating_content`
-   `awaiting_approval`
-   `launching_design_workflows`
-   `awaiting_external_designs`
-   `generating_local_design`
-   `importing_assets`
-   `validating`
-   `completed`
-   `partially_completed`
-   `failed`
-   `cancelled`

### Design workflow statuses

-   `not_started`
-   `opened`
-   `in_progress`
-   `waiting_for_user`
-   `asset_imported`
-   `validating`
-   `completed`
-   `failed`
-   `skipped`

Store status transitions with timestamps and task events. Do not infer
completion from a browser tab being open.

## 10. Human Approval Points

The workflow is semi-autonomous by design.

  Stage                 User approval or action
  --------------------- -------------------------------------
  Voice transcription   Correct transcript if needed
  Intent extraction     Confirm task requirements
  Research              Review findings and topic
  Content generation    Edit and approve master brief
  Canva                 Select, edit, and download
  ChatGPT               Submit prompt, review, and download
  HTML/CSS              Review local design
  Asset import          Confirm downloaded files
  Final export          Review project package

The application can automate local tasks while keeping external website
actions transparent and user-controlled.

## 11. Error Handling and Recovery

  -----------------------------------------------------------------------
  Failure                             Expected behavior
  ----------------------------------- -----------------------------------
  Microphone permission denied        Show instructions and allow text
                                      input

  Transcription failure               Allow retry or manual transcript

  Missing task information            Ask for clarification

  Research website unavailable        Try another permitted source and
                                      report limitations

  Local model unavailable             Show setup guidance and do not call
                                      a paid API silently

  Canva unavailable                   Keep Canva workflow pending;
                                      continue local generation

  ChatGPT unavailable                 Keep ChatGPT workflow pending;
                                      continue local generation

  HTML/CSS rendering failure          Save error details and allow retry

  Invalid imported image              Reject it and explain the problem

  Missing external download           Keep the relevant workflow pending

  Application interrupted             Resume from the last safe
                                      checkpoint
  -----------------------------------------------------------------------

Do not repeat a completed external action automatically. Ask the user
before relaunching or repeating it.

## 12. Definition of Done

The seven-step workflow is accepted when the user can:

1.  Speak a content request.
2.  Review and confirm its transcription and intent.
3.  Receive source-backed research.
4.  Review and approve the generated master content brief.
5.  Open Canva and ChatGPT workflows and generate a local HTML/CSS
    design.
6.  Import the two external downloads and validate all three design
    outputs.
7.  Receive one structured final project folder with research, content,
    images, source code, and a quality report.

**Final product experience:**

**One voice command → Voice understanding → Research → Analysis →
Content generation → Canva + ChatGPT + HTML/CSS → Download import →
Quality validation → Organized final output.**
