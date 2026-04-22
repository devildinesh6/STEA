# backend/services/polling_service.py
# ============================================================
# Polling Service — Auto-watches ServiceNow for new tickets
#
# DESIGN:
#   → Runs background thread (like KB sync)
#   → Checks ServiceNow every 60 seconds
#   → Finds NEW tickets (state=1)
#   → Sends each to EnrichmentService
#   → Tracks processed tickets in memory (no disk!)
#
# SECURITY:
#   → No ticket data stored to disk
#   → Processed IDs = in-memory set only
#   → Resets cleanly on server restart
# ============================================================

import logging
import threading
import time
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


class PollingService:
    """
    Watches ServiceNow for new tickets and
    triggers enrichment automatically.

    Design:
      → Background thread (non-blocking)
      → 60 second poll interval
      → In-memory processed ID tracking
      → Auto-starts with server
    """

    def __init__(
        self,
        snow_client,
        enrichment_service,
        poll_interval=60,
        max_per_cycle=10
    ):
        self.snow_client        = snow_client
        self.enrichment_service = enrichment_service
        self.poll_interval      = poll_interval
        self.max_per_cycle      = max_per_cycle

        # In-memory tracking (no disk!)
        self._processed_ids     = set()
        self._checked_comments  = set()  
        self._stop_polling      = False
        self._poll_thread       = None

        # Stats for monitoring
        self.total_processed    = 0
        self.total_failed       = 0
        self.last_poll_time     = None
        self.started_at         = None
        self.is_running         = False

        logger.info("PollingService initialized!")

    # ─────────────────────────────────────────
    # PUBLIC METHODS (3)
    # ─────────────────────────────────────────

    def start(self):
        """
        Start background polling thread.
        Called once at server startup.

        Why background thread?
          → Doesn't block main API
          → Tickets keep processing
          → Runs silently in background
        """
        if self._poll_thread and self._poll_thread.is_alive():
            logger.info("Polling already running!")
            return

        self._stop_polling  = False
        self.started_at     = datetime.now(timezone.utc)
        self.is_running     = True

        self._poll_thread   = threading.Thread(
            target  = self._poll_loop,
            daemon  = True  # Stops when server stops
        )
        self._poll_thread.start()

        print(f"🔍 Polling started! Checking every {self.poll_interval}s")
        logger.info(
            f"Polling started (interval={self.poll_interval}s)"
        )

    def stop(self):
        """
        Stop background polling thread.
        Called on server shutdown or via API.
        """
        self._stop_polling  = True
        self.is_running     = False

        print("⏹️  Polling stopped!")
        logger.info("Polling stopped!")

    def get_status(self):
        """
        Returns current polling stats.
        Used by GET /polling/status endpoint.

        Returns:
            dict with polling stats
        """
        return {
            "is_running"        : self.is_running,
            "poll_interval_sec" : self.poll_interval,
            "total_processed"   : self.total_processed,
            "total_failed"      : self.total_failed,
            "processed_this_session": len(self._processed_ids),
            "last_poll_time"    : self.last_poll_time.isoformat()
                                  if self.last_poll_time else None,
            "started_at"        : self.started_at.isoformat()
                                  if self.started_at else None,
            "storage"           : "in-memory-only"
        }

    # ─────────────────────────────────────────
    # PRIVATE METHODS (2)
    # ─────────────────────────────────────────

    def _poll_loop(self):
        """
        Core polling loop — runs every 60 seconds.

        Flow each cycle:
          1. Fetch new tickets from ServiceNow
          2. Filter already-processed ones
          3. Send each new ticket for enrichment
          4. Wait for next cycle
        """
        logger.info("Poll loop started!")

        while not self._stop_polling:
            try:
                self.last_poll_time = datetime.now(timezone.utc)
                poll_time = self.last_poll_time.strftime("%H:%M:%S")

                logger.info(f"Polling ServiceNow... ({poll_time})")

                # Fetch new tickets (state=1)
                new_tickets = self.snow_client.get_new_incidents(
                    limit=self.max_per_cycle
                )

                # Filter already processed
                unprocessed = [
                    t for t in new_tickets
                    if t.get("sys_id") not in self._processed_ids
                ]

                if unprocessed:
                    print(
                        f"\n🎫 Found {len(unprocessed)} new ticket(s) "
                        f"at {poll_time}"
                    )
                    # Process each ticket
                    for ticket in unprocessed:
                        if self._stop_polling:
                            break
                        self._process_ticket(ticket)
                else:
                    logger.info("No new tickets found.")

                # Check On Hold tickets for user responses
                self._check_user_responses()

            except Exception as e:
                logger.error(f"Poll cycle failed: {e}")
                print(f"⚠️  Poll cycle error: {e}")

            # Wait for next cycle
            time.sleep(self.poll_interval)

    def _process_ticket(self, snow_ticket):
        """
        Process a single ServiceNow ticket.

        Flow:
          1. Mark as processing (prevent duplicates)
          2. Send to EnrichmentService
          3. Post checklist back to ServiceNow
          4. Update stats

        Error isolation:
          → One ticket failure never stops others
          → Logs error + continues to next ticket

        Args:
            snow_ticket: Raw ServiceNow incident dict
        """
        sys_id  = snow_ticket.get("sys_id")
        number  = snow_ticket.get("number")
        title   = snow_ticket.get("short_description", "No title")

        # Mark immediately to prevent double processing
        # Even if enrichment fails, we don't retry
        # (prevents ServiceNow API spam)
        self._processed_ids.add(sys_id)

        try:
            print(f"   ⚙️  Processing: {number} — {title}")
            logger.info(f"Processing ticket: {number}")

            # Send to EnrichmentService (File 2)
            success = self.enrichment_service.enrich(snow_ticket)

            if success:
                self.total_processed += 1
                print(f"   ✅ Enriched: {number}")
                logger.info(f"Enriched: {number}")
            else:
                self.total_failed += 1
                print(f"   ⚠️  Enrichment failed: {number}")
                logger.warning(f"Enrichment failed: {number}")

        except Exception as e:
            self.total_failed += 1
            logger.error(f"Failed to process {number}: {e}")
            print(f"   ❌ Error on {number}: {e}")

    def _check_user_responses(self):
        """
        Check all On Hold tickets for user responses.
        Called every poll cycle after new ticket check.

        Flow:
          1. Fetch all On Hold tickets (state=3)
          2. For each ticket check comments
          3. If user said "done/fixed/resolved" → auto-resolve
        """
        try:
            on_hold_tickets = self.snow_client.get_on_hold_incidents(
                limit=20
            )

            if not on_hold_tickets:
                return

            logger.info(
                f"Checking {len(on_hold_tickets)} "
                f"On Hold tickets for responses..."
            )

            for ticket in on_hold_tickets:
                if self._stop_polling:
                    break

                sys_id = ticket.get("sys_id")
                number = ticket.get("number")

                # Get comments from this ticket
                comments = self.snow_client.get_ticket_comments(
                    sys_id
                )

                if not comments:
                    continue

                # Get ticket title for context
                ticket_title = ticket.get(
                    "short_description", "IT Support Ticket"
                )

                # Check if any comment indicates resolution
                for comment in comments:
                    comment_text = comment.get("value", "")

                    if not comment_text:
                        continue

                    # Build unique key for this comment
                    # sys_id + first 50 chars of comment
                    comment_key = f"{sys_id}:{comment_text[:50]}"

                    # Skip already analyzed comments
                    if comment_key in self._checked_comments:
                        continue

                    # Mark as checked immediately
                    self._checked_comments.add(comment_key)

                    print(
                        f"\n🔍 Analyzing comment on {number}:"
                        f"\n   '{comment_text[:80]}'"
                    )

                    # Use AI to analyze comment intent
                    should_resolve = (
                        self.enrichment_service.agent.analyze_comment(
                            comment_text = comment_text,
                            ticket_title = ticket_title
                        )
                    )

                    if should_resolve:
                        print(f"\n✅ Auto-resolving: {number}")
                        logger.info(f"Auto-resolving: {number}")
                        self.snow_client.resolve_incident(
                            sys_id          = sys_id,
                            resolution_note = comment_text
                        )
                        self.total_processed += 1
                        break

        except Exception as e:
            logger.error(f"Response check failed: {e}")

    