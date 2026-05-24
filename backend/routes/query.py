import logging

from fastapi import APIRouter

from models import QueryRequest, QueryResponse
from services.query_service import execute_query

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["query"])


@router.post("/query", response_model=QueryResponse)
async def query_insights(request: QueryRequest):
    result = await execute_query(request.session_id, request.question)
    return result
