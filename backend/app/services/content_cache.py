"""
Database-backed content caching service.
Stores LLM-generated content in database for fast retrieval.
Supports force refresh and content diff comparison.
"""
import logging
import json
import hashlib
from typing import Optional, Any, Dict
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.models.db_models import CachedContent, AgentType
from app.database import get_db

logger = logging.getLogger(__name__)


class ContentCache:
    """
    Service for caching LLM-generated content in database.
    """

    def _generate_content_hash(self, content: Any) -> str:
        """
        Generate SHA256 hash of content for quick comparison.
        
        Args:
            content: Content to hash (dict, Pydantic model, or JSON string)
            
        Returns:
            SHA256 hash as hex string
        """
        if isinstance(content, str):
            content_str = content
        elif hasattr(content, 'model_dump'):
            content_str = json.dumps(content.model_dump(), sort_keys=True)
        elif hasattr(content, 'dict'):
            content_str = json.dumps(content.dict(), sort_keys=True)
        elif isinstance(content, dict):
            content_str = json.dumps(content, sort_keys=True)
        else:
            content_str = json.dumps(str(content), sort_keys=True)
        
        return hashlib.sha256(content_str.encode()).hexdigest()

    def _serialize_content(self, content: Any) -> str:
        """
        Serialize content to JSON string for storage.
        
        Args:
            content: Content to serialize
            
        Returns:
            JSON string
        """
        if isinstance(content, str):
            return content
        elif hasattr(content, 'model_dump'):
            return json.dumps(content.model_dump(), default=str)
        elif hasattr(content, 'dict'):
            return json.dumps(content.dict(), default=str)
        elif isinstance(content, dict):
            return json.dumps(content, default=str)
        else:
            return json.dumps(str(content), default=str)

    def _deserialize_content(self, content_json: str) -> Dict[str, Any]:
        """
        Deserialize JSON string to dictionary.
        
        Args:
            content_json: JSON string
            
        Returns:
            Dictionary
        """
        return json.loads(content_json)

    def get_cached_content(
        self,
        db: Session,
        agent_type: AgentType,
        board: str,
        grade: int,
        subject: str,
        chapter_id: Optional[str] = None,
        concept_id: Optional[str] = None,
        force_llm: bool = False,
    ) -> Optional[Dict[str, Any]]:
        """
        Get cached content from database.
        
        Args:
            db: Database session
            agent_type: Type of agent
            board: Curriculum board
            grade: Grade level
            subject: Subject name
            chapter_id: Optional chapter ID
            concept_id: Optional concept ID
            force_llm: If True, ignore cache and return None
            
        Returns:
            Cached content as dictionary, or None if not found/force_llm=True
        """
        if force_llm:
            logger.debug(f"Force LLM requested, skipping cache for {agent_type}")
            return None

        try:
            # Build query filters
            filters = [
                CachedContent.agent_type == agent_type,
                CachedContent.board == board,
                CachedContent.grade == grade,
                CachedContent.subject == subject,
            ]

            if chapter_id:
                filters.append(CachedContent.chapter_id == chapter_id)
            else:
                filters.append(CachedContent.chapter_id.is_(None))

            if concept_id:
                filters.append(CachedContent.concept_id == concept_id)
            else:
                filters.append(CachedContent.concept_id.is_(None))

            # Query database
            cached = db.query(CachedContent).filter(and_(*filters)).first()

            if cached:
                if cached.force_refresh_flag:
                    logger.debug(f"Force refresh flag set, skipping cache for {agent_type}")
                    return None

                logger.info(f"Cache hit for {agent_type} - {board} Grade {grade} {subject}")
                return self._deserialize_content(cached.content_json)
            else:
                logger.debug(f"Cache miss for {agent_type} - {board} Grade {grade} {subject}")
                return None

        except Exception as e:
            logger.error(f"Error retrieving cached content: {str(e)}")
            return None

    def save_cached_content(
        self,
        db: Session,
        agent_type: AgentType,
        content: Any,
        board: str,
        grade: int,
        subject: str,
        chapter_id: Optional[str] = None,
        concept_id: Optional[str] = None,
    ) -> bool:
        """
        Save content to database cache.
        
        Args:
            db: Database session
            agent_type: Type of agent
            content: Content to cache
            board: Curriculum board
            grade: Grade level
            subject: Subject name
            chapter_id: Optional chapter ID
            concept_id: Optional concept ID
            
        Returns:
            True if saved successfully, False otherwise
        """
        try:
            content_json = self._serialize_content(content)
            content_hash = self._generate_content_hash(content)

            # Build query filters
            filters = [
                CachedContent.agent_type == agent_type,
                CachedContent.board == board,
                CachedContent.grade == grade,
                CachedContent.subject == subject,
            ]

            if chapter_id:
                filters.append(CachedContent.chapter_id == chapter_id)
            else:
                filters.append(CachedContent.chapter_id.is_(None))

            if concept_id:
                filters.append(CachedContent.concept_id == concept_id)
            else:
                filters.append(CachedContent.concept_id.is_(None))

            # Check if entry exists
            existing = db.query(CachedContent).filter(and_(*filters)).first()

            if existing:
                # Update existing entry
                existing.content_json = content_json
                existing.content_hash = content_hash
                existing.force_refresh_flag = False
                existing.updated_at = datetime.utcnow()
                logger.info(f"Updated cached content for {agent_type} - {board} Grade {grade} {subject}")
            else:
                # Create new entry
                new_cache = CachedContent(
                    agent_type=agent_type,
                    board=board,
                    grade=grade,
                    subject=subject,
                    chapter_id=chapter_id,
                    concept_id=concept_id,
                    content_json=content_json,
                    content_hash=content_hash,
                    force_refresh_flag=False,
                )
                db.add(new_cache)
                logger.info(f"Created cached content for {agent_type} - {board} Grade {grade} {subject}")

            db.commit()
            return True

        except Exception as e:
            db.rollback()
            logger.error(f"Error saving cached content: {str(e)}")
            return False

    def compare_and_update(
        self,
        db: Session,
        agent_type: AgentType,
        old_content: Dict[str, Any],
        new_content: Dict[str, Any],
        board: str,
        grade: int,
        subject: str,
        chapter_id: Optional[str] = None,
        concept_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Compare old and new content and return diff summary.
        Updates database with new content if different.
        
        Args:
            db: Database session
            agent_type: Type of agent
            old_content: Existing cached content
            new_content: New content from LLM
            board: Curriculum board
            grade: Grade level
            subject: Subject name
            chapter_id: Optional chapter ID
            concept_id: Optional concept ID
            
        Returns:
            Dictionary with 'has_changes', 'diff_summary', 'updated'
        """
        old_hash = self._generate_content_hash(old_content)
        new_hash = self._generate_content_hash(new_content)

        result = {
            "has_changes": old_hash != new_hash,
            "diff_summary": {},
            "updated": False,
        }

        if result["has_changes"]:
            # Generate diff summary (simplified - just list changed keys)
            if isinstance(old_content, dict) and isinstance(new_content, dict):
                old_keys = set(old_content.keys())
                new_keys = set(new_content.keys())
                added = new_keys - old_keys
                removed = old_keys - new_keys
                changed = [
                    key for key in old_keys & new_keys
                    if old_content[key] != new_content[key]
                ]

                result["diff_summary"] = {
                    "added_fields": list(added),
                    "removed_fields": list(removed),
                    "changed_fields": changed,
                }

            # Update database with new content
            result["updated"] = self.save_cached_content(
                db, agent_type, new_content, board, grade, subject, chapter_id, concept_id
            )

            logger.info(f"Content changed for {agent_type} - {board} Grade {grade} {subject}")
        else:
            logger.debug(f"No changes detected for {agent_type} - {board} Grade {grade} {subject}")

        return result

    def force_llm_refresh(
        self,
        db: Session,
        agent_type: AgentType,
        board: str,
        grade: int,
        subject: str,
        chapter_id: Optional[str] = None,
        concept_id: Optional[str] = None,
    ) -> bool:
        """
        Set force refresh flag to bypass cache on next request.
        
        Args:
            db: Database session
            agent_type: Type of agent
            board: Curriculum board
            grade: Grade level
            subject: Subject name
            chapter_id: Optional chapter ID
            concept_id: Optional concept ID
            
        Returns:
            True if flag set successfully
        """
        try:
            # Build query filters
            filters = [
                CachedContent.agent_type == agent_type,
                CachedContent.board == board,
                CachedContent.grade == grade,
                CachedContent.subject == subject,
            ]

            if chapter_id:
                filters.append(CachedContent.chapter_id == chapter_id)
            else:
                filters.append(CachedContent.chapter_id.is_(None))

            if concept_id:
                filters.append(CachedContent.concept_id == concept_id)
            else:
                filters.append(CachedContent.concept_id.is_(None))

            cached = db.query(CachedContent).filter(and_(*filters)).first()
            if cached:
                cached.force_refresh_flag = True
                db.commit()
                logger.info(f"Set force refresh flag for {agent_type} - {board} Grade {grade} {subject}")
                return True
            else:
                logger.debug(f"No cached content to force refresh for {agent_type}")
                return False

        except Exception as e:
            db.rollback()
            logger.error(f"Error setting force refresh flag: {str(e)}")
            return False


# Global instance
content_cache = ContentCache()

