import { QueryResponse } from '../types';
import { AgentTrace, InsightCard } from './InsightCard';

interface ResponsePanelProps {
  response: QueryResponse;
}

export function ResponsePanel({ response }: ResponsePanelProps) {
  return (
    <div className="space-y-4">
      <div className="bg-white rounded-lg border border-gray-200 p-5">
        <AgentTrace agentsUsed={response.agents_used} questionType={response.question_type} />
        <div className="mt-3 text-sm text-gray-800 leading-relaxed whitespace-pre-wrap">
          {response.answer}
        </div>
      </div>

      {response.agent_findings.length > 0 && (
        <div className="space-y-3">
          <h3 className="text-sm font-medium text-gray-500 uppercase tracking-wide">Agent Details</h3>
          {response.agent_findings.map((finding) => (
            <InsightCard key={finding.agent_name} finding={finding} />
          ))}
        </div>
      )}
    </div>
  );
}
