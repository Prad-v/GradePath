import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.agents.orchestrator import EducationOrchestrator
from app.models.question_papers import (
    QuestionPaper,
    QuestionPaperRequest,
    QuestionPaperResponse,
)


@pytest.fixture
def client():
    return TestClient(app)


def test_question_papers_endpoint(monkeypatch, client):
    async def mock_get_question_papers(self, request: QuestionPaperRequest):
        return QuestionPaperResponse(
            board=request.board,
            grade=request.grade,
            subject=request.subject,
            papers=[
                QuestionPaper(
                    year=2024,
                    title="Sample Paper 2024",
                    download_url="https://example.com/paper-2024.pdf",
                    source="example.com",
                    snippet="Sample question paper for testing.",
                )
            ],
        )

    monkeypatch.setattr(
        EducationOrchestrator,
        "get_question_papers",
        mock_get_question_papers,
    )

    response = client.get(
        "/api/question-papers",
        params={"board": "CBSE", "grade": 8, "subject": "Physics"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["board"] == "CBSE"
    assert len(payload["papers"]) == 1
    assert payload["papers"][0]["download_url"].startswith("https://example.com")

