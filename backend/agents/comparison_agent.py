import logging
from typing import Dict, Any

import pandas as pd

from agents.base import BaseAgent, AgentResult
from agents.context import AnalysisContext

logger = logging.getLogger(__name__)


class ComparisonAgent(BaseAgent):
    """Compares segments, products, regions, or time periods."""

    name = "comparison_agent"

    async def analyze(self, context: AnalysisContext) -> AgentResult:
        df = context.dataframe.copy()
        categorical_cols = context.data_summary.get("categorical_columns", [])
        numeric_cols = context.data_summary.get("numeric_columns", [])

        if not categorical_cols or not numeric_cols:
            return self._safe_result("Need both categorical and numeric columns for comparison")

        segment_col = self._find_relevant_column(categorical_cols, context.question)
        metric_col = self._find_relevant_column(numeric_cols, context.question)

        evidence: Dict[str, Any] = {}

        comparison = df.groupby(segment_col)[metric_col].agg(["mean", "sum", "count", "std"])
        comparison = comparison.sort_values("sum", ascending=False)

        if len(comparison) >= 2:
            top = comparison.index[0]
            bottom = comparison.index[-1]
            evidence["segment_comparison"] = {
                "segment_column": segment_col,
                "metric": metric_col,
                "top_segment": {
                    "name": str(top),
                    "mean": round(float(comparison.loc[top, "mean"]), 2),
                    "sum": round(float(comparison.loc[top, "sum"]), 2),
                    "count": int(comparison.loc[top, "count"]),
                },
                "bottom_segment": {
                    "name": str(bottom),
                    "mean": round(float(comparison.loc[bottom, "mean"]), 2),
                    "sum": round(float(comparison.loc[bottom, "sum"]), 2),
                    "count": int(comparison.loc[bottom, "count"]),
                },
                "all_segments": comparison.head(10).reset_index().to_dict(orient="records"),
            }

        date_col = context.data_summary.get("date_column")
        if date_col:
            try:
                df[date_col] = pd.to_datetime(df[date_col], infer_datetime_format=True)
                df["_period"] = df[date_col].dt.to_period("W")
                periods = df["_period"].unique()
                if len(periods) >= 2:
                    recent = df[df["_period"] == periods[-1]]
                    previous = df[df["_period"] == periods[-2]]
                    evidence["period_comparison"] = {
                        "recent_period": str(periods[-1]),
                        "previous_period": str(periods[-2]),
                        "recent_count": len(recent),
                        "previous_count": len(previous),
                        "count_change_pct": round(
                            ((len(recent) - len(previous)) / max(len(previous), 1)) * 100, 1
                        ),
                    }
            except (ValueError, TypeError):
                pass

        analysis_text = "Comparison analysis:\n"
        if "segment_comparison" in evidence:
            sc = evidence["segment_comparison"]
            analysis_text += (
                f"\nComparing segments by '{sc['segment_column']}' on '{sc['metric']}':\n"
                f"  - Top: {sc['top_segment']['name']} (avg={sc['top_segment']['mean']}, total={sc['top_segment']['sum']})\n"
                f"  - Bottom: {sc['bottom_segment']['name']} (avg={sc['bottom_segment']['mean']}, total={sc['bottom_segment']['sum']})\n"
            )
        if "period_comparison" in evidence:
            pc = evidence["period_comparison"]
            analysis_text += (
                f"\nPeriod comparison:\n"
                f"  - {pc['recent_period']}: {pc['recent_count']} records\n"
                f"  - {pc['previous_period']}: {pc['previous_count']} records\n"
                f"  - Change: {pc['count_change_pct']}%\n"
            )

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
            confidence=0.7,
        )

    def _find_relevant_column(self, columns, question: str):
        question_lower = question.lower()
        for col in columns:
            if col.lower() in question_lower or any(
                word in col.lower() for word in question_lower.split()
            ):
                return col
        return columns[0]
