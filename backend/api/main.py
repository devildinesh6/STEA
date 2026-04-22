# backend/api/main.py
# ============================================================
# FastAPI Application Entry Point
#
# Startup:
#   1. Build KB index (once!)
#   2. Start periodic sync
#   3. Initialize all services
#   4. API ready!
# ============================================================

import logging
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI # type: ignore
from fastapi.middleware.cors import CORSMiddleware # type: ignore
from dotenv import load_dotenv # type: ignore

load_dotenv()

# Setup logging
logging.basicConfig(
    level  = logging.INFO,
    format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


# ─────────────────────────────────────────
# STARTUP + SHUTDOWN
# ─────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manages startup and shutdown of the application.

    Startup:
      → Build KB index from ServiceNow
      → Initialize all services
      → Start background sync

    Shutdown:
      → Stop sync thread
      → Clean up resources
    """
    # ── STARTUP ──────────────────────────
    logger.info("🚀 Starting Ticket Enrichment Agent...")

    from rag.knowledge_base import KnowledgeBase
    from agents.enrichment_agent import EnrichmentAgent
    from services.ticket_service import TicketService
    from services.llm_factory import get_llm_client
    from services.enrichment_service import EnrichmentService
    from services.polling_service import PollingService

    # Step 1 - Build Knowledge Base (once!)
    logger.info("Building Knowledge Base...")
    kb = KnowledgeBase(sync_interval_hours=6)
    kb.build_index()

    # Step 2 - Start periodic sync
    kb.start_periodic_sync()

    # Step 3 - Initialize services
    llm_client      = get_llm_client()
    ticket_service  = TicketService()
    agent           = EnrichmentAgent(knowledge_base=kb)

    # Step 4 - Initialize enrichment + polling services
    enrichment_service  = EnrichmentService(
        enrichment_agent = agent,
        snow_client      = ticket_service.snow_client
    )
    polling_service     = PollingService(
        snow_client        = ticket_service.snow_client,
        enrichment_service = enrichment_service
    )

    # Step 5 - Store in app state (shared across requests)
    app.state.knowledge_base    = kb
    app.state.llm_client        = llm_client
    app.state.ticket_service    = ticket_service
    app.state.enrichment_agent  = agent
    app.state.enrichment_service= enrichment_service
    app.state.polling_service   = polling_service

    # Step 6 - Start polling automatically!
    polling_service.start()

    logger.info("✅ All services ready!")
    logger.info(f"   KB documents : {kb.size}")
    logger.info(f"   Mode         : {os.getenv('APP_MODE', 'development')}")

    yield  # API runs here

    # ── SHUTDOWN ─────────────────────────
    logger.info("Shutting down...")
    kb.stop_periodic_sync()
    polling_service.stop()
    logger.info("✅ Shutdown complete!")


# ─────────────────────────────────────────
# CREATE APP
# ─────────────────────────────────────────

app = FastAPI(
    title       = "Ticket Enrichment Agent",
    description = """
AI-powered support ticket enrichment system.

## Features
* 🤖 **AI Enrichment** - Automatically identifies missing information
* 📚 **RAG Pipeline** - Searches KB articles and historical tickets
* 🔐 **Zero Persistence** - No data stored to disk
* 🎫 **ServiceNow Integration** - Full ITSM integration

## Security
* All data processed in memory only
* ServiceNow = single source of truth
* No vectors or ticket data written to disk
    """,
    version     = "1.0.0",
    lifespan    = lifespan
)

# ─────────────────────────────────────────
# CORS - Allow React frontend
# ─────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins   = ["http://localhost:5173",  # Vite dev server
                       "http://localhost:3000"],  # React dev server
    allow_methods   = ["*"],
    allow_headers   = ["*"],
)

# ─────────────────────────────────────────
# INCLUDE ROUTES
# ─────────────────────────────────────────

from api.routes.tickets import router as tickets_router
from api.routes.health  import router as health_router
from api.routes.polling import router as polling_router
# Suppress uvicorn access logs for health/status endpoints
import logging
logging.getLogger("uvicorn.access").setLevel(logging.WARNING)

app.include_router(tickets_router)
app.include_router(health_router)
app.include_router(polling_router)

# ─────────────────────────────────────────
# ROOT ENDPOINT
# ─────────────────────────────────────────

@app.get("/")
async def root():
    """Welcome endpoint."""
    return {
        "message"   : "🎫 Ticket Enrichment Agent API",
        "version"   : "1.0.0",
        "docs"      : "/docs",
        "health"    : "/health",
        "tickets"   : "/tickets"
    }