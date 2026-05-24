import logging
from typing import Optional

from fastapi import APIRouter, Query

from models import SessionInfo
from services.data_service import get_session
from data.store import data_store

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["sessions"])


@router.get("/sessions/{session_id}", response_model=SessionInfo)
async def get_session_info(session_id: str):
    session = get_session(session_id)
    return SessionInfo(
        session_id=session.session_id,
        filename=session.filename,
        row_count=len(session.dataframe),
        columns=list(session.dataframe.columns),
        created_at=session.created_at.isoformat(),
    )


@router.get("/sessions/{session_id}/preview")
async def get_session_preview(session_id: str, rows: int = Query(default=10, ge=1, le=100)):
    session = get_session(session_id)
    preview = session.dataframe.head(rows).fillna("").to_dict(orient="records")
    return {"columns": list(session.dataframe.columns), "data": preview}
