# Operational Insights Assistant

A multi-agent AI system for analyzing operational data and generating actionable insights from CSV datasets.

## Overview

Upload operational data (complaints, incidents, metrics) and ask natural language questions. The system routes your questions through specialized AI agents that perform statistical analysis and provide data-backed interpretations.

**Example questions:**
- "Why did Product X complaints increase this week?"
- "Which severity category increased the most?"
- "What are the likely operational risks?"
- "How do different products compare?"

## Architecture

```
React UI → FastAPI Backend → Orchestrator Agent → Specialist Agents → OpenAI GPT-4o
                                                        ↕
                                                  Pandas Analysis
```

### Multi-Agent System

| Agent | Purpose | Techniques |
|-------|---------|------------|
| **Orchestrator** | Classifies questions, routes to specialists | GPT-4o-mini classification |
| **TrendAnalyzer** | Time-series patterns, week-over-week changes | Resampling, pct_change |
| **AggregationAgent** | Distributions, summaries, groupby | Groupby, describe |
| **ComparisonAgent** | Segment vs segment comparisons | Cross-segment statistics |
| **RiskAssessor** | Anomalies, risk identification | Z-score outliers, volatility |

See [ARCHITECTURE.md](ARCHITECTURE.md) for detailed design decisions.

## Quick Start

### Prerequisites

- Python 3.9+
- Node.js 18+
- OpenAI API key

### Backend Setup

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Configure environment
cp ../.env.example ../.env
# Edit .env and set your OPENAI_API_KEY

uvicorn main:app --reload --port 8000
```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 in your browser.

### Docker Setup

```bash
cp .env.example .env
# Edit .env with your OPENAI_API_KEY

docker-compose up --build
```

App available at http://localhost:3000

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/upload` | Upload CSV file |
| POST | `/api/query` | Ask a question about uploaded data |
| GET | `/api/sessions/{id}` | Get session metadata |
| GET | `/api/sessions/{id}/preview` | Preview dataset rows |
| GET | `/health` | Health check |

### Example: Upload + Query

```bash
# Upload CSV
curl -X POST http://localhost:8000/api/upload \
  -F "file=@sample_data.csv"

# Query (use session_id from upload response)
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"session_id": "YOUR_SESSION_ID", "question": "What are the main trends?"}'
```

## Project Structure

```
├── backend/
│   ├── main.py              # FastAPI app, middleware, exception handlers
│   ├── config.py            # Pydantic settings management
│   ├── agents/              # Multi-agent system
│   │   ├── base.py          # BaseAgent protocol + AgentResult
│   │   ├── orchestrator.py  # Question routing + parallel dispatch
│   │   ├── trend_analyzer.py
│   │   ├── aggregation_agent.py
│   │   ├── comparison_agent.py
│   │   └── risk_assessor.py
│   ├── services/            # Business logic layer
│   │   ├── data_service.py  # CSV ingestion + validation
│   │   ├── query_service.py # Agent pipeline orchestration
│   │   └── openai_service.py
│   └── routes/              # HTTP endpoints
├── frontend/
│   └── src/
│       ├── components/      # React components
│       ├── hooks/           # Custom hooks (useUpload, useQuery)
│       └── api/             # API client
├── docker-compose.yml
└── ARCHITECTURE.md
```

## Design Decisions

- **Custom agent framework** over LangGraph/CrewAI for transparency and control
- **In-memory storage** for fast iteration (trade: sessions lost on restart)
- **Parallel agent execution** via asyncio.gather for speed
- **GPT-4o-mini for classification** (fast/cheap) + GPT-4o for interpretation (quality)
- **Pydantic-settings** for type-safe configuration
- **JSON structured logging** for observability

## Testing with Sample Data

A `sample_data.csv` is included with mock operational complaints data. Upload it through the UI or via curl to test the system.

## Production Considerations

Implemented:
- Structured JSON logging with module/function context
- Custom exception hierarchy with typed error responses
- Configuration via environment variables (12-factor)
- Docker support with health checks
- CORS configuration
- Input validation (file size, CSV format, question length)

For production deployment, additionally consider:
- Redis for session persistence
- Authentication/authorization
- Rate limiting
- Streaming responses (SSE)
- Monitoring/alerting (Prometheus + Grafana)
