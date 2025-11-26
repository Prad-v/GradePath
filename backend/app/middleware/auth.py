"""
Authentication middleware placeholder.
In production, implement JWT token validation here.
"""
from fastapi import Request, HTTPException
from typing import Optional
import logging

logger = logging.getLogger(__name__)


async def verify_token(request: Request) -> Optional[str]:
    """
    Verify JWT token from request headers.
    Returns user ID if token is valid, None otherwise.
    """
    # Placeholder implementation
    # In production, extract and validate JWT token
    auth_header = request.headers.get("Authorization")
    
    if not auth_header:
        return None
    
    # TODO: Implement JWT validation
    # token = auth_header.replace("Bearer ", "")
    # Validate token and return user_id
    
    return None


async def optional_auth_middleware(request: Request, call_next):
    """
    Optional authentication middleware.
    Allows requests without auth for now, but logs them.
    """
    user_id = await verify_token(request)
    if user_id:
        request.state.user_id = user_id
    else:
        request.state.user_id = None
        # Log unauthenticated requests in production
        logger.debug(f"Unauthenticated request to {request.url.path}")
    
    response = await call_next(request)
    return response

