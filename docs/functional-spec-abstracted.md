# Functional Specification: Multi-Agentic Educational Learning App

## 1. Purpose and Scope

This application is a multi-agent educational assistant that, given a curriculum board, grade, and subject, automatically retrieves the syllabus and generates explanations, examples, real-life applications, practice worksheets, revision tips, and multi-level workbooks for school students.

The goal is to enhance conceptual understanding and practice for school children (grades 1–12) across Indian and international curricula (CBSE, ICSE, IGCSE, etc.) using an agentic workflow built with OpenAI LLM provider.

The system must minimize manual content authoring by orchestrating multiple specialized agents to research syllabus details, generate structured learning content, and surface tips and tricks from web sources.

Deliver a curriculum-aligned, multi-agent assistant for grades 1–12 students (age 5–18) across CBSE, ICSE, IGCSE boards, generating explanations, worked examples, tips, and worksheets, orchestrated via OpenAI LLM, with a React frontend and Python backend.

## 2. Target Audience

- **Students Age Range:** 5–18 years (grades 1–12)
- **Language of Instruction:** English as the primary language, with the content written in clear, age-appropriate English and support for adding regional language localizations later (e.g., Hindi, Tamil, etc.) if needed

Primary users are students aged roughly 5–18 and their parents or teachers who want structured learning journeys aligned to recognized boards like CBSE, ICSE, and IGCSE.

The system focuses initially on classes 1–12, where boards introduce more formal subject separation into physics, chemistry, biology, mathematics, and social sciences.

## 3. High-Level Workflow

1) User selects:
- Board: CBSE, ICSE, IGCSE (extendable list)
- Class: 1-12
- Subject: physics, chemistry, maths, biology (extendable to others)

2) Root Orchestrator Agent validates inputs, creates a "learning plan job," and spawns specialized child agents for syllabus retrieval, content generation, revision tips, and workbook generation.

3) The system aggregates outputs into a unified "Course View" per chapter and concept, which can be browsed on web or mobile.

**User Flow:**
User selects curriculum → grade → subject → OpenAI LLM Orchestrator → SyllabusAgent (syllabus fetch) → Content/Revision/Workbook generation → UI renders course view → Download as PDF.

## 4. Architecture Overview

### System Architecture

```mermaid
graph TD
    UI[React Frontend] --> API[Python FastAPI Backend]
    API --> Orchestrator[OpenAI LLM Agent Orchestrator]
    Orchestrator --> SyllabusAgent
    Orchestrator --> ContentAgent
    Orchestrator --> RevisionAgent
    Orchestrator --> WorkbookAgent
    API -- PDF Export --> PDF[PDF Service]
    API -.->|Download / Upload| User
    subgraph DevOps Pipeline
      Dev[Docker Compose Local]
      Prod[Helm on K8s]
      Make[Makefile Build/Deploy]
    end
```

### Agent Architecture

- Root Agent (EducationOrchestrator) defined as the orchestrator entry point, responsible for interpreting user intent, maintaining state, and delegating to specialized agents via agent tools.
- Specialized child agents (SyllabusAgent, ContentAgent, RevisionAgent, WorkbookAgent) are each configured with their own tools (web search, retrieval APIs, datastore access) and prompt profiles in the agent framework.

### Core Tech Stack

- OpenAI LLM provider (GPT-4, GPT-3.5-turbo) for agent-based content generation and orchestration
- OpenAI API for defining and orchestrating multi-agent workflows and tools
- Optional: Vector store and document storage for caching syllabus and generated content to avoid repeated calls

## 5. Input and Session Flow

- Step 1: Initial input screen
    - Drop-down: Board = {CBSE, ICSE, IGCSE, Other}
    - Drop-down: Class = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12}
    - Drop-down / chips: Subject = {Physics, Chemistry, Maths, Biology, …}

- Step 2: Confirmation and scope
    - User can optionally select: "Whole year syllabus" or "Specific chapter / concept" (free-text)
    - Root Agent stores this as session metadata and triggers downstream agents

- Step 3: Background processing
    - Progress indicator shows status (e.g., "Collecting syllabus", "Creating explanations", "Preparing worksheets")
    - User can access intermediate results chapter by chapter as they get ready

## 6. Agent Definitions

### 1) Root Orchestrator Agent (EducationOrchestrator)

**Responsibilities:**
- Interpret user input and normalize board/class/subject into an internal schema
- Create and manage a multi-step workflow, calling child agents in sequence or parallel where appropriate, using agent tools
- Track state across steps (selected syllabus, generated content, progress, errors)
- Resolve conflicts (e.g., duplicated concept names, inconsistent chapter ordering) before presenting to user

### 2) SyllabusAgent

**Inputs:** board, class, subject, optional chapter filter

