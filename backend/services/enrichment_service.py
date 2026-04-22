# backend/services/enrichment_service.py
# ============================================================
# Enrichment Service — Orchestrates full enrichment flow
#
# DESIGN:
#   → Sits between PollingService and EnrichmentAgent
#   → Converts raw ServiceNow data → Ticket object
#   → Sends to EnrichmentAgent for AI analysis
#   → Posts checklist back to ServiceNow
#
# SECURITY:
#   → No ticket data stored to disk
#   → Process and discard pattern
#   → Errors logged but never exposed
# ============================================================

import logging
from datetime import datetime, timezone
from models.ticket import Ticket, TicketStatus
from connectors.servicenow_client import ServiceNowClient

logger = logging.getLogger(__name__)


class EnrichmentService:
    """
    Orchestrates the full enrichment flow.

    Responsibilities:
      → Map ServiceNow raw data → Ticket object
      → Send to EnrichmentAgent for AI analysis
      → Post checklist back to ServiceNow
      → Return success/failure to PollingService

    Design Pattern:
      → Single responsibility
      → Keeps Agent + Polling decoupled
      → Clean error handling
    """

    def __init__(
        self,
        enrichment_agent,
        snow_client      : ServiceNowClient
    ):
        self.enrichment_agent   = enrichment_agent
        self.snow_client        = snow_client
        self.agent              = enrichment_agent

        # Stats tracking
        self.total_enriched     = 0
        self.total_failed       = 0

        logger.info("EnrichmentService initialized!")

    # ─────────────────────────────────────────
    # PUBLIC METHOD (1)
    # ─────────────────────────────────────────

    def enrich(self, snow_ticket: dict) -> bool:
        """
        Full enrichment flow for one ticket.

        Flow:
          1. Map raw ServiceNow dict → Ticket object
          2. Send to EnrichmentAgent (AI analysis)
          3. Post checklist back to ServiceNow
          4. Return True/False to PollingService

        Args:
            snow_ticket: Raw ServiceNow incident dict

        Returns:
            True  → enrichment succeeded
            False → enrichment failed (gracefully)
        """
        number = snow_ticket.get("number", "UNKNOWN")

        try:
            # Step 1 - Map to Ticket object
            ticket = self._map_to_ticket(snow_ticket)
            logger.info(f"Mapped ticket: {number}")

            # Step 2 - Run AI enrichment
            result = self.enrichment_agent.enrich_ticket(ticket)

            if not result:
                logger.warning(f"No result for {number}")
                self.total_failed += 1
                return False

            # Step 3 - Post results back to ServiceNow
            ticket.enrichment_result = result
            success = self._post_results(ticket)

            if success:
                self.total_enriched += 1
                logger.info(f"✅ Enrichment complete: {number}")
            else:
                self.total_failed += 1
                logger.warning(f"⚠️ Post failed: {number}")

            return success

        except Exception as e:
            self.total_failed += 1
            logger.error(f"Enrichment error on {number}: {e}")
            return False

    # ─────────────────────────────────────────
    # PRIVATE METHODS (2)
    # ─────────────────────────────────────────

    def _map_to_ticket(self, snow_ticket: dict) -> Ticket:
        """
        Convert raw ServiceNow incident dict
        into our Ticket object.

        Why needed?
          → EnrichmentAgent expects Ticket object
          → ServiceNow returns raw dict
          → This bridges the gap cleanly

        Args:
            snow_ticket: Raw ServiceNow incident dict

        Returns:
            Ticket object ready for enrichment
        """
        # Map priority (ServiceNow string → int)
        priority_map = {
            "1": 1,  # Critical
            "2": 2,  # High
            "3": 3,  # Moderate
            "4": 4,  # Low
        }
        raw_priority = snow_ticket.get("priority", "3")
        # Handle nested dict (ServiceNow sometimes returns
        # {"value": "3", "display_value": "Moderate"})
        if isinstance(raw_priority, dict):
            raw_priority = raw_priority.get("value", "3")

        # Fix category - map unknown values to 'other'
        valid_categories = {
            "software", "hardware", "network",
            "access", "performance", "other"
        }
        raw_category = snow_ticket.get("category", "other")
        if isinstance(raw_category, dict):
            raw_category = raw_category.get("value", "other")
        category = raw_category if raw_category in valid_categories else "other"

        # Fix description - ensure minimum 10 characters
        description = snow_ticket.get("description", "") or ""
        if len(description.strip()) < 10:
            description = f"No description provided for ticket {snow_ticket.get('number', '')}"

        return Ticket(
            title           = snow_ticket.get(
                                "short_description", ""
                              ),
            description     = description,
            category        = category,
            priority        = str(priority_map.get(
                                str(raw_priority), 3
                              )),
            status          = TicketStatus.NEW,
            snow_sys_id     = snow_ticket.get("sys_id"),
            snow_number     = snow_ticket.get("number"),
            created_at      = datetime.now(timezone.utc)
        )

    def _post_results(self, ticket: Ticket) -> bool:
        """
        Post enrichment checklist back to ServiceNow.

        What gets posted:
          → Work notes = AI generated checklist
          → State = On Hold (3)
          → Hold reason = Awaiting User Info (4)

        Args:
            ticket: Enriched Ticket with result

        Returns:
            True  → posted successfully
            False → post failed
        """
        if not ticket.snow_sys_id:
            logger.warning(
                f"No sys_id for {ticket.snow_number}"
            )
            return False

        if not ticket.enrichment_result:
            logger.warning(
                f"No enrichment result for {ticket.snow_number}"
            )
            return False

        try:
            self.snow_client.add_enrichment_checklist(
                sys_id            = ticket.snow_sys_id,
                checklist_message = ticket.enrichment_result.checklist_message
            )
            logger.info(
                f"Posted to ServiceNow: {ticket.snow_number}"
            )
            return True

        except Exception as e:
            logger.error(
                f"Failed to post to ServiceNow "
                f"{ticket.snow_number}: {e}"
            )
            return False