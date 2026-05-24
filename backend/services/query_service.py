import logging
from typing import Dict, Any

from agents.context import AnalysisContext
from agents.orchestrator import Orchestrator
from services.data_service import get_session
from services.openai_service import openai_service
from models import QueryResponse, AgentFinding

logger = logging.getLogger(__name__)

orchestrator = Orchestrator(openai_service)

SYNTHESIS_PROMPT = """You are an operational insights assistant. Synthesize the following analysis results into a clear, concise answer to the user's question.

User's question: "{question}"

Agent findings:
{agent_findings}

Provide a direct, comprehensive answer in 2-4 sentences. Reference specific data points from the evidence. Be actionable and specific.
"""


async def execute_query(session_id: str, question: str) -> QueryResponse:
    """Execute a query through the agent pipeline and return structured response."""
    session = get_session(session_id)

    context = AnalysisContext(
        question=question,
        session_id=session_id,
        dataframe=session.dataframe,
        data_summary=session.summary,
    )

    context = await orchestrator.run(context)

    agent_findings_text = ""
    agent_findings_list = []

    for agent_name, result in context.results.items():
        agent_findings_text += f"\n[{agent_name}] (confidence: {result.confidence:.0%}):\n"
        for finding in result.findings[:5]:
            agent_findings_text += f"  - {finding}\n"

        serializable_evidence = _make_serializable(result.data_evidence)

        agent_findings_list.append(AgentFinding(
            agent_name=result.agent_name,
            findings=result.findings[:5],
            evidence=serializable_evidence,
            confidence=result.confidence,
        ))

    synthesis_prompt = SYNTHESIS_PROMPT.format(
        question=question,
        agent_findings=agent_findings_text,
    )

    answer = await openai_service.chat(
        messages=[{"role": "user", "content": synthesis_prompt}]
    )

    logger.info(
        f"Query completed: agents={context.selected_agents}, type={context.question_type}",
        extra={"session_id": session_id},
    )

    return QueryResponse(
        answer=answer,
        question_type=context.question_type or "AGGREGATION",
        agents_used=context.selected_agents,
        agent_findings=agent_findings_list,
    )


def _make_serializable(obj: Any) -> Dict[str, Any]:
    """Convert numpy/pandas types to JSON-serializable Python types."""
    import numpy as np
    import pandas as pd

    if isinstance(obj, dict):
        return {str(k): _make_serializable(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple)):
        return [_make_serializable(item) for item in obj]
    elif isinstance(obj, (np.integer,)):
        return int(obj)
    elif isinstance(obj, (np.floating,)):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, pd.Timestamp):
        return obj.isoformat()
    elif isinstance(obj, (np.bool_,)):
        return bool(obj)
    elif pd.isna(obj):
        return None
    return obj
