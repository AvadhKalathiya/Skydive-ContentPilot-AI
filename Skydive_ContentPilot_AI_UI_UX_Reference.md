# Skydive ContentPilot AI --- UI/UX Reference

## Light Theme Dashboard, Workflow Diagram, and Screen Expectations

**Product:** Skydive ContentPilot AI\
**Document type:** UI/UX design reference\
**Version:** V1\
**Theme:** Light, clean, professional, minimal\
**Primary experience:** Voice-first AI content production dashboard

------------------------------------------------------------------------

## 1. UI/UX Vision

Design a polished, modern SaaS-style dashboard for **Skydive
ContentPilot AI**, a voice-controlled autonomous content production
platform.

The interface should feel like a professional AI productivity
application: simple, spacious, trustworthy, and easy to understand.

### Design principles

-   Use a light theme throughout the application.
-   Prefer white and very light grey surfaces.
-   Use a restrained blue accent for primary actions.
-   Use clear typography and generous spacing.
-   Use subtle borders and soft shadows rather than heavy gradients.
-   Make workflow progress visible at all times.
-   Distinguish automated actions from actions requiring the user's
    input.
-   Make generated content and design previews easy to review.
-   Keep the interface responsive for desktop and tablet.
-   Avoid clutter, oversized cards, excessive animations, and dark
    backgrounds.

The application should not look like a generic chatbot. It should look
like an AI production workspace with task management, research, content
editing, design coordination, and file delivery.

------------------------------------------------------------------------

## 2. Light Theme Design System

### Color palette

  Purpose                Color                  Hex
  ---------------------- ---------------------- -----------
  Main background        Very light cool grey   `#F7F9FC`
  Main surface / cards   White                  `#FFFFFF`
  Primary accent         Professional blue      `#2563EB`
  Primary hover          Deep blue              `#1D4ED8`
  Main text              Dark navy-grey         `#172033`
  Secondary text         Slate grey             `#64748B`
  Border                 Light grey             `#E2E8F0`
  Subtle blue surface    Pale blue              `#EFF6FF`
  Success                Green                  `#16A34A`
  Warning                Amber                  `#D97706`
  Error                  Red                    `#DC2626`
  Neutral status         Slate                  `#64748B`

### Theme rules

-   Page background: `#F7F9FC`.
-   Cards and side panels: `#FFFFFF`.
-   Primary buttons: `#2563EB` with white text.
-   Secondary buttons: white background with a light border.
-   Main headings: `#172033`.
-   Supporting text: `#64748B`.
-   Dividers and card borders: `#E2E8F0`.
-   Use status colors only to communicate actual state.
-   Avoid large saturated color blocks.
-   Do not use a dark theme for the V1 reference.

### Typography

Recommended fonts:

-   Inter
-   Geist
-   system sans-serif fallback

Typography guidance:

-   Page title: 24--28 px, semibold.
-   Section title: 16--20 px, semibold.
-   Card title: 14--16 px, semibold.
-   Body: 14 px.
-   Supporting labels: 12--13 px.
-   Button text: 14 px, medium.

### Shape and spacing

-   Main content max width: approximately 1440 px.
-   Sidebar width: approximately 248 px.
-   Header height: approximately 64 px.
-   Card radius: 12--16 px.
-   Input radius: 8--10 px.
-   Button radius: 8--10 px.
-   Use a consistent 8 px spacing scale.
-   Use subtle shadows only where they improve hierarchy.

------------------------------------------------------------------------

## 3. Application Navigation

Use a fixed left sidebar, a compact top header, and a scrollable main
content area.

### Left sidebar

Brand area:

-   Product icon.
-   **ContentPilot AI** wordmark.
-   Small label: `AI CONTENT WORKSPACE`.

Navigation:

1.  Overview
2.  Create with Voice
3.  Research
4.  Content Studio
5.  Design Studio
6.  Asset Manager
7.  Project History
8.  Brand Settings

Bottom sidebar:

-   Local system status.
-   Model status.
-   Settings shortcut.
-   User/profile area if authentication is implemented.

### Top header

-   Current page title or breadcrumb.
-   Global task status.
-   Local AI status indicator.
-   Notifications or activity indicator.
-   User menu if applicable.

Keep navigation labels clear and avoid unnecessary menu nesting.

------------------------------------------------------------------------

## 4. Main Dashboard --- Overview

### Purpose

Give the user a quick view of current work, recent projects, and the
primary voice-command action.

### Layout

**Top section**

