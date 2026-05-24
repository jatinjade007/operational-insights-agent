from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Dict, Any, Optional

from agents.context import AnalysisContext
from services.openai_service import OpenAIService


@dataclass
class AgentResult:
    agent_name: str
    success: bool
    findings: List[str]
    data_evidence: Dict[str, Any]
    confidence: float
    error: Optional[str] = None


class BaseAgent(ABC):
    """Abstract base for all specialist agents."""

    name: str = "base"

    def __init__(self, openai_service: OpenAIService):
        self.openai = openai_service

    @abstractmethod
    async def analyze(self, context: AnalysisContext) -> AgentResult:
        """Perform analysis and return structured results."""
        ...

    def _build_prompt(self, context: AnalysisContext, analysis_output: str) -> str:
        return (
            f"You are an expert operational analyst. The user asked: '{context.question}'\n\n"
            f"Dataset info:\n"
            f"- Columns: {context.data_summary['columns']}\n"
            f"- Row count: {context.data_summary['row_count']}\n"
            f"- Numeric columns: {context.data_summary.get('numeric_columns', [])}\n"
            f"- Categorical columns: {context.data_summary.get('categorical_columns', [])}\n\n"
            f"Analysis results:\n{analysis_output}\n\n"
            f"Provide 2-4 concise, actionable insights based on this analysis. "
            f"Each insight should be specific and reference the data. "
            f"Format as a numbered list."
        )

    def _safe_result(self, error_msg: str) -> AgentResult:
        return AgentResult(
            agent_name=self.name,
            success=False,
            findings=[error_msg],
            data_evidence={},
            confidence=0.0,
            error=error_msg,
        )
