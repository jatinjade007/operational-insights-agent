import logging
import uuid
from io import StringIO
from typing import Dict, Any, List

import pandas as pd

from data.store import data_store, SessionData
from exceptions import DataValidationError, SessionNotFoundError
from config import settings

logger = logging.getLogger(__name__)


def generate_data_summary(df: pd.DataFrame) -> Dict[str, Any]:
    """Generate a comprehensive summary of the dataframe for agent context."""
    summary = {
        "row_count": len(df),
        "columns": list(df.columns),
        "data_types": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "numeric_columns": df.select_dtypes(include="number").columns.tolist(),
        "categorical_columns": df.select_dtypes(include=["object", "category"]).columns.tolist(),
        "date_column": None,
        "missing_values": df.isnull().sum().to_dict(),
    }

    for col in df.columns:
        if df[col].dtype == "object":
            try:
                pd.to_datetime(df[col], infer_datetime_format=True)
                summary["date_column"] = col
                break
            except (ValueError, TypeError):
                continue

    if summary["numeric_columns"]:
        summary["numeric_stats"] = df[summary["numeric_columns"]].describe().to_dict()

    if summary["categorical_columns"]:
        summary["categorical_unique_counts"] = {
            col: df[col].nunique() for col in summary["categorical_columns"][:10]
        }
        summary["categorical_top_values"] = {
            col: df[col].value_counts().head(5).to_dict()
            for col in summary["categorical_columns"][:10]
        }

    return summary


async def ingest_csv(file_content: bytes, filename: str) -> SessionData:
    """Parse and validate CSV, store in memory, return session data."""
    try:
        content_str = file_content.decode("utf-8")
    except UnicodeDecodeError:
        try:
            content_str = file_content.decode("latin-1")
        except UnicodeDecodeError:
            raise DataValidationError("Unable to decode file. Please upload a UTF-8 or Latin-1 encoded CSV.")

    try:
        df = pd.read_csv(StringIO(content_str))
    except Exception as e:
        raise DataValidationError(f"Failed to parse CSV: {str(e)}")

    if df.empty:
        raise DataValidationError("Uploaded CSV is empty")

    if len(df) > settings.max_dataframe_rows:
        raise DataValidationError(
            f"CSV exceeds maximum row limit of {settings.max_dataframe_rows:,}"
        )

    if len(df.columns) < 2:
        raise DataValidationError("CSV must have at least 2 columns")

    session_id = str(uuid.uuid4())
    summary = generate_data_summary(df)

    session = SessionData(
        session_id=session_id,
        filename=filename,
        dataframe=df,
        summary=summary,
    )
    data_store.save(session)

    logger.info(
        f"CSV ingested: {filename} ({len(df)} rows, {len(df.columns)} columns)",
        extra={"session_id": session_id},
    )
    return session


def get_session(session_id: str) -> SessionData:
    """Retrieve session or raise error."""
    session = data_store.get(session_id)
    if not session:
        raise SessionNotFoundError(f"Session '{session_id}' not found")
    return session
