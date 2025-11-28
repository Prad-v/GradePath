# GradePath API Documentation

## Base URL

- Local: `http://localhost:8000/api`
- Production: `https://gradepath.example.com/api`

## Technology Stack

The API uses Google ADK (Agent Development Kit) for multi-agent orchestration, with OpenAI models (GPT-4, GPT-3.5-turbo) as the LLM provider via LiteLLM wrapper. All agents are implemented as ADK LlmAgent instances.

## Caching

Syllabus data is cached automatically:
- Cache TTL: 7 days (configurable via `CACHE_TTL_DAYS`)
- Cache storage: File-based with in-memory fallback
- Cache key format: `{board}_{grade}_{subject}`
- Uploaded syllabi take precedence over cached data

## Authentication

Currently, endpoints are publicly accessible. In production, JWT authentication will be required.

## Endpoints

### 1. Get Syllabus

**GET** `/syllabus`

Retrieve syllabus for given board, grade, and subject.

**Query Parameters:**
- `board` (string, required): Board name (CBSE, ICSE, IGCSE, Other)
- `grade` (integer, required): Grade level (1-12)
- `subject` (string, required): Subject name
- `chapter_filter` (string, optional): Optional chapter filter

**Response:**
```json
{
  "board": "CBSE",
  "grade": 8,
  "subject": "Physics",
  "chapters": [
    {
      "id": "ch1",
      "name": "Force and Pressure",
      "order": 1,
      "concepts": [
        {
          "id": "c1",
          "title": "What is Force?",
          "brief_description": "Understanding force as a push or pull"
        }
      ]
    }
  ]
}
```

**Behavior:**
- First checks cache for previously fetched syllabus
- If cached, returns immediately
- If not cached, checks for uploaded syllabus files
- If uploaded syllabus exists, uses that
- Otherwise, uses web search + ADK agent to generate syllabus
- Results are cached for future requests

### 1.1. Upload Syllabus

**POST** `/syllabus/upload`

Upload a syllabus file for a specific board, grade, and subject. Supported formats: JSON, PDF, TXT.

**Form Data:**
- `file` (file, required): Syllabus file (JSON, PDF, or TXT)
- `board` (string, required): Board name (CBSE, ICSE, IGCSE, Other)
- `grade` (integer, required): Grade level (1-12)
- `subject` (string, required): Subject name
- `user_id` (string, optional): Optional user ID

**Response:**
```json
{
  "message": "Syllabus uploaded successfully",
  "file_id": "cbse_8_physics",
  "board": "CBSE",
  "grade": 8,
  "subject": "Physics"
}
```

**Error Responses:**
- `400`: Unsupported file type or file size exceeds 10MB
- `500`: Server error during upload

### 1.2. List Uploaded Syllabi

**GET** `/syllabus/uploaded`

List all uploaded syllabus files.

**Response:**
```json
{
  "syllabi": [
    {
      "board": "CBSE",
      "grade": 8,
      "subject": "Physics",
      "filename": "syllabus.json",
      "uploaded_at": "2024-01-15T10:30:00"
    }
  ],
  "count": 1
}
```

### 1.3. Delete Uploaded Syllabus

**DELETE** `/syllabus/uploaded`

Delete an uploaded syllabus file.

**Query Parameters:**
- `board` (string, required): Board name
- `grade` (integer, required): Grade level
- `subject` (string, required): Subject name

**Response:**
```json
{
  "message": "Syllabus deleted successfully"
}
```

### 2. Get Concept Content

**GET** `/content`

Retrieve detailed content for a specific concept.

**Query Parameters:**
- `board` (string, required)
- `grade` (integer, required)
- `subject` (string, required)
- `chapter_id` (string, required)
- `concept_id` (string, required)

**Response:**
```json
{
  "concept_id": "c1",
  "explanation": "Detailed explanation...",
  "examples": [
    {
      "problem": "Example problem",
      "solution": ["Step 1", "Step 2"],
      "explanation": "Why this works"
    }
  ],
  "real_life_uses": ["Application 1", "Application 2"],
  "worksheets": [
    {
      "id": "w1",
      "text": "Question text",
      "difficulty": "basic",
      "type": "MCQ",
      "expected_time": 5
    }
  ],
  "estimated_time": 30
}
```

### 3. Get Revision Card

**GET** `/revision`

Retrieve revision tips and tricks for a concept.

**Query Parameters:**
- `board` (string, required)
- `grade` (integer, required)
- `subject` (string, required)
- `concept_id` (string, required)

**Response:**
```json
{
  "concept_id": "c1",
  "key_ideas": ["Idea 1", "Idea 2"],
  "fast_methods": ["Method 1", "Method 2"],
  "common_mistakes": ["Mistake 1", "Mistake 2"]
}
```

### 4. Get Workbook

**GET** `/workbook`

Retrieve workbook with practice questions.

**Query Parameters:**
- `board` (string, required)
- `grade` (integer, required)
- `subject` (string, required)
- `difficulty` (string, required): basic, medium, or expert
- `chapter_id` (string, optional)

**Response:**
```json
{
  "id": "wb1",
  "board": "CBSE",
  "grade": 8,
  "subject": "Physics",
  "difficulty_level": "basic",
  "chapters": ["ch1", "ch2"],
  "questions": [
    {
      "id": "q1",
      "concept_id": "c1",
      "chapter_id": "ch1",
      "text": "Question text",
      "difficulty": "basic",
      "expected_time": 10
    }
  ]
}
```

### 5. Get Previous Question Papers

**GET** `/question-papers`

Retrieve curated links for the last five years of previous-question papers using the QuestionPaperAgent (web search powered).

**Query Parameters:**
- `board` (string, required)
- `grade` (integer, required)
- `subject` (string, required)

**Response:**
```json
{
  "board": "CBSE",
  "grade": 8,
  "subject": "Physics",
  "papers": [
    {
      "year": 2024,
      "title": "CBSE Grade 8 Physics Question Paper 2024",
      "download_url": "https://example.com/cbse-2024-physics.pdf",
      "source": "example.com",
      "snippet": "Official paper released by CBSE."
    }
  ]
}
```

**Behavior:**
- Performs Browserbase MCP-powered searches per year (respecting user priority links and ICSE defaults) to find authoritative downloads.
- Returns up to five entries (current year and four prior years).
- When a direct link is not found, provides a curated Google search link so users can navigate manually.

### 6. Export PDF

**GET** `/pdf-export`

Export course/chapter/concept as PDF.

**Query Parameters:**
- `board` (string, required)
- `grade` (integer, required)
- `subject` (string, required)
- `scope` (string, required): course, chapter, or concept
- `chapter_id` (string, required for chapter/concept scope)
- `concept_id` (string, required for concept scope)

**Response:** PDF file download

### 7. Get Job Status

**GET** `/jobs/{job_id}`

Get the status of a background job.

**Response:**
```json
{
  "job_id": "uuid",
  "status": "processing",
  "progress": 50,
  "message": "Generating content..."
}
```

## Error Responses

All endpoints may return the following error responses:

- **400 Bad Request**: Invalid input parameters
- **404 Not Found**: Resource not found
- **429 Too Many Requests**: Rate limit exceeded
- **500 Internal Server Error**: Server error

Error response format:
```json
{
  "detail": "Error message"
}
```

## Rate Limiting

- Default: 60 requests per minute per IP
- Configurable via `RATE_LIMIT_PER_MINUTE` environment variable

## Interactive API Documentation

When the backend is running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

