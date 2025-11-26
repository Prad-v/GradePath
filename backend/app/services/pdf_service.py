from app.models.pdf import PDFExportRequest
from app.agents.orchestrator import EducationOrchestrator
from weasyprint import HTML, CSS
from io import BytesIO
import logging

logger = logging.getLogger(__name__)


class PDFService:
    """Service for generating PDF documents from educational content."""

    async def generate_pdf(self, request: PDFExportRequest) -> bytes:
        """
        Generate PDF for the requested scope (course/chapter/concept).
        """
        try:
            orchestrator = EducationOrchestrator()

            # Get content based on scope
            if request.scope == "course":
                content_html = await self._generate_course_html(request, orchestrator)
            elif request.scope == "chapter":
                content_html = await self._generate_chapter_html(request, orchestrator)
            else:  # concept
                content_html = await self._generate_concept_html(request, orchestrator)

            # Convert HTML to PDF
            pdf_bytes = self._html_to_pdf(content_html)

            return pdf_bytes
        except Exception as e:
            logger.error(f"Error generating PDF: {str(e)}")
            raise

    async def _generate_course_html(
        self, request: PDFExportRequest, orchestrator: EducationOrchestrator
    ) -> str:
        """Generate HTML for entire course."""
        from app.models.syllabus import SyllabusRequest

        syllabus_request = SyllabusRequest(
            board=request.board,
            grade=request.grade,
            subject=request.subject,
        )
        syllabus = await orchestrator.get_syllabus(syllabus_request)

        html = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; padding: 20px; }}
                h1 {{ color: #333; }}
                h2 {{ color: #667eea; margin-top: 30px; }}
                .chapter {{ margin-bottom: 30px; }}
                .concept {{ margin-left: 20px; margin-bottom: 10px; }}
            </style>
        </head>
        <body>
            <h1>{syllabus.board} - Grade {syllabus.grade} - {syllabus.subject}</h1>
        """

        for chapter in syllabus.chapters:
            html += f"""
            <div class="chapter">
                <h2>Chapter {chapter.order}: {chapter.name}</h2>
            """
            for concept in chapter.concepts:
                html += f"""
                <div class="concept">
                    <h3>{concept.title}</h3>
                    <p>{concept.brief_description}</p>
                </div>
                """
            html += "</div>"

        html += """
        </body>
        </html>
        """
        return html

    async def _generate_chapter_html(
        self, request: PDFExportRequest, orchestrator: EducationOrchestrator
    ) -> str:
        """Generate HTML for a specific chapter."""
        # Implementation would fetch chapter content
        html = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; padding: 20px; }}
                h1 {{ color: #333; }}
            </style>
        </head>
        <body>
            <h1>Chapter Content</h1>
            <p>Chapter ID: {request.chapter_id}</p>
        </body>
        </html>
        """
        return html

    async def _generate_concept_html(
        self, request: PDFExportRequest, orchestrator: EducationOrchestrator
    ) -> str:
        """Generate HTML for a specific concept."""
        from app.models.content import ConceptContentRequest

        content_request = ConceptContentRequest(
            board=request.board,
            grade=request.grade,
            subject=request.subject,
            chapter_id=request.chapter_id or "",
            concept_id=request.concept_id or "",
        )
        content = await orchestrator.get_concept_content(content_request)

        html = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; padding: 20px; line-height: 1.6; }}
                h1 {{ color: #333; }}
                h2 {{ color: #667eea; margin-top: 30px; }}
                .section {{ margin-bottom: 30px; }}
                .example {{ background: #f8f9fa; padding: 15px; margin: 10px 0; }}
            </style>
        </head>
        <body>
            <h1>Concept Content</h1>
            <div class="section">
                <h2>Explanation</h2>
                <p>{content.explanation}</p>
            </div>
        """

        if content.examples:
            html += '<div class="section"><h2>Examples</h2>'
            for idx, example in enumerate(content.examples, 1):
                html += f"""
                <div class="example">
                    <h3>Example {idx}</h3>
                    <p><strong>Problem:</strong> {example.problem}</p>
                    <p><strong>Solution:</strong></p>
                    <ol>
                """
                for step in example.solution:
                    html += f"<li>{step}</li>"
                html += "</ol>"
                if example.explanation:
                    html += f"<p><strong>Explanation:</strong> {example.explanation}</p>"
                html += "</div>"
            html += "</div>"

        if content.real_life_uses:
            html += '<div class="section"><h2>Real-Life Applications</h2><ul>'
            for use in content.real_life_uses:
                html += f"<li>{use}</li>"
            html += "</ul></div>"

        html += """
        </body>
        </html>
        """
        return html

    def _html_to_pdf(self, html_content: str) -> bytes:
        """Convert HTML string to PDF bytes."""
        try:
            html = HTML(string=html_content)
            pdf_bytes = html.write_pdf()
            return pdf_bytes
        except Exception as e:
            logger.error(f"Error converting HTML to PDF: {str(e)}")
            raise

