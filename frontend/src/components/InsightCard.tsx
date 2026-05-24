import { AgentFinding } from '../types';

interface AgentTraceProps {
  agentsUsed: string[];
  questionType: string;
}

const AGENT_LABELS: Record<string, string> = {
  trend_analyzer: 'Trend Analysis',
  aggregation_agent: 'Aggregation',
  comparison_agent: 'Comparison',
  risk_assessor: 'Risk Assessment',
};

const TYPE_COLORS: Record<string, string> = {
  TREND: 'bg-purple-100 text-purple-700',
  AGGREGATION: 'bg-blue-100 text-blue-700',
  COMPARISON: 'bg-green-100 text-green-700',
  RISK: 'bg-red-100 text-red-700',
};

export function AgentTrace({ agentsUsed, questionType }: AgentTraceProps) {
  return (
    <div className="flex items-center gap-2 flex-wrap">
      <span className={`px-2 py-0.5 rounded text-xs font-medium ${TYPE_COLORS[questionType] || 'bg-gray-100 text-gray-700'}`}>
        {questionType}
      </span>
      <span className="text-xs text-gray-400">|</span>
      {agentsUsed.map((agent) => (
        <span key={agent} className="px-2 py-0.5 bg-gray-100 rounded text-xs text-gray-600">
          {AGENT_LABELS[agent] || agent}
        </span>
      ))}
    </div>
  );
}

interface InsightCardProps {
  finding: AgentFinding;
}

export function InsightCard({ finding }: InsightCardProps) {
  const confidencePct = Math.round(finding.confidence * 100);
  const confidenceColor = confidencePct >= 70 ? 'text-green-600' : confidencePct >= 50 ? 'text-yellow-600' : 'text-red-600';

  return (
    <div className="border border-gray-200 rounded-lg p-4 bg-white">
      <div className="flex items-center justify-between mb-2">
        <h4 className="text-sm font-medium text-gray-700">
          {AGENT_LABELS[finding.agent_name] || finding.agent_name}
        </h4>
        <span className={`text-xs font-medium ${confidenceColor}`}>
          {confidencePct}% confidence
        </span>
      </div>
      <ul className="space-y-1.5">
        {finding.findings.map((f, i) => (
          <li key={i} className="text-sm text-gray-600 leading-relaxed">
            {f}
          </li>
        ))}
      </ul>
    </div>
  );
}
