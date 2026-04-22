# backend/api/routes/polling.py
# ============================================================
# Polling Control Endpoints
#
# Endpoints:
#   POST /polling/start  → Start polling ServiceNow
#   POST /polling/stop   → Stop polling
#   GET  /polling/status → Current polling stats
#   GET  /stats          → Overall enrichment stats
# ============================================================

import logging
from fastapi import APIRouter, HTTPException # type: ignore

router = APIRouter(prefix="/polling", tags=["polling"])
logger = logging.getLogger(__name__)


def get_services():
    """Get shared services from app state."""
    from api.main import app
    return (
        app.state.polling_service,
        app.state.enrichment_service
    )


# ─────────────────────────────────────────
# START POLLING
# ─────────────────────────────────────────

@router.post("/start")
async def start_polling():
    """
    Start polling ServiceNow for new tickets.

    Use cases:
      → Resume after manual stop
      → Testing purposes
      → After server restart (auto-called)
    """
    polling_service, _ = get_services()

    if polling_service.is_running:
        return {
            "message"  : "Polling already running!",
            "status"   : "running",
            "interval" : polling_service.poll_interval
        }

    polling_service.start()

    return {
        "message"  : "✅ Polling started!",
        "status"   : "running",
        "interval" : polling_service.poll_interval
    }


# ─────────────────────────────────────────
# STOP POLLING
# ─────────────────────────────────────────

@router.post("/stop")
async def stop_polling():
    """
    Stop polling ServiceNow.

    Use cases:
      → Pause during maintenance
      → Testing purposes
      → Demo control
    """
    polling_service, _ = get_services()

    if not polling_service.is_running:
        return {
            "message" : "Polling already stopped!",
            "status"  : "stopped"
        }

    polling_service.stop()

    return {
        "message" : "⏹️  Polling stopped!",
        "status"  : "stopped"
    }


# ─────────────────────────────────────────
# POLLING STATUS
# ─────────────────────────────────────────

@router.get("/status")
async def polling_status():
    """
    Get current polling status and stats.

    Use cases:
      → Frontend status bar
      → Monitoring dashboard
      → Health checks
    """
    polling_service, _ = get_services()

    return polling_service.get_status()


# ─────────────────────────────────────────
# OVERALL STATS
# ─────────────────────────────────────────

@router.get("/stats", tags=["stats"])
async def get_stats():
    """
    Get overall enrichment statistics.

    Use cases:
      → Research paper data
      → Demo dashboard
      → Performance monitoring

    Returns combined stats from:
      → PollingService  (tickets found)
      → EnrichmentService (tickets enriched)
    """
    polling_service, enrichment_service = get_services()

    polling_stats    = polling_service.get_status()
    total_enriched   = enrichment_service.total_enriched
    total_failed     = enrichment_service.total_failed
    total_attempted  = total_enriched + total_failed

    # Calculate success rate
    success_rate = (
        round((total_enriched / total_attempted) * 100, 1)
        if total_attempted > 0
        else 0.0
    )

    return {
        "polling"        : polling_stats,
        "enrichment"     : {
            "total_enriched"  : total_enriched,
            "total_failed"    : total_failed,
            "total_attempted" : total_attempted,
            "success_rate"    : f"{success_rate}%"
        },
        "storage"        : "in-memory-only",
        "disk_writes"    : 0
    }