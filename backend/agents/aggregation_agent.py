import logging
from typing import Dict, Any

import pandas as pd

from agents.base import BaseAgent, AgentResult
from agents.context import AnalysisContext

logger = logging.getLogger(__name__)


class AggregationAgent(BaseAgent):
    """Performs groupby aggregations, distributions, and summary statistics."""

    name = "aggregation_agent"

    async def analyze(self, context: AnalysisContext) -> AgentResult:
        df = context.dataframe.copy()
        categorical_cols = context.data_summary.get("categorical_columns", [])
        numeric_cols = context.data_summary.get("numeric_columns", [])

        if not categorical_cols and not numeric_cols:
            return self._safe_result("No suitable columns for aggregation analysis")

        evidence: Dict[str, Any] = {}

        if categorical_cols and numeric_cols:
            primary_cat = self._find_relevant_column(categorical_cols, context.question)
            primary_num = self._find_relevant_column(numeric_cols, context.question)

            grouped = df.groupby(primary_cat)[primary_num].agg(["mean", "sum", "count"])
            grouped = grouped.sort_values("sum", ascending=False).head(10)
            evidence["group_summary"] = {
                "grouped_by": primary_cat,
                "metric": primary_num,
                "groups": grouped.reset_index().to_dict(orient="records"),
            }

        if categorical_cols:
            for col in categorical_cols[:3]:
                dist = df[col].value_counts().head(10)
                evidence[f"{col}_distribution"] = {
                    "values": dist.to_dict(),
                    "total_unique": df[col].nunique(),
                }

        if numeric_cols:
            stats = df[numeric_cols[:5]].describe()
            evidence["numeric_summary"] = stats.to_dict()

        analysis_text = "Aggregation analysis:\n"
        if "group_summary" in evidence:
            gs = evidence["group_summary"]
            analysis_text += f"\nGrouped by '{gs['grouped_by']}' on metric '{gs['metric']}':\n"
            for row in gs["groups"][:5]:
                analysis_text += f"  - {row[gs['grouped_by']]}: sum={row['sum']:.1f}, avg={row['mean']:.1f}, count={row['count']}\n"

        for col in categorical_cols[:2]:
            key = f"{col}_distribution"
            if key in evidence:
                analysis_text += f"\nDistribution of '{col}':\n"
                for val, cnt in list(evidence[key]["values"].items())[:5]:
                    analysis_text += f"  - {val}: {cnt}\n"

        prompt = self._build_prompt(context, analysis_text)
        interpretation = await self.openai.chat(
            messages=[{"role": "user", "content": prompt}]
        )

        findings = [line.strip() for line in interpretation.split("\n") if line.strip()]

        return AgentResult(
            agent_name=self.name,
            success=True,
            findings=findings,
            data_evidence=evidence,
            confidence=0.8,
        )

    def _find_relevant_column(self, columns, question: str):
        """Pick the column most relevant to the question, or default to first."""
        question_lower = question.lower()
        for col in columns:
            if col.lower() in question_lower or any(
                word in col.lower() for word in question_lower.split()
            ):
                return col
        return columns[0]
