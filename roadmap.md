<!-- ticket-enrichment-agent/
│
├── backend/                        # Python + FastAPI
│   ├── agents/                     # 🤖 AI Agent logic
│   │   ├── enrichment_agent.py     # Core agent that analyzes tickets
│   │   └── prompt_templates.py     # All prompts sent to Bedrock
│   │
│   ├── rag/                        # 📚 RAG Pipeline
│   │   ├── embeddings.py           # Convert text → vectors
│   │   ├── vector_store.py         # FAISS index (search similar tickets)
│   │   └── knowledge_base.py       # Load & manage KB articles
│   │
│   ├── models/                     # 📦 Data shapes (Pydantic)
│   │   └── ticket.py               # Ticket, EnrichmentResult, etc.
│   │
│   ├── api/                        # 🌐 REST API (FastAPI)
│   │   ├── main.py                 # App entry point
│   │   └── routes/
│   │       ├── tickets.py          # Ticket CRUD endpoints
│   │       └── health.py           # Health check
│   │
│   ├── services/                   # 🔧 Business logic
│   │   ├── ticket_service.py       # Ticket operations
│   │   └── bedrock_client.py       # AWS Bedrock wrapper
│   │
│   ├── data/
│   │   └── knowledge_base/         # 📄 Sample KB articles (JSON)
│   │
│   ├── tests/                      # 🧪 All tests
│   │   ├── unit/
│   │   │   ├── test_agent.py
│   │   │   ├── test_rag.py
│   │   │   └── test_models.py
│   │   ├── integration/
│   │   │   ├── test_api.py
│   │   │   └── test_bedrock_mock.py
│   │   └── conftest.py             # Shared test fixtures
│   │
│   ├── .env.example
│   └── requirements.txt
│
├── frontend/                       # React + Vite
│   ├── src/
│   │   ├── components/             # Reusable UI pieces
│   │   │   ├── TicketCard.jsx
│   │   │   ├── EnrichmentChecklist.jsx
│   │   │   ├── StatusBadge.jsx
│   │   │   └── Navbar.jsx
│   │   │
│   │   ├── pages/                  # Full page views
│   │   │   ├── Dashboard.jsx       # All tickets overview
│   │   │   ├── TicketDetail.jsx    # Single ticket + enrichment
│   │   │   └── CreateTicket.jsx    # Submit new ticket
│   │   │
│   │   ├── hooks/                  # Custom React hooks
│   │   │   └── useTickets.js       # API call logic
│   │   │
│   │   ├── utils/
│   │   │   └── api.js              # Axios/fetch base config
│   │   │
│   │   └── App.jsx
│   │
│   ├── package.json
│   └── vite.config.js
│
├── docs/
│   └── architecture.md
│
└── README.md -->


ticket-enrichment-agent/
│
├── backend/
│   ├── agents/
│   │   ├── enrichment_agent.py       # Core AI agent logic
│   │   └── prompt_templates.py       # All prompts for Claude
│   │
│   ├── rag/
│   │   ├── embeddings.py             # Text → vectors
│   │   ├── vector_store.py           # FAISS similarity search
│   │   └── knowledge_base.py         # Load KB articles
│   │
│   ├── connectors/                   # 🆕 External integrations
│   │   ├── servicenow_client.py      # ServiceNow Table API
│   │   └── bedrock_client.py         # AWS Bedrock wrapper
│   │
│   ├── models/
│   │   ├── ticket.py                 # Ticket data shapes
│   │   └── servicenow.py             # ServiceNow incident shapes
│   │
│   ├── api/
│   │   ├── main.py                   # FastAPI app entry point
│   │   └── routes/
│   │       ├── tickets.py            # Ticket endpoints
│   │       ├── enrichment.py         # Enrichment trigger endpoints
│   │       └── health.py             # Health check
│   │
│   ├── services/
│   │   ├── ticket_service.py         # Ticket business logic
│   │   ├── enrichment_service.py     # Enrichment orchestration
│   │   └── polling_service.py        # 🆕 Poll ServiceNow for new tickets
│   │
│   ├── data/
│   │   └── knowledge_base/           # Sample KB articles (JSON)
│   │       ├── network_issues.json
│   │       ├── auth_issues.json
│   │       └── performance_issues.json
│   │
│   ├── tests/
│   │   ├── unit/
│   │   │   ├── test_agent.py         # Test agent logic
│   │   │   ├── test_rag.py           # Test RAG pipeline
│   │   │   ├── test_models.py        # Test data models
│   │   │   └── test_servicenow.py    # Test ServiceNow connector
│   │   │
│   │   ├── integration/
│   │   │   ├── test_api.py           # Test FastAPI endpoints
│   │   │   ├── test_bedrock_mock.py  # Test with mocked Bedrock
│   │   │   └── test_snow_mock.py     # Test with mocked ServiceNow
│   │   │
│   │   └── conftest.py               # Shared test fixtures
│   │
│   ├── .env.example
│   └── requirements.txt
│
├── frontend/
│   └── src/
│       ├── components/
│       │   ├── TicketCard.jsx         # Single ticket display
│       │   ├── EnrichmentChecklist.jsx # Missing info checklist
│       │   ├── StatusBadge.jsx        # Ticket status pill
│       │   └── Navbar.jsx
│       │
│       ├── pages/
│       │   ├── Dashboard.jsx          # All tickets overview
│       │   ├── TicketDetail.jsx       # Single ticket + enrichment
│       │   └── CreateTicket.jsx       # Submit new ticket
│       │
│       ├── hooks/
│       │   └── useTickets.js          # API call logic
│       │
│       ├── utils/
│       │   └── api.js                 # Axios base config
│       │
│       └── App.jsx
│
├── docs/
│   └── architecture.md
│
└── README.md

