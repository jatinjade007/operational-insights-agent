import logging

from fastapi import APIRouter, UploadFile, File, HTTPException

from models import UploadResponse
from services.data_service import ingest_csv
from config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["upload"])


@router.post("/upload", response_model=UploadResponse)
async def upload_csv(file: UploadFile = File(...)):
    if not file.filename or not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted")

    content = await file.read()
    size_mb = len(content) / (1024 * 1024)

    if size_mb > settings.max_upload_size_mb:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size is {settings.max_upload_size_mb}MB",
        )

    session = await ingest_csv(content, file.filename)
    preview = session.dataframe.head(10).fillna("").to_dict(orient="records")

    return UploadResponse(
        session_id=session.session_id,
        filename=session.filename,
        columns=list(session.dataframe.columns),
        row_count=len(session.dataframe),
        data_types=session.summary["data_types"],
        preview=preview,
    )