-   Heading: `Good morning`
-   Supporting text: `What would you like to create today?`
-   Primary action: `Start with Voice`
-   Secondary action: `Create Manually`

**Voice command panel**

A prominent white card containing:

-   Microphone icon.
-   Text: `Tell ContentPilot what you want to create`
-   Large circular record button.
-   Recording state.
-   Transcribed command preview.
-   Start, stop, and clear actions.
-   Manual text command fallback.

**Current task panel**

Show:

-   Task name.
-   Current stage.
-   Overall progress.
-   Current agent activity.
-   Last updated time.
-   Continue task action.

**Workflow summary**

Display the seven workflow stages as a compact horizontal or vertical
progress tracker:

1.  Voice Command
2.  Intent Understanding
3.  Trend Research
4.  Analysis & Content
5.  Three Design Workflows
6.  Import & Quality Check
7.  Final Output

**Recent projects**

Show recent task cards or rows with:

-   Project title.
-   Topic.
-   Creation date.
-   Task status.
-   Number of completed design assets.
-   Open project action.

### Dashboard wireframe

``` text
┌──────────────────────────────────────────────────────────────────────┐
│ ContentPilot AI                         Local AI: Ready     Settings  │
├──────────────────┬───────────────────────────────────────────────────┤
│                  │ Overview                                          │
│  BRAND           │                                                   │
│  ContentPilot AI │ What would you like to create today?              │
│                  │                                                   │
│  Overview        │ ┌───────────────────────────────────────────────┐  │
│  Create with     │ │           Start with Voice                   │  │
│  Voice           │ │                                               │  │
│  Research        │ │       [ Microphone / Record ]                 │  │
│  Content Studio  │ │  Speak your niche, topic, or content goal     │  │
│  Design Studio   │ └───────────────────────────────────────────────┘  │
│  Asset Manager   │                                                   │
│  Project History │ Current Task                                      │
│  Brand Settings  │ ┌───────────────────────────────────────────────┐  │
│                  │ │ AI Agents India     Researching     35%       │  │
│                  │ │ Current stage and recent agent activity       │  │
│                  │ └───────────────────────────────────────────────┘  │
│                  │                                                   │
│                  │ Workflow Progress                                 │
│                  │ 1 Voice → 2 Intent → 3 Research → ... → 7 Output  │
│                  │                                                   │
│                  │ Recent Projects                                   │
│                  │ [Project card] [Project card] [Project card]      │
└──────────────────┴───────────────────────────────────────────────────┘
```

------------------------------------------------------------------------

## 5. Voice Workspace

### Purpose

Make voice command creation the simplest and most prominent interaction.

### Components

-   Microphone recording button.
-   Recording duration.
-   Audio waveform or simple recording indicator.
-   Transcription status.
-   Editable transcript text area.
-   Extracted task summary.
-   Confirm task button.
-   Cancel and retry actions.
-   Manual command entry fallback.

### States

**Idle**

-   Text: `Press the microphone and speak your command.`
-   Primary button: `Start Recording`.

**Recording**

-   Clear recording indicator.
-   Text: `Listening...`
-   Button: `Stop Recording`.

**Transcribing**

-   Spinner or progress indicator.
-   Text: `Converting speech to text...`

**Transcript ready**

-   Editable transcript.
-   Button: `Confirm & Continue`.

**Clarification required**

-   Clearly state which information is missing.
-   Ask one focused question.
-   Preserve the already captured transcript.

Do not begin research until the task is sufficiently clear and
confirmed.

------------------------------------------------------------------------

## 6. Intent Confirmation Screen

### Purpose

Show how the system understood the user's voice command before running
research.

Display structured fields:

-   Niche.
-   Topic.
-   Region.
-   Research period.
-   Audience.
-   Platforms.
-   Tone.
-   Deliverables.

Use editable fields or simple controls.

Example:

``` text
CONFIRM YOUR CONTENT TASK

Niche:             AI Engineering
Topic:             Discover trending topics
Region:            India
Research period:   Last 7 days
Audience:          Technology professionals
Platforms:         LinkedIn, Instagram
Tone:              Professional

Deliverables:
  ✓ Research report
  ✓ LinkedIn post
  ✓ Instagram caption
  ✓ Canva design workflow
  ✓ ChatGPT image workflow
  ✓ HTML/CSS graphic

[Edit Request]                       [Confirm & Research]
```

The user must be able to correct incorrect intent extraction.

------------------------------------------------------------------------

## 7. Research Workspace