**Tools:**
- Web search / curriculum APIs to retrieve official or reputable syllabus outlines, respecting copyright (no verbatim copying)
- Local cache / DB of previously normalized syllabi

**Outputs (to Orchestrator):**
- Normalized syllabus object:
    - Chapters: ordered list
    - Concepts per chapter: short titles and brief description lines synthesized in original wording (not copied)

**Behavior:**
- If multiple sources conflict, choose majority or most trusted source and mark confidence
- Return structured data only; no long explanations

### 3) ContentAgent

**Triggered after:** SyllabusAgent returns a normalized syllabus

**Responsibilities per concept:**
- Detailed explanation: age-appropriate, kid-friendly explanation of each concept (1–3 screens, avoiding direct source copying)
- Step-by-step example: at least one fully worked example problem explaining the concept with incremental steps
- Real-life application section: 2–3 short scenarios where the concept is used in daily life, experiments, or technology
- Worksheet section:
    - Minimum 10 practice questions per concept (mix of direct, application, and reasoning questions)
    - Questions tagged with difficulty (basic/medium/advanced) and type (MCQ, short answer, numerical, reasoning)

**Outputs:**
- Content bundle per chapter and concept, tagged with readability level and estimated time to complete

### 4) RevisionAgent (Tips & Tricks Agent)

**Responsibilities:**
- For each concept, generate:
    - Quick revision notes (formula sheets, key points, common mistakes)
    - Tips and tricks to solve common question types quickly (pattern spotting, shortcut methods, elimination strategies), based on patterns from web examples, but phrased originally
- Must ensure tips are correct, curriculum-aligned, and not misleading or over-optimistic (no unrealistic "always works" tricks)

**Tools:**
- Web search for common exam patterns and question styles for that board and class
- Cached workbook/problem databases if available

**Outputs:**
- Per-concept revision card with:
    - "Key Ideas"
    - "Fast Methods"
    - "Common Mistakes & Traps"

### 5) WorkbookAgent

**Responsibilities:**
- Generate structured "workbooks" that aggregate worksheets concept-wise and chapter-wise into three difficulty bands: Basic, Medium, Expert
- Ensure each workbook has:
    - Basic: foundational questions directly applying definitions and formulas
    - Medium: multi-step problems and moderate word problems
    - Expert: challenging, exam-level and slightly above, including multi-concept integration

**Constraints:**
- Avoid repeating identical questions across concepts; vary numbers, context, and wording
- Tag each question with concept, chapter, difficulty, and expected solving time

**Outputs:**
- Downloadable bundles (e.g., printable PDF or in-app sets) grouped as:
    - Chapter-wise workbook
    - Whole-term workbook

## 7. Orchestration Logic (Multi-Agent Workflow)

### Complete Workflow

```mermaid
graph TD
    subgraph "User Journey"
        Select[Select Board/Class/Subject]
        ValidateInputs[Root Orchestrator validates]
        FetchSyllabus[SyllabusAgent fetches Syllabus]
        GenerateContent[ContentAgent generates content]
        GenerateRevision[RevisionAgent makes tips]
        GenerateWorksheets[WorkbookAgent builds sets]
        QA[Orchestrator aggregates/QA checks]
        Render[UI renders view]
        ExportPDF[User triggers PDF export]
        Select --> ValidateInputs --> FetchSyllabus
        FetchSyllabus --> GenerateContent
        FetchSyllabus --> GenerateRevision
        FetchSyllabus --> GenerateWorksheets
        GenerateContent --> QA
        GenerateRevision --> QA
        GenerateWorksheets --> QA
        QA --> Render
        Render --> ExportPDF
    end
```

### Phase 1: Setup
- EducationOrchestrator validates board/class/subject, creates a job ID, and logs user request

### Phase 2: Syllabus retrieval
- Orchestrator calls SyllabusAgent
- On success, stores syllabus in a structured format and passes it as context to ContentAgent, RevisionAgent, and WorkbookAgent

### Phase 3: Parallel content generation
- ContentAgent and RevisionAgent run in parallel over the syllabus's concept list, batched by chapter for efficiency
- WorkbookAgent starts once each chapter's basic concept definitions and question templates are ready, allowing incremental generation

### Phase 4: Aggregation and QA
- Orchestrator performs light consistency checks:
    - All concepts have explanations, at least one example, and minimum 10 worksheet questions
    - All concepts have a revision card and appear in at least one workbook difficulty band
- If gaps are detected, Orchestrator re-calls the relevant agent with a "fill gaps" instruction for missing concepts or insufficient question count

### Phase 5: Delivery
- Orchestrator composes the "Course View":
    - Board/Class/Subject metadata
    - Chapter list with progress
    - Concept pages, each with:
        - Concept overview
        - Detailed explanation
        - Step-by-step example
        - Real-life usage
        - Worksheets
        - Revision card
        - Links into basic/medium/expert workbooks

