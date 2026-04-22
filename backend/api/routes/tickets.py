# backend/api/routes/tickets.py
# ============================================================
# Ticket API Endpoints
# ============================================================

import logging
from fastapi import APIRouter, HTTPException, BackgroundTasks # type: ignore
from models.ticket import (
    Ticket, TicketCreate, TicketUpdate,
    TicketStatus, UserResponse
)

router = APIRouter(prefix="/tickets", tags=["tickets"])
logger = logging.getLogger(__name__)


def get_services():
    """Get shared services from app state."""
    from api.main import app
    return (
        app.state.ticket_service,
        app.state.enrichment_agent
    )


# ─────────────────────────────────────────
# CREATE TICKET
# ─────────────────────────────────────────

@router.post("/", response_model=Ticket)
async def create_ticket(
    ticket_data      : TicketCreate,
    background_tasks : BackgroundTasks
):
    """
    Create a new ticket and auto-trigger enrichment.

    Flow:
      1. Create ticket in memory + ServiceNow
      2. Return ticket immediately (fast!)
      3. Enrichment runs in background
         (user doesn't wait for AI!)
    """
    ticket_service, enrichment_agent = get_services()

    # Create ticket
    ticket = ticket_service.create_ticket(ticket_data)

    # Trigger enrichment in background
    # User gets response immediately!
    background_tasks.add_task(
        _run_enrichment,
        ticket          = ticket,
        ticket_service  = ticket_service,
        enrichment_agent= enrichment_agent
    )

    logger.info(f"Ticket created: {ticket.id}")
    return ticket


# ─────────────────────────────────────────
# LIST TICKETS
# ─────────────────────────────────────────

@router.get("/", response_model=list[Ticket])
async def list_tickets(limit: int = 50):
    """Get all tickets (newest first)."""
    ticket_service, _ = get_services()
    return ticket_service.get_all_tickets(limit=limit)


# ─────────────────────────────────────────
# GET SINGLE TICKET
# ─────────────────────────────────────────

@router.get("/{ticket_id}", response_model=Ticket)
async def get_ticket(ticket_id: str):
    """Get a single ticket by ID."""
    ticket_service, _ = get_services()
    ticket = ticket_service.get_ticket(ticket_id)

    if not ticket:
        raise HTTPException(
            status_code = 404,
            detail      = f"Ticket {ticket_id} not found"
        )
    return ticket


# ─────────────────────────────────────────
# MANUAL ENRICHMENT TRIGGER
# ─────────────────────────────────────────

@router.post("/{ticket_id}/enrich", response_model=Ticket)
async def enrich_ticket(ticket_id: str):
    """
    Manually trigger enrichment for a ticket.
    Used when auto-enrichment needs to be re-run.
    """
    ticket_service, enrichment_agent = get_services()
    ticket = ticket_service.get_ticket(ticket_id)

    if not ticket:
        raise HTTPException(
            status_code = 404,
            detail      = f"Ticket {ticket_id} not found"
        )

    # Run enrichment synchronously this time
    # (user waits for result)
    try:
        result = enrichment_agent.enrich_ticket(ticket)
        ticket.enrichment_result = result
        ticket.status = TicketStatus.AWAITING_USER_INPUT
        ticket.is_enriched = True

        # Update ServiceNow
        ticket_service.update_servicenow_with_enrichment(ticket)

        return ticket

    except Exception as e:
        raise HTTPException(
            status_code = 500,
            detail      = f"Enrichment failed: {str(e)}"
        )


# ─────────────────────────────────────────
# USER RESPONSE TO CHECKLIST
# ─────────────────────────────────────────

@router.post("/{ticket_id}/respond", response_model=Ticket)
async def submit_response(
    ticket_id   : str,
    user_response: UserResponse
):
    """
    User submits missing information.
    Updates ticket and reassigns to support.
    """
    ticket_service, _ = get_services()
    ticket = ticket_service.get_ticket(ticket_id)

    if not ticket:
        raise HTTPException(
            status_code = 404,
            detail      = f"Ticket {ticket_id} not found"
        )

    # Add user responses to ticket
    ticket.user_responses.append(user_response)
    ticket.additional_info = str(user_response.responses)
    ticket.status          = TicketStatus.ENRICHED
    ticket.is_enriched     = True

    # Update ServiceNow - mark as enriched
    if ticket.snow_sys_id:
        ticket_service.snow_client.mark_enriched(
            ticket.snow_sys_id
        )

    return ticket


# ─────────────────────────────────────────
# FETCH FROM SERVICENOW
# ─────────────────────────────────────────

@router.get(
    "/servicenow/{snow_number}",
    response_model=Ticket
)
async def get_from_servicenow(snow_number: str):
    """Fetch a ticket directly from ServiceNow."""
    ticket_service, _ = get_services()
    ticket = ticket_service.fetch_from_servicenow(snow_number)

    if not ticket:
        raise HTTPException(
            status_code = 404,
            detail      = f"Ticket {snow_number} not found in ServiceNow"
        )
    return ticket


# ─────────────────────────────────────────
# BACKGROUND TASK
# ─────────────────────────────────────────

async def _run_enrichment(
    ticket,
    ticket_service,
    enrichment_agent
):
    """
    Background enrichment task.
    Runs AFTER ticket creation response is sent.

    Why background?
      → User gets instant response
      → AI enrichment takes 2-4 seconds
      → Better user experience!
    """
    try:
        logger.info(
            f"Background enrichment: {ticket.id}"
        )

        # Run enrichment
        result         = enrichment_agent.enrich_ticket(ticket)
        ticket.enrichment_result = result
        ticket.status  = TicketStatus.AWAITING_USER_INPUT
        ticket.is_enriched = True

        # Update ServiceNow
        ticket_service.update_servicenow_with_enrichment(ticket)

        logger.info(
            f"Background enrichment done: {ticket.id}"
        )

    except Exception as e:
        logger.error(f"Background enrichment failed: {e}")
        ticket.status = TicketStatus.NEW