### Purpose

Present research in a transparent and easy-to-review format.

### Layout

**Research header**

-   Task title.
-   Niche and topic.
-   Region and research period.
-   Research status.

**Topic discovery**

Show candidate topic cards or rows containing:

-   Topic title.
-   Short explanation.
-   Relevance assessment.
-   Supporting source count.
-   Selection state.

Do not display fabricated trend percentages or search volumes.

**Selected topic panel**

-   Selected topic.
-   Why it was selected.
-   Main content angle.
-   Key findings.
-   Important caveats.

**Sources panel**

Each source row should show:

-   Source title.
-   Domain.
-   Publication date, when available.
-   Short supporting summary.
-   Open source link.

**Actions**

-   Select another topic.
-   Refresh research.
-   Continue to Content Studio.

### Research states

-   Searching.
-   Reading sources.
-   Analyzing topics.
-   Ready for review.
-   Limited evidence.
-   Failed.

Always show the actual status. Never show research as complete if the
sources were not collected.

------------------------------------------------------------------------

## 8. Content Studio

### Purpose

Allow the user to review and edit the master content brief before design
production.

### Layout

Use a two-column desktop layout.

**Main editor column**

-   Selected topic.
-   Headline.
-   Opening hook.
-   LinkedIn post editor.
-   Instagram caption editor.
-   Hashtags.
-   Call to action.

**Side panel**

-   Research summary.
-   Source references.
-   Target audience.
-   Writing tone.
-   Design brief status.

**Design prompt section**

Provide three separate panels:

1.  Canva design brief.
2.  ChatGPT image-generation prompt.
3.  HTML/CSS graphic content.

Each prompt panel should include a copy action.

**Primary actions**

-   Save Changes.
-   Regenerate Selected Section.
-   Approve Content & Open Design Studio.

Keep source references accessible when the user edits factual claims.

------------------------------------------------------------------------

## 9. Design Studio --- Three Coordinated Workflows

### Purpose

Make the three design workflows understandable and easy to manage from
one screen.

Use three equal-width cards on large screens, or vertically stacked
cards on smaller screens.

### Design Studio header

-   Project title.
-   Approved topic.
-   Master content brief status.
-   Overall design progress.

### Card 1 --- Canva

Visual identity:

-   Canva label and icon.
-   Status.
-   Design brief preview.
-   `Open Canva` action.
-   `Copy Design Brief` action.
-   `Import Download` action.
-   Imported image preview.

Description:

`Choose a template, customize your design in Canva, download it, and import it here.`

### Card 2 --- ChatGPT

Visual identity:

-   ChatGPT label and icon.
-   Status.
-   Image prompt preview.
-   `Open ChatGPT` action.
-   `Copy Image Prompt` action.
-   `Import Download` action.
-   Generated image preview.

Description:

`Use the prepared image prompt in ChatGPT, review the result, download it, and import it here.`

### Card 3 --- HTML/CSS

Visual identity:

-   Code/design icon.
-   Status.
-   Template preview.
-   `Generate Design` action.
-   `Preview Design` action.
-   `Regenerate` action.
-   `Download PNG` action.
-   HTML/CSS source access.

Description:

`Generate a local graphic automatically using HTML, CSS, and Playwright.`

### Three-card wireframe

``` text
┌─────────────────────────────────────────────────────────────────────┐
│ Design Studio                                      2 of 3 ready      │
│ Project: AI Agents India                                             │
│ Approved content brief                                               │
├───────────────────────┬───────────────────────┬─────────────────────┤
│ CANVA                 │ CHATGPT               │ HTML/CSS            │
│                       │                       │                     │
│ [Design preview]      │ [Image preview]       │ [Design preview]    │
│                       │                       │                     │
│ Manual template       │ Image generation      │ Local renderer      │
│ editing               │ workflow              │                     │
│                       │                       │                     │
│ [Open Canva]          │ [Open ChatGPT]        │ [Generate Design]   │
│ [Copy Brief]          │ [Copy Prompt]         │ [Preview]           │
│ [Import Download]     │ [Import Download]    │ [Download PNG]      │
│                       │                       │                     │
│ Waiting for user      │ Waiting for user      │ Generated           │
└───────────────────────┴───────────────────────┴─────────────────────┘
```

### Critical interaction rules

-   Launch the external tabs only after the master content brief is
    approved.
-   Use the same approved topic and content across all three workflows.
-   Do not imply that Canva or ChatGPT has completed an action just
    because its tab opened.
