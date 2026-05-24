import asyncio
import json
import logging
from typing import List, Dict

from agents.base import BaseAgent, AgentResult
from agents.context import AnalysisContext
from agents.trend_analyzer import TrendAnalyzer
from agents.aggregation_agent import AggregationAgent
from agents.comparison_agent import ComparisonAgent
from agents.risk_assessor import RiskAssessor
from services.openai_service import OpenAIService
from models import QuestionType

logger = logging.getLogger(__name__)

CLASSIFICATION_PROMPT = """You are a question classifier for an operational analytics system.
Classify the following question into one or more analysis categories.

Categories:
- TREND: Questions about changes over time, increases, decreases, patterns, "this week", "this month"
- AGGREGATION: Questions about totals, averages, distributions, severity breakdowns, "how many", "which category"
- COMPARISON: Questions comparing segments, products, regions, "versus", "compared to"
- RISK: Questions about risks, predictions, anomalies, "what could go wrong", "operational risks"

Question: "{question}"
Available data columns: {columns}

Respond with a JSON object containing a "types" field with an array of applicable categories.
Choose 1-3 categories that best match the question.
Example: {{"types": ["TREND", "RISK"]}}
"""


class Orchestrator:
    """Routes questions to specialist agents and composes results."""

    def __init__(self, openai_service: OpenAIService):
        self.openai = openai_service
        self.agents: Dict[str, BaseAgent] = {
            "trend_analyzer": TrendAnalyzer(openai_service),
            "aggregation_agent": AggregationAgent(openai_service),
            "comparison_agent": ComparisonAgent(openai_service),
            "risk_assessor": RiskAssessor(openai_service),
        }
        self.type_to_agent = {
            QuestionType.TREND: "trend_analyzer",
            QuestionType.AGGREGATION: "aggregation_agent",
            QuestionType.COMPARISON: "comparison_agent",
            QuestionType.RISK: "risk_assessor",
        }

    async def run(self, context: AnalysisContext) -> AnalysisContext:
        question_types = await self._classify(context)
        context.question_type = question_types[0].value
        context.selected_agents = [
            self.type_to_agent[qt]
            for qt in question_types
            if qt in self.type_to_agent
        ]

        logger.info(
            f"Orchestrator routing to agents: {context.selected_agents}",
            extra={"session_id": context.session_id},
        )

        tasks = [
            self._run_agent(agent_name, context)
            for agent_name in context.selected_agents
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for agent_name, result in zip(context.selected_agents, results):
            if isinstance(result, Exception):
                logger.error(f"Agent '{agent_name}' failed: {result}")
                context.results[agent_name] = AgentResult(
                    agent_name=agent_name,
                    success=False,
                    findings=[f"Agent encountered an error: {str(result)}"],
                    data_evidence={},
                    confidence=0.0,
                    error=str(result),
                )
            else:
                context.results[agent_name] = result

        return context

    async def _classify(self, context: AnalysisContext) -> List[QuestionType]:
        prompt = CLASSIFICATION_PROMPT.format(
            question=context.question,
            columns=context.data_summary["columns"],
        )

        try:
            response = await self.openai.classify(prompt)
            data = json.loads(response)
            types = data.get("types", ["AGGREGATION"])

            question_types = []
            for t in types:
                try:
                    question_types.append(QuestionType(t.upper()))
                except ValueError:
                    continue

            if not question_types:
                question_types = [QuestionType.AGGREGATION]

            return question_types[:3]

        except (json.JSONDecodeError, KeyError) as e:
            logger.warning(f"Classification parsing failed, defaulting to AGGREGATION: {e}")
            return [QuestionType.AGGREGATION]

    async def _run_agent(self, agent_name: str, context: AnalysisContext) -> AgentResult:
        agent = self.agents[agent_name]
        return await agent.analyze(context)