## 8. Technical Implementation

### UI Implementation

- **Frontend:** Built with React.js (function components/hooks)
- **Flow:**
    - Guided selectors (Board > Grade > Subject)
    - Show course tree, explanations, examples, revision tips, and workbooks
    - "Download PDF" on any scope (concept/chapter/course)

### Backend Implementation

- **Backend:** Python (FastAPI/Flask)
- **OpenAI Integration:** Python agent runners use OpenAI API for workflow orchestration and content generation
- **PDF Service:** PDFKit or WeasyPrint (or similar) for rendering educational content as PDFs on request

### Containerization and Deployment

- **Local Development:** Use `docker-compose` to spin up frontend, backend, and any required ML microservices
- **Production:** Kubernetes (K8s) deployment with Helm charts (app, ingress, storage configs)
- **Makefile:**
    - `make build-local` (docker-compose up/build with local volumes)
    - `make deploy-local` (bring up stack locally)
    - `make build-prod` (build prod image)
    - `make deploy-prod` (deploy Helm chart)

## 9. Functional Requirements

### Core Functions

- F1: User onboarding and curriculum selection (board, class, subject)
- F2: Syllabus fetch: system retrieves and normalizes official or trusted syllabus for given criteria
- F3: Concept-level content generation with explanations, examples, applications, and worksheets
- F4: Revision tips and tricks generation, filtered for correctness and age appropriateness
- F5: Workbook generation with basic/medium/expert partitions
- F6: Caching and reuse of generated content per board-class-subject combination
- F7: Simple navigation UI: board/class/subject selector, chapter tree, concept page, workbook viewer

### Non-Functional Requirements

- N1: Response time: initial syllabus and first chapter content should be available within a few seconds to a minute, with remaining chapters streamed progressively
- N2: Reliability: workflows should be resilient to partial failures (e.g., if one chapter fails, others still load)
- N3: Compliance: no copyrighted text copied from syllabi or web; content must be paraphrased and original
- N4: Observability: logs for each agent call, with metrics on failure rates and latency

## 10. Data Model (Conceptual)

Key entities:

- Board: {id, name, description}
- Class: {id, name, numeric_level}
- Subject: {id, name, board_mappings}
- Syllabus: {id, board_id, class_id, subject_id, chapters}
- Chapter: {id, syllabus_id, name, order, concepts}
- Concept: {id, chapter_id, title, brief_description}
- ConceptContent: {concept_id, explanation, examples[], real_life_uses[], worksheets[], revision_card}
- WorksheetQuestion: {id, concept_id, text, difficulty, type, expected_time, answer_hint}
- Workbook: {id, board_id, class_id, subject_id, difficulty_level, chapters[], questions[]}

## 11. UI/UX Requirements

- Simple "wizard" flow for initial selection (board → class → subject → chapter)
- Concept page layout:
    - Top: concept name and brief description
    - Sections (collapsible):
        - "Explain like I'm 12" (main explanation)
        - "Worked example"
        - "Where do we see this in real life?"
        - "Practice questions (10+)"
        - "Quick revision & tricks"
- Workbook view:
    - Tabs for Basic, Medium, Expert
    - Ability to filter by chapter and concept, and mark questions as completed

## 12. Export & Download Requirements

- **PDF Export:**
    - Button to download the complete course/chapter/concept as a PDF
    - Backend API to generate and stream PDF
- **Functional Spec Download:**
    - Export this spec as `FunctionalSpec.md` for engineering handover

## 13. Security & Code Best Practices

### Cursor Rules for Engineering

- Enforce type-checking and ESLint/Black/Flake8 in CI (JS/Python)
- Never expose API keys/secrets in client, always via secure backend ENV or secret vaults
- Rate-limit user-to-backend requests and validate all user-provided input
- Use HTTPS/TLS everywhere
- Sanitize PDF export (protect user data, avoid code/script injection in rendered PDFs)
- Lock down Docker/K8s ports, run containers with non-root user

### General Coding Practices

- Use stateless React function components, always handle error states in UI
- Clearly type all agent input/output contracts
- Validate every external content fetch—never blindly trust syllabus/question sources
- Log all critical steps in orchestrator and agents for auditability
- Containerize all services, pin dependency versions (no unpinned latest)
- Separate dev/prod dependency trees, bake in minimal prod images
- All endpoints must have authentication/authorization layers (JWT/OAuth etc. as applicable)

## 14. Extensibility and Future Enhancements

- Add more boards (state boards, IB) by extending SyllabusAgent's retrieval and mapping logic
- Plug in assessment analytics: track performance on worksheets and recommend personalized question sets via an additional "AdaptiveAgent"
- Integrate teacher tools to edit, approve, or override generated content before publishing to students

