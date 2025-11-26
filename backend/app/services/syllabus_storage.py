"""
Syllabus Storage Service
Handles uploaded syllabus files and manages their storage and retrieval.
"""
import logging
import json
import os
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime
import aiofiles

from app.models.syllabus import SyllabusResponse, Chapter, Concept
from app.config import settings

logger = logging.getLogger(__name__)


class SyllabusStorage:
    """
    Service for managing uploaded syllabus files.
    Supports JSON, PDF, and TXT file formats.
    """

    def __init__(self, upload_dir: str = "backend/app/storage/uploads"):
        """
        Initialize syllabus storage.
        
        Args:
            upload_dir: Directory to store uploaded files
        """
        self.upload_dir = Path(upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.metadata_file = self.upload_dir / "metadata.json"
        self._load_metadata()

    def _load_metadata(self) -> None:
        """Load metadata from file."""
        if self.metadata_file.exists():
            try:
                with open(self.metadata_file, "r") as f:
                    self.metadata = json.load(f)
            except Exception as e:
                logger.warning(f"Error loading metadata: {str(e)}")
                self.metadata = {}
        else:
            self.metadata = {}

    def _save_metadata(self) -> None:
        """Save metadata to file."""
        try:
            with open(self.metadata_file, "w") as f:
                json.dump(self.metadata, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving metadata: {str(e)}")

    def _generate_file_id(self, board: str, grade: int, subject: str) -> str:
        """Generate unique file ID."""
        return f"{board}_{grade}_{subject}".lower().replace(" ", "_")

    async def save_uploaded_syllabus(
        self,
        file_content: bytes,
        filename: str,
        board: str,
        grade: int,
        subject: str,
        user_id: Optional[str] = None,
    ) -> str:
        """
        Save uploaded syllabus file.
        
        Args:
            file_content: File content as bytes
            filename: Original filename
            board: Curriculum board
            grade: Grade level
            subject: Subject name
            user_id: Optional user ID
        
        Returns:
            File ID of saved syllabus
        """
        file_id = self._generate_file_id(board, grade, subject)
        file_ext = Path(filename).suffix.lower()
        
        # Determine file type and save
        if file_ext == ".json":
            file_path = self.upload_dir / f"{file_id}.json"
            async with aiofiles.open(file_path, "wb") as f:
                await f.write(file_content)
        elif file_ext == ".pdf":
            file_path = self.upload_dir / f"{file_id}.pdf"
            async with aiofiles.open(file_path, "wb") as f:
                await f.write(file_content)
        elif file_ext in [".txt", ".text"]:
            file_path = self.upload_dir / f"{file_id}.txt"
            async with aiofiles.open(file_path, "wb") as f:
                await f.write(file_content)
        else:
            raise ValueError(f"Unsupported file type: {file_ext}")

        # Save metadata
        self.metadata[file_id] = {
            "board": board,
            "grade": grade,
            "subject": subject,
            "filename": filename,
            "file_path": str(file_path),
            "file_type": file_ext,
            "user_id": user_id,
            "uploaded_at": datetime.now().isoformat(),
        }
        self._save_metadata()

        logger.info(f"Saved uploaded syllabus: {file_id}")
        return file_id

    def get_uploaded_syllabus(
        self, board: str, grade: int, subject: str
    ) -> Optional[SyllabusResponse]:
        """
        Get uploaded syllabus and parse it to SyllabusResponse.
        
        Args:
            board: Curriculum board
            grade: Grade level
            subject: Subject name
        
        Returns:
            SyllabusResponse if found and parsed successfully, None otherwise
        """
        file_id = self._generate_file_id(board, grade, subject)
        
        if file_id not in self.metadata:
            return None

        file_info = self.metadata[file_id]
        file_path = Path(file_info["file_path"])

        if not file_path.exists():
            logger.warning(f"Uploaded file not found: {file_path}")
            return None

        try:
            if file_info["file_type"] == ".json":
                return self._parse_json_syllabus(file_path, board, grade, subject)
            elif file_info["file_type"] == ".pdf":
                return self._parse_pdf_syllabus(file_path, board, grade, subject)
            elif file_info["file_type"] in [".txt", ".text"]:
                return self._parse_txt_syllabus(file_path, board, grade, subject)
        except Exception as e:
            logger.error(f"Error parsing uploaded syllabus: {str(e)}")
            return None

        return None

    def _parse_json_syllabus(
        self, file_path: Path, board: str, grade: int, subject: str
    ) -> SyllabusResponse:
        """Parse JSON syllabus file."""
        with open(file_path, "r") as f:
            data = json.load(f)

        # Validate and parse
        chapters = []
        for ch_data in data.get("chapters", []):
            concepts = [
                Concept(
                    id=concept.get("id", ""),
                    title=concept.get("title", ""),
                    brief_description=concept.get("brief_description", ""),
                )
                for concept in ch_data.get("concepts", [])
            ]
            chapters.append(
                Chapter(
                    id=ch_data.get("id", ""),
                    name=ch_data.get("name", ""),
                    order=ch_data.get("order", 0),
                    concepts=concepts,
                )
            )

        return SyllabusResponse(
            board=board,
            grade=grade,
            subject=subject,
            chapters=chapters,
        )

    def _parse_pdf_syllabus(
        self, file_path: Path, board: str, grade: int, subject: str
    ) -> SyllabusResponse:
        """Parse PDF syllabus file."""
        try:
            import PyPDF2
            
            with open(file_path, "rb") as f:
                pdf_reader = PyPDF2.PdfReader(f)
                text = ""
                for page in pdf_reader.pages:
                    text += page.extract_text()
            
            # For now, return a basic structure
            # In production, use LLM to extract structured data from PDF text
            logger.warning("PDF parsing is basic. Consider using LLM to extract structured data.")
            return self._parse_text_to_syllabus(text, board, grade, subject)
        except ImportError:
            logger.error("PyPDF2 not available for PDF parsing")
            raise
        except Exception as e:
            logger.error(f"Error parsing PDF: {str(e)}")
            raise

    def _parse_txt_syllabus(
        self, file_path: Path, board: str, grade: int, subject: str
    ) -> SyllabusResponse:
        """Parse TXT syllabus file."""
        with open(file_path, "r", encoding="utf-8") as f:
            text = f.read()
        
        return self._parse_text_to_syllabus(text, board, grade, subject)

    def _parse_text_to_syllabus(
        self, text: str, board: str, grade: int, subject: str
    ) -> SyllabusResponse:
        """
        Parse text content to syllabus structure.
        This is a basic implementation. In production, use LLM to extract structured data.
        """
        # Basic parsing - split by lines and create simple structure
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        
        chapters = []
        current_chapter = None
        chapter_order = 1

        for line in lines:
            # Simple heuristic: lines starting with numbers or "Chapter" are chapter titles
            if any(line.lower().startswith(prefix) for prefix in ["chapter", "unit", "lesson"]) or (
                line[0].isdigit() if line else False
            ):
                if current_chapter:
                    chapters.append(current_chapter)
                
                current_chapter = Chapter(
                    id=f"ch{chapter_order}",
                    name=line,
                    order=chapter_order,
                    concepts=[],
                )
                chapter_order += 1
            elif current_chapter and line:
                # Add as concept
                concept = Concept(
                    id=f"c{len(current_chapter.concepts) + 1}",
                    title=line,
                    brief_description=line,
                )
                current_chapter.concepts.append(concept)

        if current_chapter:
            chapters.append(current_chapter)

        # If no chapters found, create a default one
        if not chapters:
            chapters = [
                Chapter(
                    id="ch1",
                    name="Syllabus Content",
                    order=1,
                    concepts=[
                        Concept(
                            id="c1",
                            title="Content from uploaded file",
                            brief_description=text[:200] if text else "No content",
                        )
                    ],
                )
            ]

        return SyllabusResponse(
            board=board,
            grade=grade,
            subject=subject,
            chapters=chapters,
        )

    def list_uploaded_syllabi(self) -> List[Dict[str, Any]]:
        """
        List all uploaded syllabi.
        
        Returns:
            List of metadata dictionaries
        """
        return list(self.metadata.values())

    def delete_uploaded_syllabus(self, board: str, grade: int, subject: str) -> bool:
        """
        Delete uploaded syllabus.
        
        Args:
            board: Curriculum board
            grade: Grade level
            subject: Subject name
        
        Returns:
            True if deleted successfully
        """
        file_id = self._generate_file_id(board, grade, subject)
        
        if file_id not in self.metadata:
            return False

        file_info = self.metadata[file_id]
        file_path = Path(file_info["file_path"])

        try:
            if file_path.exists():
                file_path.unlink()
            del self.metadata[file_id]
            self._save_metadata()
            logger.info(f"Deleted uploaded syllabus: {file_id}")
            return True
        except Exception as e:
            logger.error(f"Error deleting syllabus: {str(e)}")
            return False


# Global storage instance
syllabus_storage = SyllabusStorage()