-   Show `Waiting for user` when manual work is required.
-   Allow HTML/CSS generation to continue independently.
-   Keep each design's status separate.

------------------------------------------------------------------------

## 10. Asset Import and Quality Check Screen

### Purpose

Provide one place to collect and validate all three design outputs.

### Layout

Show three asset slots:

-   Canva image.
-   ChatGPT generated image.
-   HTML/CSS generated image.

Each slot includes:

-   Image preview.
-   Source workflow.
-   File name.
-   Format.
-   Dimensions.
-   Import or replace action.
-   Validation status.

### Import interactions

-   File picker.
-   Drag and drop.
-   Image preview.
-   Replace asset.
-   Remove asset with confirmation.
-   Open local project folder where supported.

### Quality summary

Show checks for:

-   File present.
-   File readable.
-   Supported image format.
-   Expected dimensions.
-   Content and research files present.
-   Source links preserved.
-   HTML/CSS source saved.
-   Missing assets.

### Example validation summary

``` text
ASSET VALIDATION

Canva image:          Imported
ChatGPT image:        Imported
HTML/CSS image:       Passed

Research files:       Passed
Content files:        Passed
Source references:    Passed
HTML/CSS source:      Passed

Overall: Ready for final export
```

Only show `Passed` after actual validation.

------------------------------------------------------------------------

## 11. Final Project Screen

### Purpose

Give the user a clean final view of the content package.

### Layout

**Header**

-   Project title.
-   Completion status.
-   Creation date.
-   Open project folder action.

**Design gallery**

Show the three final graphics side by side:

1.  Canva design.
2.  ChatGPT image.
3.  HTML/CSS design.

Each preview should support:

-   Larger preview.
-   File name.
-   Dimensions.
-   Source workflow.
-   Open or reveal file action where supported.

**Content package**

-   Research report.
-   LinkedIn post.
-   Instagram caption.
-   Hashtags.
-   Design prompts.
-   Quality report.

**Actions**

-   Open Project Folder.
-   Preview All Designs.
-   Export Project Summary.
-   Create Another Project.

Do not show a fully completed status if required external assets are
still missing.

------------------------------------------------------------------------

## 12. Project History

### Purpose

Allow the user to revisit previous content production tasks.

Use a clean table or card list.

Columns:

-   Project name.
-   Topic.
-   Created date.
-   Research status.
-   Content status.
-   Design status.
-   Overall task status.
-   Open project action.

Include:

-   Search by project or topic.
-   Filter by date.
-   Filter by status.
-   Sort by newest.
-   Open a previous output folder.

Avoid displaying raw technical logs in the primary history view. Provide
a separate details view for task events and errors.

------------------------------------------------------------------------

## 13. Brand Settings

### Purpose

Allow the user to configure consistent visual branding across all design
outputs.

Settings:

-   Brand name.
-   Logo upload.
-   Primary color.
-   Secondary color.
-   Background color.
-   Font preference.
-   Default graphic dimensions.
-   Default platform.
-   Preferred language.
-   Default tone.

Provide a live preview of the brand settings.

Do not require brand configuration before a user can create their first
project. Provide sensible defaults.

------------------------------------------------------------------------

## 14. Global Workflow Status and Progress

The user should always understand:

-   What the application is doing.
-   Which agent or workflow is active.
-   What has completed.
-   What is waiting for user input.
-   What failed.
-   What action is available next.

### Progress stages

1.  Voice Command.
2.  Intent Understanding.
3.  Trend Research.
4.  Analysis and Content Generation.
5.  Three Design Workflows.
6.  Download Import and Quality Check.
7.  Final Output.

### Status presentation

  Status             Visual treatment
  ------------------ ------------------
  Not started        Neutral grey
  In progress        Blue
  Waiting for user   Amber
  Completed          Green
  Failed             Red
  Skipped            Neutral grey

Use a small badge and explanatory text. Do not rely on color alone.

### Activity log

Display concise human-readable events such as:

-   Voice command transcribed.
-   Task requirements confirmed.
-   Research sources collected.
-   Topic analysis completed.
-   Master content brief generated.
-   Canva tab opened --- waiting for user.
-   ChatGPT prompt prepared --- waiting for user.
-   HTML/CSS design rendered.
-   Image imported.
-   Quality validation completed.

Do not display fabricated agent activity.

------------------------------------------------------------------------

## 15. Responsive Behavior

### Desktop

-   Full left sidebar.
-   Main workspace with two- or three-column layouts.
-   Three design cards displayed side by side.
-   Larger image previews.

