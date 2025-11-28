# GradePath Architecture Documentation

## System Architecture

```mermaid
graph TD
    UI[React Frontend] --> API[Python FastAPI Backend]
    API --> Orchestrator[Google ADK Agent Orchestrator]
    Orchestrator --> SyllabusAgent[ADK Agent with OpenAI]
    Orchestrator --> ContentAgent[ADK Agent with OpenAI]
    Orchestrator --> RevisionAgent[ADK Agent with OpenAI]
    Orchestrator --> WorkbookAgent[ADK Agent with OpenAI]
    Orchestrator --> QuestionPaperAgent[Question Paper Agent]
    SyllabusAgent --> Cache[Cache Service]
    SyllabusAgent --> Storage[Syllabus Storage]
    SyllabusAgent --> WebSearch[Web Search Tool]
    QuestionPaperAgent --> WebSearch
    SyllabusAgent --> LiteLLM[LiteLLM Wrapper]
    ContentAgent --> LiteLLM
    RevisionAgent --> LiteLLM
    WorkbookAgent --> LiteLLM
    LiteLLM --> OpenAI[OpenAI API GPT-4]
    WebSearch --> Browserbase[Browserbase MCP Server]
    API -- PDF Export --> PDF[PDF Service]
    API -.->|Download / Upload| User
    User -.->|Upload Syllabus| Storage
    subgraph DevOps Pipeline
      Dev[Docker Compose Local]
      Prod[Helm on K8s]
      Make[Makefile Build/Deploy]
    end
```

## User Journey Workflow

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

## Component Overview

### Frontend (React + TypeScript)
- **Location**: `frontend/`
- **Framework**: React 18 with TypeScript
- **Build Tool**: Vite
- **Routing**: React Router
- **State Management**: React Hooks
- **Styling**: CSS Modules

### Backend (Python FastAPI)
- **Location**: `backend/`
- **Framework**: FastAPI
- **API Documentation**: OpenAPI/Swagger
- **Validation**: Pydantic models
- **Rate Limiting**: SlowAPI
- **PDF Generation**: WeasyPrint

### Agents (Google ADK with OpenAI)
- **SyllabusAgent**: Fetches and normalizes syllabus data using ADK LlmAgent with OpenAI model
  - Checks cache first for performance
  - Checks for uploaded syllabus files
  - Uses web search tool to find syllabus information
  - Synthesizes results using OpenAI via ADK
- **ContentAgent**: Generates educational content using ADK LlmAgent with OpenAI model
- **RevisionAgent**: Creates revision tips and tricks using ADK LlmAgent with OpenAI model
- **WorkbookAgent**: Generates practice workbooks using ADK LlmAgent with OpenAI model
- **QuestionPaperAgent**: Uses Browserbase MCP web automation plus ADK orchestration to surface previous-year question paper download links
- **Model Provider**: OpenAI (GPT-4, GPT-3.5-turbo) via LiteLLM wrapper in ADK

### Services
- **Cache Service**: In-memory and file-based caching with TTL (7 days default)
- **Syllabus Storage**: Manages uploaded syllabus files (JSON, PDF, TXT)
- **Web Search Tool**: Browserbase MCP-based browsing with priority-link awareness for syllabus retrieval and question paper discovery

### Deployment
- **Local**: Docker Compose
- **Production**: Kubernetes with Helm charts
- **CI/CD**: Makefile automation

## Data Flow

1. User selects Board/Grade/Subject in frontend
2. Frontend calls `/api/syllabus` endpoint
3. Backend orchestrator validates input
4. SyllabusAgent checks cache first (if cached, returns immediately)
5. If not cached, checks for uploaded syllabus files
6. If no upload, SyllabusAgent uses web search tool to find syllabus information
7. SyllabusAgent (ADK agent) synthesizes results using OpenAI via LiteLLM
8. Result is cached for future requests
9. ContentAgent, RevisionAgent, WorkbookAgent (all ADK agents) generate content in parallel using OpenAI
10. Orchestrator aggregates results
11. Frontend displays course view
12. User can download PDF via `/api/pdf-export`
13. User can fetch previous-question papers via `/api/question-papers` which invokes the QuestionPaperAgent

## Syllabus Upload Flow

1. User uploads syllabus file (JSON/PDF/TXT) via `/api/syllabus/upload`
2. File is validated and stored in Syllabus Storage
3. Cache for that board/grade/subject is cleared
4. Future requests for that combination will use the uploaded file

## Security Features

- Rate limiting on all endpoints
- Input validation via Pydantic
- CORS configuration
- Non-root container users
- Environment variable secrets
- HTTPS/TLS in production

## Scalability

- Horizontal pod autoscaling in Kubernetes
- Stateless API design
- Caching layer for syllabus/content (7-day TTL, file + memory)
- Async processing for long-running tasks
- Web search integration for dynamic syllabus retrieval
- File upload support for custom syllabi

