"""FastAPI endpoints for LinkedIn search"""

import logging
import os
from contextlib import asynccontextmanager
from typing import Optional, List, Dict

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from src.linkedin_search import (
    LinkedInFinder,
    SerperAPIError,
    SerperAuthenticationError,
    SerperRateLimitError,
)

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

SERPER_API_KEY = os.getenv('SERPER_API_KEY')
API_HOST = os.getenv('API_HOST', '0.0.0.0')
API_PORT = int(os.getenv('API_PORT', '8000'))
CORS_ORIGINS = os.getenv('CORS_ORIGINS', '*').split(',')


def validate_environment() -> None:
    """Validate required environment variables"""
    if not SERPER_API_KEY:
        logger.error("SERPER_API_KEY not found in environment")
        raise ValueError("SERPER_API_KEY not found in environment variables")
    logger.info("Environment validation passed")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler for startup/shutdown events"""
    validate_environment()
    logger.info("LinkedIn Search API started successfully")
    yield
    logger.info("LinkedIn Search API shutting down")


app = FastAPI(
    title="LinkedIn Search API",
    version="1.0.0",
    description="Search LinkedIn profiles by name and company",
    lifespan=lifespan
)

cors_origins = ["*"] if CORS_ORIGINS == ['*'] else [o.strip() for o in CORS_ORIGINS]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_linkedin_finder() -> LinkedInFinder:
    """Dependency injection for LinkedInFinder"""
    return LinkedInFinder(SERPER_API_KEY)


class LinkedInSearchRequest(BaseModel):
    """Request model for LinkedIn search"""
    name: str = Field(..., description="Person name", json_schema_extra={"example": "John Doe"})
    company: str = Field(..., description="Company name", json_schema_extra={"example": "Example Corp"})
    job_title: Optional[str] = Field(None, description="Job title (optional)")


class LinkedInSearchResponse(BaseModel):
    """Response model for LinkedIn search"""
    name: str
    company: str
    job_title: Optional[str]
    linkedin_profiles: List[Dict]
    perfect_matches: List[Dict]
    partial_matches: List[Dict]
    no_matches: List[Dict]
    total_found: int


class ErrorResponse(BaseModel):
    """Error response model"""
    detail: str
    error_type: str
    status_code: int


@app.get("/")
async def root():
    """API root endpoint"""
    return {
        "message": "LinkedIn Search API",
        "version": "1.0.0",
        "status": "operational",
        "endpoints": {
            "linkedin_search": "/search/linkedin",
            "health": "/health",
            "docs": "/docs"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring"""
    try:
        if not SERPER_API_KEY:
            return {
                "status": "unhealthy",
                "reason": "SERPER_API_KEY not configured"
            }
        
        return {
            "status": "healthy",
            "service": "LinkedIn Search API",
            "version": "1.0.0"
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "reason": str(e)
        }


@app.post("/search/linkedin", response_model=LinkedInSearchResponse)
async def search_linkedin(
    request: LinkedInSearchRequest,
    finder: LinkedInFinder = Depends(get_linkedin_finder)
):
    """
    Search for LinkedIn profile by name and company
    
    Args:
        request: LinkedIn search request with name and company
        finder: LinkedInFinder instance (injected)
    
    Returns:
        LinkedIn search results with matches categorization
    """
    try:
        logger.info(f"LinkedIn search request: name={request.name}, company={request.company}")
        
        result = finder.search_person(
            account_name=request.company,
            representative=request.name,
            job_title=request.job_title
        )
        
        logger.info(f"LinkedIn search completed: found {result['total_profiles_found']} profiles")
        
        return LinkedInSearchResponse(
            name=result['representative'],
            company=result['account_name'],
            job_title=result['job_title'],
            linkedin_profiles=result['linkedin_profiles'],
            perfect_matches=result['analysis']['perfect_matches'],
            partial_matches=result['analysis']['partial_matches'],
            no_matches=result['analysis']['no_matches'],
            total_found=result['total_profiles_found']
        )
    except ValueError as e:
        logger.error(f"Validation error in LinkedIn search: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except SerperAuthenticationError as e:
        logger.error(f"Serper API authentication error: {e}")
        raise HTTPException(
            status_code=503,
            detail={
                "error": "api_key_invalid",
                "message": str(e),
                "action": "Check or renew your SERPER_API_KEY at https://serper.dev/"
            }
        )
    except SerperRateLimitError as e:
        logger.error(f"Serper API rate limit error: {e}")
        raise HTTPException(
            status_code=429,
            detail={
                "error": "rate_limit_exceeded",
                "message": str(e),
                "action": "Wait or upgrade your plan at https://serper.dev/dashboard"
            }
        )
    except SerperAPIError as e:
        logger.error(f"Serper API error: {e}")
        raise HTTPException(status_code=502, detail=f"External API error: {str(e)}")
    except Exception as e:
        logger.error(f"Error in LinkedIn search: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    logger.info(f"Starting LinkedIn Search API server on {API_HOST}:{API_PORT}")
    uvicorn.run(app, host=API_HOST, port=API_PORT, log_level="info")

