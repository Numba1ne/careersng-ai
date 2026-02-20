"""
Health check endpoint
"""
import logging
import os
from fastapi import APIRouter
from api.models import HealthResponse
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from rag.retriever import create_retriever

logger = logging.getLogger(__name__)

router = APIRouter()
retriever = create_retriever()


@router.get("/health", response_model=HealthResponse)
async def health():
    """
    Health check endpoint
    """
    try:
        chunks_count = retriever.collection.count()
        model = os.getenv('LLM_PROVIDER', 'anthropic')
        
        return HealthResponse(
            status="ok",
            chunks_indexed=chunks_count,
            model=model
        )
    except Exception as e:
        logger.error(f"Error in health check: {e}")
        return HealthResponse(
            status="error",
            chunks_indexed=0,
            model="unknown"
        )


@router.get("/categories")
async def categories():
    """
    Get list of available categories
    """
    try:
        categories_list = retriever.get_categories()
        return {"categories": categories_list}
    except Exception as e:
        logger.error(f"Error getting categories: {e}")
        return {"categories": []}
