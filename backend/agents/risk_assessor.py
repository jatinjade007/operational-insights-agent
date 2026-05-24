import logging
from typing import Dict, Any

import pandas as pd
import numpy as np

from agents.base import BaseAgent, AgentResult
from agents.context import AnalysisContext

logger = logging.getLogger(__name__)


class RiskAssessor(BaseAgent):
    """Identifies operational risks, anomalies, and potential issues."""

    name = "risk_assessor"

    async def analyze(self, context: AnalysisContext) -> AgentResult:
        df = context.dataframe.copy()
        numeric_cols = context.data_summary.get("numeric_columns", [])
        categorical_cols = context.data_summary.get("categorical_columns", [])

        evidence: Dict[str, Any] = {"risks": []}

        if numeric_cols:
            for col in numeric_cols[:5]:
                series = df[col].dropna()
                if len(series) < 10:
                    continue

                mean = series.mean()
                std = series.std()
                if std == 0:
                    continue

                z_scores = ((series - mean) / std).abs()
                outlier_count = int((z_scores > 2).sum())
                outlier_pct = round(outlier_count / len(series) * 100, 1)

                if outlier_pct > 5:
                    evidence["risks"].append({
                        "type": "high_outlier_rate",
                        "column": col,
                        "outlier_percentage": outlier_pct,
                        "outlier_count": outlier_count,
                        "severity": "high" if outlier_pct > 15 else "medium",
                    })

                recent_quarter = series.tail(len(series) // 4)
                if recent_quarter.std() > std * 1.5:
                    evidence["risks"].append({
                        "type": "increasing_volatility",
                        "column": col,
                        "overall_std": round(float(std), 2),
                        "recent_std": round(float(recent_quarter.std()), 2),
                        "severity": "medium",
                    })

        severity_col = None
        for col in categorical_cols:
            if any(kw in col.lower() for kw in ["severity", "priority", "risk", "level", "category"]):
                severity_col = col
                break

        if severity_col:
            dist = df[severity_col].value_counts()
            high_keywords = ["high", "critical", "severe", "p1", "urgent"]
            high_count = sum(
                dist.get(val, 0)
                for val in dist.index
                if any(kw in str(val).lower() for kw in high_keywords)
            )
            if high_count > 0:
                evidence["severity_distribution"] = {
                    "column": severity_col,
                    "distribution": dist.to_dict(),
                    "high_severity_count": int(high_count),
                    "high_severity_pct": round(high_count / len(df) * 100, 1),
                }
                if high_count / len(df) > 0.2:
                    evidence["risks"].append({
                        "type": "high_severity_concentration",
                        "percentage": round(high_count / len(df) * 100, 1),
                        "severity": "high",
                    })

        date_col = context.data_summary.get("date_column")
        if date_col:
            try:
                df[date_col] = pd.to_datetime(df[date_col], infer_datetime_format=True)
                daily = df.set_index(date_col).resample("D").size()
                if len(daily) > 7:
                    recent_avg = daily.tail(7).mean()
                    overall_avg = daily.mean()
                    if overall_avg > 0 and recent_avg > overall_avg * 1.5:
                        evidence["risks"].append({
                            "type": "volume_spike",
                            "recent_daily_avg": round(float(recent_avg), 1),
                            "overall_daily_avg": round(float(overall_avg), 1),
                            "spike_factor": round(float(recent_avg / overall_avg), 2),
                            "severity": "high",
                        })
            except (ValueError, TypeError):
                pass

        evidence["total_risk_count"] = len(evidence["risks"])
        evidence["high_severity_risks"] = len(
            [r for r in evidence["risks"] if r.get("severity") == "high"]
        )

        analysis_text = f"Risk assessment identified {len(evidence['risks'])} potential risks:\n\n"
        for i, risk in enumerate(evidence["risks"], 1):
            analysis_text += f"{i}. [{risk['severity'].upper()}] {risk['type']}"
            if "column" in risk:
                analysis_text += f" in column '{risk['column']}'"
            analysis_text += "\n"
            for k, v in risk.items():
                if k not in ("type", "severity", "column"):
                    analysis_text += f"   - {k}: {v}\n"

        if not evidence["risks"]:
            analysis_text += "No significant risks detected in the current dataset.\n"

        prompt = self._build_prompt(context, analysis_text)
        interpretation = await self.openai.chat(
            messages=[{"role": "user", "content": prompt}]
        )

        findings = [line.strip() for line in interpretation.split("\n") if line.strip()]

        confidence = min(0.85, 0.5 + len(evidence["risks"]) * 0.1)

        return AgentResult(
            agent_name=self.name,
            success=True,
            findings=findings,
            data_evidence=evidence,
            confidence=confidence,
        )
