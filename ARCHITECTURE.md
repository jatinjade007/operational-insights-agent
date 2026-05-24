# Architecture Notes

## System Design

### Layered Architecture

```
┌─────────────────────────────────────────────────┐
│  Frontend (React + TypeScript + Tailwind)         │
├─────────────────────────────────────────────────┤
│  HTTP API Layer (FastAPI Routes)                  │
├─────────────────────────────────────────────────┤
│  Service Layer (QueryService, DataService)        │
├─────────────────────────────────────────────────┤
│  Agent Layer (Orchestrator → Specialist Agents)   │
├─────────────────────────────────────────────────┤
│  Data Layer (In-Memory Store + Pandas)            │
└─────────────────────────────────────────────────┘
```

### Agent Protocol

Every agent implements the same contract:

```python
class BaseAgent(ABC):
    async def analyze(self, context: AnalysisContext) -> AgentResult
```

The `AnalysisContext` carries:
- The user's question
- The full DataFrame
- Pre-computed data summary (column types, stats, date detection)
- Results from other agents (for potential composition)

The `AgentResult` returns:
- `findings`: Human-readable bullet points
- `data_evidence`: Serializable numeric proof
- `confidence`: 0.0-1.0 score indicating analysis reliability

### Orchestrator Design

The orchestrator performs a two-step process:

1. **Classification** (GPT-4o-mini): Determines which 1-3 agent types apply to the question
2. **Parallel Dispatch** (asyncio.gather): Runs selected agents concurrently

This approach is cheaper and faster than sending every question to every agent.

### Data Flow

```
Upload: File → Validation → Pandas DataFrame → Data Summary → In-Memory Store
Query:  Question → Classification → Agent Selection → Parallel Analysis → Synthesis → Response
```

## Design Tradeoffs

### Why Custom Agents Over LangGraph/CrewAI?

**Chose:** Lightweight custom orchestrator with BaseAgent ABC
**Over:** LangGraph's graph-based execution or CrewAI's role-based agents

**Reasoning:**
- Full control over execution flow and error handling
- No framework lock-in or version constraints
- Easier to debug — plain Python async
- Demonstrates engineering depth over framework knowledge
- ~200 lines of orchestration code vs. framework overhead

**Tradeoff:** No built-in retry, memory, or tool-use abstractions. Acceptable for this scope.

### Why In-Memory Storage?

**Chose:** Python dict keyed by UUID session IDs
**Over:** SQLite, Redis, or PostgreSQL

**Reasoning:**
- Zero setup overhead
- DataFrames stay as-is (no serialization)
- Sufficient for single-process demo
- Session TTL via periodic cleanup

**Tradeoff:** Data lost on restart. Mitigated by session TTL (1 hour) — the system is designed for interactive analysis, not long-term storage.

### Why Two LLM Models?

**Chose:** GPT-4o-mini for classification + GPT-4o for interpretation
**Over:** Single model for all calls

**Reasoning:**
- Classification is a simple routing task — doesn't need GPT-4o quality
- Saves ~80% cost on the routing step
- Reduces latency for the classification step (~300ms vs ~1.5s)
- Quality analysis still uses GPT-4o where it matters

### Why Parallel Agent Execution?

**Chose:** asyncio.gather for concurrent agent runs
**Over:** Sequential execution or agent chaining

**Reasoning:**
- Agents are independent — no data dependencies between them
- Reduces total latency (max of agents vs. sum of agents)
- Simpler error handling — each agent fails independently

**Tradeoff:** No inter-agent communication. An agent can't build on another's findings. Mitigated by the synthesis step which combines all results.

### Why No Streaming?

**Chose:** Request-response with loading spinner
**Over:** Server-Sent Events (SSE) for progressive results

**Reasoning:**
- Simpler implementation within time budget
- Total latency is 3-8 seconds — acceptable with a spinner
- SSE would require: connection management, partial response assembly, error recovery

**Future improvement:** Add SSE to stream agent results as they complete.

## Scalability Thinking

For production scale-up:

1. **Session Storage:** Replace in-memory dict with Redis
   - Enables horizontal scaling (multiple backend instances)
   - Built-in TTL support

2. **Async Task Queue:** Add Celery/Redis for long-running analyses
   - Decouple HTTP response from analysis completion
   - Support for larger datasets

3. **Caching:** Cache LLM responses for identical question+data combinations
   - Hash (question + data_summary) as cache key
   - Reduces cost and latency for repeated questions

4. **Agent Extensibility:** Add new agents by:
   - Implementing BaseAgent
   - Registering in orchestrator's AGENT_MAP
   - Adding the question type to classification prompt

5. **Observability:** Add OpenTelemetry spans per agent execution
   - Track latency per agent type
   - Monitor LLM token usage and costs
