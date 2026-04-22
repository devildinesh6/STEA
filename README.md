# 🎫 STEA — Smart Ticket Enrichment Agent

> Zero-Persistence Proactive AI-Powered ITSM Ticket Enrichment

[![Tests](https://img.shields.io/badge/tests-122%20passed-brightgreen)]()
[![Python](https://img.shields.io/badge/python-3.12-blue)]()
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green)]()
[![License](https://img.shields.io/badge/license-MIT-blue)]()

---

## 🚀 What is STEA?

STEA automatically enriches IT support tickets before they reach the support queue — eliminating the back-and-forth communication that plagues modern ITSM workflows.

When a user creates a ticket in ServiceNow, STEA detects it within 60 seconds, analyzes it using a RAG-powered AI pipeline, and posts an intelligent checklist directly back to the ticket — all without any human intervention. Support agents receive complete, information-rich tickets from the start.

---

## 🏗️ Architecture
┌──────────────────────────────────────────────────┐
│                   STEA System                    │
│                                                  │
│  ServiceNow ──→ Polling Service (60s)            │
│                      ↓                           │
│              Enrichment Service                  │
│                      ↓                           │
│         ┌────────────────────────┐               │
│         │    Enrichment Agent    │               │
│         │  ┌──────────────────┐  │               │
│         │  │   RAG Pipeline   │  │               │
│         │  │ FAISS (in-memory)│  │               │
│         │  │ Ollama Embeddings│  │               │
│         │  └──────────────────┘  │               │
│         │  ┌──────────────────┐  │               │
│         │  │   LLM Factory    │  │               │
│         │  │ Dev  → Bedrock   │  │               │
│         │  │ Prod → Ollama    │  │               │
│         │  └──────────────────┘  │               │
│         └────────────────────────┘               │
│                      ↓                           │
│         Checklist posted to ServiceNow ✅       │
└──────────────────────────────────────────────────┘

---

## 🔐 Key Design Decisions

| Decision                  | Implementation         | Benefit                  |
|---------------------------|------------------------|--------------------------|
| Zero Persistence          | FAISS in RAM only      | No data leakage          |
| Ephemeral RAG             | Rebuilt at startup     | Always fresh             |
| LLM Factory               | Dev/Prod switch        | Flexibility              |
| Single Source of Truth    | ServiceNow only        | No sync issues           |
| Startup-Once Index        | Built once, reused     | Near-zero per-ticket cost|
| AI Comment Analysis       | LLM intent detection   | Auto-resolution          |

---

## 🛠️ Tech Stack

| Layer              | Technology                              |
|--------------------|-----------------------------------------|
| AI Engine (Dev)    | AWS Bedrock — Claude 3.5 Sonnet         |
| AI Engine (Prod)   | Ollama — gemma3/llama3 (local)          |
| Embeddings         | Ollama nomic-embed-text:v1.5            |
| Vector Store       | FAISS (in-memory, CPU)                  |
| Knowledge Base     | ServiceNow KB + Resolved Tickets        |
| Backend            | FastAPI (Python 3.12)                   |
| Frontend           | React + Vite                            |
| Data Models        | Pydantic v2                             |
| Ticketing          | ServiceNow PDI (Table API)              |
| Tests              | pytest (122 tests, 100% pass rate)      |

---

## 📁 Project Structure

backend/
├── agents/
│   ├── enrichment_agent.py    ← Core AI logic
│   └── prompt_templates.py    ← LLM prompts
├── rag/
│   ├── embeddings.py          ← Ollama embeddings
│   ├── vector_store.py        ← FAISS in-memory store
│   └── knowledge_base.py      ← KB manager + sync
├── connectors/
│   └── servicenow_client.py   ← ServiceNow Table API
├── services/
│   ├── bedrock_client.py      ← AWS Bedrock wrapper
│   ├── ollama_llm_client.py   ← Ollama LLM wrapper
│   ├── llm_factory.py         ← Dev/Prod LLM switch
│   ├── ticket_service.py      ← Ticket business logic
│   ├── enrichment_service.py  ← Enrichment orchestrator
│   └── polling_service.py     ← ServiceNow watcher
├── api/
│   ├── main.py                ← FastAPI app + lifespan
│   └── routes/
│       ├── tickets.py         ← Ticket endpoints
│       ├── health.py          ← Health check
│       └── polling.py         ← Polling control
├── models/
│   └── ticket.py              ← Pydantic models
├── tests/
│   ├── test_prompt_templates.py
│   ├── test_vector_store.py
│   ├── test_servicenow_client.py
│   ├── test_polling_service.py
│   ├── test_enrichment_agent.py
│   └── test_integration.py
└── run.py                     ← Server entry point
frontend/
├── src/
│   ├── api/client.js          ← API layer
│   ├── pages/
│   │   ├── Dashboard.jsx      ← Ticket management
│   │   └── Stats.jsx          ← Statistics
│   ├── App.jsx                ← Routing + layout
│   └── App.css                ← Global styles
└── index.html

---

## ⚡ Quick Start

**Prerequisites**
- Python 3.12+
- Node.js 18+
- Ollama running locally
- ServiceNow PDI instance
- AWS Account for Bedrock (dev mode only)

**Step 1 — Setup**
cd backend
python -m venv STEA
STEA\Scripts\activate
pip install -r requirements.txt

**Step 2 — Configure Environment**
cp .env.example .env

**Step 3 — Pull Ollama Models**
ollama pull nomic-embed-text:v1.5
ollama pull llama3.2:latest

**Step 4 — Start Backend**
python run.py

**Step 5 — Start Frontend**
cd frontend
npm install
npm run dev

**Step 6 — Open Dashboard**
http://localhost:5173


---

## 🔌 API Endpoints

| Method | Endpoint              | Description          |
|--------|-----------------------|----------------------|
| GET    | /health               | System health check  |
| GET    | /docs                 | Swagger UI           |
| GET    | /tickets/             | List all tickets     |
| POST   | /tickets/             | Create ticket        |
| GET    | /tickets/{id}         | Get ticket           |
| POST   | /tickets/{id}/enrich  | Manual enrich        |
| GET    | /polling/status       | Polling stats        |
| POST   | /polling/start        | Start polling        |
| POST   | /polling/stop         | Stop polling         |
| GET    | /polling/stats        | Full statistics      |

---

## 🧪 Running Tests

All tests
pytest tests/ -v
Specific module
pytest tests/test_enrichment_agent.py -v
With coverage
pytest tests/ --cov=. --cov-report=term


Test Results: 122/122 passed (100%) in 1.53 seconds

---

## 🔐 Security Architecture

Zero-Persistence Design:
- No vectors written to disk
- No ticket data cached
- No embeddings persisted
- ServiceNow = only permanent store
- Memory cleared on server restart
- Local AI option (Ollama) for air-gap deployments

---

## 📊 Research Contributions

1. Zero-Persistence Ephemeral RAG — Novel in-memory RAG architecture with no disk writes
2. Proactive Pre-Queue Enrichment — Ticket enriched before support queue, not after
3. Startup-Once RAG with Incremental Sync — Built once at startup, reused per ticket
4. ITSM as Single Source of Truth — No shadow databases or external caches
5. Hybrid Local-Cloud Privacy Architecture — LLM Factory pattern for dev/prod switching
6. Confidence-Aware Dynamic Checklists — AI-scored enrichment depth per ticket
7. AI Intent Detection for Auto-Resolution — Comment analysis for automatic ticket closure

---

## 👨‍💻 Author

**SURA DINESH VENKATA SAI KARTHIK**
HCLTech — Embedded Hackathon 2026
