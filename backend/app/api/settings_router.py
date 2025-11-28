"""
Settings API endpoints for managing priority links and system configuration.
"""
import logging
from fastapi import APIRouter, HTTPException, Depends, Request
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import List
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.database import get_db
from app.models.settings import (
    PriorityLinkRequest,
    PriorityLinkResponse,
    PriorityLinksByAgent,
    AllPriorityLinksResponse,
)
from app.models.db_models import AgentPriorityLink, AgentType
from app.config import settings

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)
logger = logging.getLogger(__name__)


@router.get("/settings/priority-links", response_model=AllPriorityLinksResponse)
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def get_all_priority_links(
    request: Request,
    db: Session = Depends(get_db),
):
    """
    Get all priority links grouped by agent type.
    """
    try:
        # Query all links ordered by agent type and priority
        links = db.query(AgentPriorityLink).order_by(
            AgentPriorityLink.agent_type,
            AgentPriorityLink.priority_order,
        ).all()

        # Group by agent type
        links_by_agent: List[PriorityLinksByAgent] = []
        current_agent = None
        current_links: List[PriorityLinkResponse] = []

        for link in links:
            if current_agent is None or current_agent != link.agent_type:
                # Save previous group
                if current_agent is not None:
                    links_by_agent.append(
                        PriorityLinksByAgent(
                            agent_type=current_agent,
                            links=current_links,
                        )
                    )
                # Start new group
                current_agent = link.agent_type
                current_links = []

            current_links.append(
                PriorityLinkResponse(
                    id=link.id,
                    agent_type=link.agent_type,
                    board=link.board,
                    grade=link.grade,
                    subject=link.subject,
                    url=link.url,
                    priority_order=link.priority_order,
                    created_at=link.created_at,
                    updated_at=link.updated_at,
                )
            )

        # Add last group
        if current_agent is not None:
            links_by_agent.append(
                PriorityLinksByAgent(
                    agent_type=current_agent,
                    links=current_links,
                )
            )

        return AllPriorityLinksResponse(links_by_agent=links_by_agent)
    except Exception as e:
        logger.error(f"Error fetching priority links: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch priority links: {str(e)}")


@router.post("/settings/priority-links", response_model=PriorityLinkResponse)
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def create_priority_link(
    request: Request,
    link_data: PriorityLinkRequest,
    db: Session = Depends(get_db),
):
    """
    Create a new priority link for an agent.
    """
    try:
        # Validate URL format
        if not link_data.url.startswith(('http://', 'https://')):
            raise HTTPException(status_code=400, detail="URL must start with http:// or https://")

        # Create new link
        new_link = AgentPriorityLink(
            agent_type=link_data.agent_type,
            board=link_data.board,
            grade=link_data.grade,
            subject=link_data.subject,
            url=link_data.url,
            priority_order=link_data.priority_order,
        )
        db.add(new_link)
        db.commit()
        db.refresh(new_link)

        logger.info(f"Created priority link: {new_link.id} for {link_data.agent_type}")
        return PriorityLinkResponse(
            id=new_link.id,
            agent_type=new_link.agent_type,
            board=new_link.board,
            grade=new_link.grade,
            subject=new_link.subject,
            url=new_link.url,
            priority_order=new_link.priority_order,
            created_at=new_link.created_at,
            updated_at=new_link.updated_at,
        )
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating priority link: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to create priority link: {str(e)}")


@router.put("/settings/priority-links/{link_id}", response_model=PriorityLinkResponse)
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def update_priority_link(
    request: Request,
    link_id: int,
    link_data: PriorityLinkRequest,
    db: Session = Depends(get_db),
):
    """
    Update an existing priority link.
    """
    try:
        link = db.query(AgentPriorityLink).filter(AgentPriorityLink.id == link_id).first()
        if not link:
            raise HTTPException(status_code=404, detail="Priority link not found")

        # Validate URL format
        if not link_data.url.startswith(('http://', 'https://')):
            raise HTTPException(status_code=400, detail="URL must start with http:// or https://")

        # Update fields
        link.agent_type = link_data.agent_type
        link.board = link_data.board
        link.grade = link_data.grade
        link.subject = link_data.subject
        link.url = link_data.url
        link.priority_order = link_data.priority_order
        db.commit()
        db.refresh(link)

        logger.info(f"Updated priority link: {link_id}")
        return PriorityLinkResponse(
            id=link.id,
            agent_type=link.agent_type,
            board=link.board,
            grade=link.grade,
            subject=link.subject,
            url=link.url,
            priority_order=link.priority_order,
            created_at=link.created_at,
            updated_at=link.updated_at,
        )
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating priority link: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to update priority link: {str(e)}")


@router.delete("/settings/priority-links/{link_id}")
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def delete_priority_link(
    request: Request,
    link_id: int,
    db: Session = Depends(get_db),
):
    """
    Delete a priority link.
    """
    try:
        link = db.query(AgentPriorityLink).filter(AgentPriorityLink.id == link_id).first()
        if not link:
            raise HTTPException(status_code=404, detail="Priority link not found")

        db.delete(link)
        db.commit()

        logger.info(f"Deleted priority link: {link_id}")
        return {"message": "Priority link deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting priority link: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to delete priority link: {str(e)}")

