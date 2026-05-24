export interface UploadResponse {
  session_id: string;
  filename: string;
  columns: string[];
  row_count: number;
  data_types: Record<string, string>;
  preview: Record<string, unknown>[];
}

export interface QueryRequest {
  session_id: string;
  question: string;
}

export interface AgentFinding {
  agent_name: string;
  findings: string[];
  evidence: Record<string, unknown>;
  confidence: number;
}

export interface QueryResponse {
  answer: string;
  question_type: string;
  agents_used: string[];
  agent_findings: AgentFinding[];
}

export interface ErrorResponse {
  error: string;
  type: string;
}
