# GradePath - Multi-Agentic Educational Learning Platform

A comprehensive educational platform for grades 1-12 that provides syllabus-aligned learning material for CBSE, ICSE, and IGCSE boards, orchestrated by multi-agent workflow via Google ADK with OpenAI models.

## Features

- **Multi-Board Support**: CBSE, ICSE, IGCSE curriculum alignment
- **Grades 1-12**: Comprehensive coverage for all grade levels
- **Multi-Agent System**: Automated syllabus retrieval, content generation, revision tips, and workbook creation
- **Browserbase Web Discovery**: MCP-powered browser automation that prioritizes user-provided links plus ICSE defaults for research-heavy agents
- **PDF Export**: Download course materials as PDF
- **Responsive UI**: Modern React frontend with intuitive navigation
- **Secure & Scalable**: Production-ready with Docker and Kubernetes support

## Architecture

```mermaid
graph TD
    UI[React Frontend] --> API[Python FastAPI Backend]
    API --> Orchestrator[Google ADK Agent Orchestrator]
    Orchestrator --> SyllabusAgent[ADK Agent]
    Orchestrator --> ContentAgent[ADK Agent]
    Orchestrator --> RevisionAgent[ADK Agent]
    Orchestrator --> WorkbookAgent[ADK Agent]
    SyllabusAgent --> LiteLLM[LiteLLM Wrapper]
    ContentAgent --> LiteLLM
    RevisionAgent --> LiteLLM
    WorkbookAgent --> LiteLLM
    LiteLLM --> OpenAI[OpenAI API]
    API -- PDF Export --> PDF[PDF Service]
    API -.->|Download / Upload| User
    subgraph DevOps Pipeline
      Dev[Docker Compose Local]
      Prod[Helm on K8s]
      Make[Makefile Build/Deploy]
    end
```

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Make (optional, for convenience commands)
- OpenAI API key (for ADK LiteLLM wrapper)
- Google ADK package (installed via requirements.txt)
- Browserbase MCP URL + credentials (from Smithery hosted server or your self-hosted Browserbase MCP)

### Local Development

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd GradePath
   ```

2. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env and add the required secrets (OpenAI + Browserbase)
   ```
   
   Required keys:
   - `OPENAI_API_KEY`
   - `BROWSERBASE_MCP_URL` (e.g., Smithery hosted `/mcp` endpoint)
   - `BROWSERBASE_API_KEY` and `BROWSERBASE_PROJECT_ID` (if you self-host the MCP server)
   - `BROWSERBASE_MODEL_API_KEY` (only when overriding the default Gemini model)

3. **Start services with Docker Compose**
   ```bash
   make build-local
   make deploy-local
   ```
   
   Or manually:
   ```bash
   docker-compose up --build
   ```

4. **Access the application**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

### Browserbase MCP Integration

All agents that rely on live web discovery (syllabus, content enrichment, revision, workbook, and question paper research) now use the Browserbase MCP server instead of DuckDuckGo. You can either:

1. **Use a hosted MCP endpoint** – provision a URL via [Smithery](https://smithery.ai/server/@browserbasehq/mcp-browserbase) or MCP Market (`https://mcpmarket.com/server/browserbase`) and set `BROWSERBASE_MCP_URL` to the provided `/mcp` URL.
2. **Self-host** – run `npx @browserbasehq/mcp-server-browserbase` (or the Docker image) and expose it to the backend container. Supply `BROWSERBASE_API_KEY`, `BROWSERBASE_PROJECT_ID`, and (optionally) `BROWSERBASE_MODEL_API_KEY` through the `.env` file so Stagehand can authenticate with Browserbase and your preferred LLM provider.

The backend automatically negotiates the MCP Streamable HTTP protocol, opens sessions, and invokes the `browserbase_stagehand_agent` tool to gather structured JSON search results. User-provided priority links are injected into the agent prompt so they are always visited and parsed before any other source, followed by ICSE defaults (`cisceboard.org`, `selfstudys.com`) and the rest of the open web.

### Production Deployment

1. **Build production images**
   ```bash
   make build-prod
   ```

2. **Deploy with Helm**
   ```bash
   make deploy-prod
   ```

## Project Structure

```
GradePath/
├── frontend/          # React TypeScript frontend
├── backend/           # Python FastAPI backend
├── helm/              # Kubernetes Helm charts
├── docs/              # Documentation
├── docker-compose.yml # Local development setup
├── Makefile           # Build and deployment automation
└── README.md          # This file
```

## Development

### Frontend Development

```bash
cd frontend
npm install
npm run dev
```

### Backend Development

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## API Documentation

Once the backend is running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Security

- All API keys stored in environment variables
- Rate limiting enabled
- Input validation on all endpoints
- Containers run as non-root users
- HTTPS/TLS in production

## Contributing

1. Follow the coding standards (ESLint for frontend, Black/Flake8 for backend)
2. Write tests for new features
3. Update documentation as needed

## License

[Add your license here]

## Support

For issues and questions, please open an issue in the repository.

