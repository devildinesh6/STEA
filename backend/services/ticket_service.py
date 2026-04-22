# backend/services/ticket_service.py
# ============================================================
# Ticket Service — Business Logic Layer
#
# Handles all ticket operations:
#   → In-memory ticket storage (no disk!)
#   → ServiceNow integration
#   → Enrichment triggering
# ============================================================

import logging
from datetime import datetime, timezone
from typing import Optional
from models.ticket import (
    Ticket, TicketCreate, TicketUpdate,
    TicketStatus, ServiceNowIncident
)
from connectors.servicenow_client import ServiceNowClient

logger = logging.getLogger(__name__)


class TicketService:
    """
    Manages ticket operations.

    Storage:
      → In-memory dictionary (no disk!)
      → ServiceNow as source of truth
      → Our store = processing cache only

    Security:
      → No data written to disk
      → ServiceNow = only permanent store
    """

    def __init__(self):
        # In-memory ticket store
        # Key   = ticket ID
        # Value = Ticket object
        self._tickets       : dict[str, Ticket] = {}
        self.snow_client    = ServiceNowClient()
        logger.info("TicketService initialized!")

    # ─────────────────────────────────────────
    # CREATE
    # ─────────────────────────────────────────

    def create_ticket(self, ticket_data: TicketCreate) -> Ticket:
        """
        Create a new ticket.
        Stores in memory + creates in ServiceNow.

        Args:
            ticket_data: TicketCreate payload

        Returns:
            Created Ticket object
        """
        # Create ticket object
        ticket = Ticket(
            title       = ticket_data.title,
            description = ticket_data.description,
            category    = ticket_data.category,
            priority    = ticket_data.priority,
            caller_email= ticket_data.caller_email,
            application = ticket_data.application,
            error_code  = ticket_data.error_code,
            attachments = ticket_data.attachments,
            tags        = ticket_data.tags,
            status      = TicketStatus.NEW
        )

        # Create in ServiceNow
        try:
            snow_result = self.snow_client.create_incident(
                title       = ticket.title,
                description = ticket.description,
                priority    = int(ticket.priority)
                              if ticket.priority else 3
            )
            ticket.snow_sys_id = snow_result.get("sys_id")
            ticket.snow_number = snow_result.get("number")
            logger.info(
                f"Created ServiceNow incident: {ticket.snow_number}"
            )
        except Exception as e:
            logger.warning(f"ServiceNow creation failed: {e}")

        # Store in memory
        self._tickets[ticket.id] = ticket
        logger.info(f"Ticket created: {ticket.id}")
        return ticket

    # ─────────────────────────────────────────
    # READ
    # ─────────────────────────────────────────

    def get_ticket(self, ticket_id: str) -> Optional[Ticket]:
        """Get ticket by ID from memory."""
        return self._tickets.get(ticket_id)

    def get_all_tickets(self, limit: int = 50) -> list[Ticket]:
        """Get all tickets from memory."""
        tickets = list(self._tickets.values())
        # Sort by created_at descending (newest first)
        tickets.sort(key=lambda t: t.created_at, reverse=True)
        return tickets[:limit]

    def get_ticket_by_snow_number(
        self, snow_number: str
    ) -> Optional[Ticket]:
        """Find ticket by ServiceNow number."""
        for ticket in self._tickets.values():
            if ticket.snow_number == snow_number:
                return ticket
        return None

    # ─────────────────────────────────────────
    # UPDATE
    # ─────────────────────────────────────────

    def update_ticket(
        self,
        ticket_id   : str,
        update_data : TicketUpdate
    ) -> Optional[Ticket]:
        """Update ticket in memory."""
        ticket = self._tickets.get(ticket_id)
        if not ticket:
            return None

        # Update only provided fields
        update_dict = update_data.dict(exclude_none=True)
        for field, value in update_dict.items():
            if hasattr(ticket, field):
                setattr(ticket, field, value)

        ticket.updated_at = datetime.now(timezone.utc)
        self._tickets[ticket_id] = ticket
        return ticket

    def update_ticket_status(
        self,
        ticket_id: str,
        status   : TicketStatus
    ) -> Optional[Ticket]:
        """Update ticket status."""
        ticket = self._tickets.get(ticket_id)
        if not ticket:
            return None

        ticket.status     = status
        ticket.updated_at = datetime.now(timezone.utc)

        if status == TicketStatus.RESOLVED:
            ticket.resolved_at = datetime.now(timezone.utc)

        self._tickets[ticket_id] = ticket
        return ticket

    # ─────────────────────────────────────────
    # SERVICENOW SYNC
    # ─────────────────────────────────────────

    def fetch_from_servicenow(
        self, snow_number: str
    ) -> Optional[Ticket]:
        """
        Fetch ticket from ServiceNow and store in memory.
        Used when polling for new tickets.
        """
        try:
            # Search by ticket number
            incidents = self.snow_client.get_incidents(
                limit = 1,
                query = f"number={snow_number}"
            )

            if not incidents:
                return None

            # Map ServiceNow incident to our Ticket
            snow_incident = ServiceNowIncident(
                **incidents[0]
            )
            ticket = snow_incident.to_ticket()

            # Store in memory
            self._tickets[ticket.id] = ticket
            return ticket

        except Exception as e:
            logger.error(f"ServiceNow fetch failed: {e}")
            return None

    def update_servicenow_with_enrichment(
        self,
        ticket: Ticket
    ) -> bool:
        """
        Post enrichment checklist back to ServiceNow.
        Updates work notes + changes state.
        """
        if not ticket.snow_sys_id:
            logger.warning("No ServiceNow sys_id found!")
            return False

        if not ticket.enrichment_result:
            logger.warning("No enrichment result found!")
            return False

        try:
            self.snow_client.add_enrichment_checklist(
                sys_id           = ticket.snow_sys_id,
                checklist_message= ticket.enrichment_result.checklist_message
            )
            logger.info(
                f"Updated ServiceNow: {ticket.snow_number}"
            )
            return True

        except Exception as e:
            logger.error(f"ServiceNow update failed: {e}")
            return False

    @property
    def count(self) -> int:
        """Total tickets in memory."""
        return len(self._tickets)