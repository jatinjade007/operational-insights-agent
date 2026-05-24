import logging
from typing import Dict, Any

import pandas as pd

from agents.base import BaseAgent, AgentResult
from agents.context import AnalysisContext

logger = logging.getLogger(__name__)


class TrendAnalyzer(BaseAgent):
    """Detects trends, changes over time, and temporal patterns."""

    name = "trend_analyzer"

    async def analyze(self, context: AnalysisContext) -> AgentResult:
        df = context.dataframe.copy()
        date_col = context.data_summary.get("date_column")

        if not date_col:
            date_candidates = [c for c in df.columns if any(
                kw in c.lower() for kw in ["date", "time", "week", "month", "day"]
            )]
            if date_candidates:
                date_col = date_candidates[0]

        if not date_col:
            return self._safe_result("No date/time column found for trend analysis")

        try:
            df[date_col] = pd.to_datetime(df[date_col], infer_datetime_format=True)
        except (ValueError, TypeError):
            return self._safe_result(f"Could not parse '{date_col}' as dates")

        numeric_cols = context.data_summary.get("numeric_columns", [])
        if not numeric_cols:
            return self._safe_result("No numeric columns available for trend analysis")

        trends: Dict[str, Any] = {}
        for col in numeric_cols[:5]:
            try:
                ts = df.set_index(date_col)[col].sort_index()
                weekly = ts.resample("W").agg(["mean", "sum", "count"])

                if len(weekly) >= 2:
                    recent = weekly["mean"].iloc[-1]
                    previous = weekly["mean"].iloc[-2]
                    if previous != 0:
                        pct_change = ((recent - previous) / abs(previous)) * 100
                    else:
                        pct_change = 0.0

                    trends[col] = {
                        "recent_period_avg": round(float(recent), 2),
                        "previous_period_avg": round(float(previous), 2),
                        "change_pct": round(float(pct_change), 1),
                        "direction": "increasing" if pct_change > 0 else "decreasing",
                        "total_periods": len(weekly),
                    }
            except Exception as e:
                logger.warning(f"Trend analysis failed for column '{col}': {e}")
                continue

        if not trends:
            return self._safe_result("Unable to compute trends from available data")

        analysis_text = f"Trend analysis results (week-over-week):\n"
        for col, data in trends.items():
            analysis_text += (
                f"- {col}: {data['direction']} by {data['change_pct']}% "
                f"(from {data['previous_period_avg']} to {data['recent_period_avg']})\n"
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
            data_evidence=trends,
            confidence=0.75 if len(trends) > 1 else 0.6,
        )