### Tablet

-   Collapsible sidebar.
-   Two-column cards where practical.
-   Three design workflows may wrap to a vertical layout.
-   Maintain visible primary actions.

### Mobile

-   Compact navigation or drawer.
-   Voice command panel first.
-   One-column workflow cards.
-   Stacked research and content sections.
-   Full-width primary actions.
-   Touch-friendly controls.

The main V1 optimization target is desktop because the workflow involves
multiple browser tabs and file downloads.

------------------------------------------------------------------------

## 16. Accessibility and Interaction Requirements

-   Use semantic headings and buttons.
-   Provide visible keyboard focus.
-   Label microphone and file-upload controls.
-   Provide text alternatives for icons.
-   Ensure sufficient text/background contrast.
-   Do not use color as the only status indicator.
-   Provide clear error messages.
-   Support keyboard navigation.
-   Provide a text-command fallback when microphone access is
    unavailable.
-   Use clear confirmation before deleting or replacing files.

------------------------------------------------------------------------

## 17. Recommended Frontend Component Structure

``` text
frontend/
└── src/
    ├── app/
    │   ├── dashboard/
    │   ├── voice/
    │   ├── research/
    │   ├── content-studio/
    │   ├── design-studio/
    │   ├── assets/
    │   ├── history/
    │   └── settings/
    │
    ├── components/
    │   ├── layout/
    │   │   ├── AppSidebar.tsx
    │   │   ├── TopHeader.tsx
    │   │   └── PageContainer.tsx
    │   │
    │   ├── voice/
    │   │   ├── VoiceRecorder.tsx
    │   │   ├── AudioStatus.tsx
    │   │   └── TranscriptEditor.tsx
    │   │
    │   ├── workflow/
    │   │   ├── WorkflowStepper.tsx
    │   │   ├── TaskProgress.tsx
    │   │   └── ActivityTimeline.tsx
    │   │
    │   ├── research/
    │   │   ├── TopicCard.tsx
    │   │   └── SourceList.tsx
    │   │
    │   ├── content/
    │   │   ├── ContentEditor.tsx
    │   │   └── PromptPanel.tsx
    │   │
    │   ├── design/
    │   │   ├── DesignWorkflowCard.tsx
    │   │   ├── CanvaWorkflow.tsx
    │   │   ├── ChatGPTWorkflow.tsx
    │   │   └── HtmlCssWorkflow.tsx
    │   │
    │   ├── assets/
    │   │   ├── AssetUploader.tsx
    │   │   ├── AssetPreview.tsx
    │   │   └── QualityChecklist.tsx
    │   │
    │   └── ui/
    │
    └── lib/
        ├── api.ts
        ├── types.ts
        └── utils.ts
```

------------------------------------------------------------------------

## 18. UI/UX Acceptance Criteria

The UI is accepted when:

1.  The application consistently uses the specified light theme.
2.  Sidebar navigation and top header work.
3.  The dashboard makes voice task creation the primary action.
4.  The user can record, transcribe, edit, and confirm a command.
5.  Intent confirmation is understandable and editable.
6.  Research findings and source links are easy to review.
7.  Content can be edited before approval.
8.  Canva, ChatGPT, and HTML/CSS are clearly separated into three design
    workflows.
9.  The interface distinguishes automated actions from user-assisted
    actions.
10. The user can import and preview external downloads.
11. The final screen shows the three design outputs and project files.
12. Statuses reflect actual backend state.
13. Loading, empty, error, waiting, and completed states are designed.
14. The desktop experience is responsive and usable on tablet and
    mobile.
15. No page is merely a static mockup: controls must be connected to
    working application behavior.

------------------------------------------------------------------------

## 19. UI Implementation Instruction

Build the interface using:

-   Next.js.
-   TypeScript.
-   Tailwind CSS.
-   Reusable React components.
-   Accessible UI patterns.
-   Light theme tokens defined centrally.

Use the product workflow and backend API as the source of truth.

First implement the dashboard shell and design system. Then build the
voice workspace, research workspace, content studio, three-tab design
studio, asset manager, and final project view.

Use realistic sample data only for development previews. Clearly
distinguish sample data from live task results.

Do not create fake success states, fake research results, fake
downloads, or decorative controls that do not work.

**The desired visual result:** a premium, minimal, light-mode AI
production dashboard with a clear voice-first entry point, transparent
seven-step workflow, three coordinated design cards, and a polished
final asset gallery.