☁️ Cloud & AI
AWS Bedrock          → Calling Claude via AWS (new & in-demand skill)
Prompt Engineering   → Writing effective prompts for AI agents
RAG Pipeline         → Retrieval Augmented Generation (very hot skill)
Vector Search        → How AI finds similar content (FAISS)
AI Agent Design      → Building goal-driven AI systems


🐍 Python Backend
FastAPI              → Modern Python API framework (trending)
Pydantic             → Data validation & modeling
boto3                → AWS SDK for Python
Async Programming    → async/await in Python
REST API Design      → Proper endpoint structure


🧪 Testing
pytest               → Python testing framework
Mocking              → Fake AWS calls in tests (moto library)
Test Coverage        → Measuring how much code is tested
Integration Testing  → Testing full flows end to end


⚛️ Frontend
React                → Component-based UI
API Integration      → Connecting frontend to backend
State Management     → Managing data in React


🛠️ General Engineering
Project Structure    → How to organize real projects
Environment Variables → Secure config management
Git Best Practices   → Committing as you build
Documentation        → Writing good READMEs



🧰 Skills You NEED (Prerequisites)
✅ You Already Have These
Python Intermediate  → Variables, functions, classes, loops
OpenAI API           → You understand how LLM APIs work
Basic REST APIs      → GET, POST, JSON concepts


📖 You'll Learn As We Go (Don't Worry)
AWS Bedrock          → We start from scratch Day 1
RAG / FAISS          → We explain before coding
FastAPI              → Very similar to Flask if you know it
pytest               → Simple to pick up


⚠️ Nice To Have (Not Mandatory)
React basics         → If you know JS, you'll be fine
Docker               → Not needed for this project
AWS Console basics   → Just creating IAM user (5 mins)



💼 Why This Project Stands Out
Most developers know →  OpenAI API calls
                        Basic CRUD apps
                        Simple frontends

YOU will know       →  AWS Bedrock (enterprise-grade)
                        RAG pipelines (cutting edge)
                        AI Agents (most demanded skill)
                        Testing AI systems (rare skill)



WEEK 1 — Setup + Backend Core
═══════════════════════════════════════════════════
Day 1  →  AWS Bedrock setup
           • Create IAM user
           • Enable Bedrock model access
           • Make first API call to Claude

Day 2  →  ServiceNow PDI Setup
           • Register + get free instance
           • Understand Table API
           • Fetch + update an incident via Python

Day 3  →  Data Models
           • Pydantic models for Ticket
           • ServiceNow incident schema
           • EnrichmentResult model

Day 4  →  Connectors
           • bedrock_client.py (AWS wrapper)
           • servicenow_client.py (REST wrapper)
           • Test both connections work

Day 5  →  RAG Pipeline Part 1
           • What are embeddings?
           • Convert KB articles to vectors
           • Store in FAISS index

Day 6  →  RAG Pipeline Part 2
           • Search similar tickets
           • Return top N results
           • Feed results to agent

Day 7  →  Enrichment Agent
           • Prompt engineering for Claude
           • Agent analyzes ticket + RAG results
           • Returns structured missing fields

WEEK 2 — Integration + Frontend + Tests
═══════════════════════════════════════════════════
Day 8  →  FastAPI Backend
           • All REST endpoints
           • Enrichment trigger route
           • Health check

Day 9  →  Full Integration
           • Polling service (watch ServiceNow)
           • End-to-end: ServiceNow → Agent → Update back
           • Test full flow manually

Day 10 →  React Frontend Part 1
           • Project setup (Vite + React)
           • Dashboard page
           • Ticket list from API

Day 11 →  React Frontend Part 2
           • Ticket detail page
           • Enrichment checklist display
           • Status badges + updates

Day 12 →  Unit Tests
           • test_agent.py
           • test_rag.py
           • test_models.py

Day 13 →  Integration Tests
           • Mock Bedrock with moto
           • Mock ServiceNow with responses library
           • Test full API flow

Day 14 →  Final Polish
           • Fix bugs
           • Update README
           • Record a small demo
           • Push to GitHub