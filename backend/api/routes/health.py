# backend/api/routes/health.py
# ============================================================
# Health Check Endpoint
# ============================================================

from fastapi import APIRouter # type: ignore
from models.ticket import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check(
    bedrock_client = None,
    knowledge_base = None,
    ticket_service = None
):
    """
    System health check endpoint.
    Called by:
      → Frontend status bar
      → Load balancers
      → Monitoring tools
      → CI/CD pipelines
    """
    # These will be injected via app state
    from api.main import app

    kb      = getattr(app.state, "knowledge_base", None)
    tickets = getattr(app.state, "ticket_service", None)
    llm     = getattr(app.state, "llm_client", None)

    # Check Bedrock/Ollama
    bedrock_ok = False
    if llm:
        try:
            bedrock_ok = llm.health_check()
        except Exception:
            bedrock_ok = False

    # Check KB
    kb_size = kb.size if kb else 0

    # Check tickets
    total_tickets = tickets.count if tickets else 0

    return HealthResponse(
        status          = "healthy" if bedrock_ok else "degraded",
        bedrock_connected= bedrock_ok,
        rag_index_size  = kb_size,
        total_tickets   = total_tickets
    )