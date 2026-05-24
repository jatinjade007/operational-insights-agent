from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Optional, Any, List
import pandas as pd


@dataclass
class SessionData:
    session_id: str
    filename: str
    dataframe: pd.DataFrame
    summary: Dict[str, Any]
    created_at: datetime = field(default_factory=datetime.utcnow)


class DataStore:
    """In-memory session store. Sufficient for demo; replace with Redis for production."""

    def __init__(self):
        self._sessions: Dict[str, SessionData] = {}

    def save(self, session: SessionData) -> None:
        self._sessions[session.session_id] = session

    def get(self, session_id: str) -> Optional[SessionData]:
        return self._sessions.get(session_id)

    def exists(self, session_id: str) -> bool:
        return session_id in self._sessions

    def list_sessions(self) -> List[Dict[str, Any]]:
        return [
            {
                "session_id": s.session_id,
                "filename": s.filename,
                "row_count": len(s.dataframe),
                "columns": list(s.dataframe.columns),
                "created_at": s.created_at.isoformat(),
            }
            for s in self._sessions.values()
        ]

    def cleanup_expired(self, max_age_seconds: int = 3600) -> int:
        now = datetime.utcnow()
        expired = [
            sid
            for sid, sd in self._sessions.items()
            if (now - sd.created_at).total_seconds() > max_age_seconds
        ]
        for sid in expired:
            del self._sessions[sid]
        return len(expired)


data_store = DataStore()
