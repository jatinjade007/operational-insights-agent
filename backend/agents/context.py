from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List
import pandas as pd


@dataclass
class AnalysisContext:
    """Shared state passed through the agent pipeline."""
    question: str
    session_id: str
    dataframe: pd.DataFrame
    data_summary: Dict[str, Any]
    question_type: Optional[str] = None
    selected_agents: List[str] = field(default_factory=list)
    results: Dict[str, Any] = field(default_factory=dict)
