# backend/agents/enrichment_agent.py
# ============================================================
# Enrichment Agent — Core AI Logic
#
# This is the HEART of the entire project!
#
# Flow:
#   1. Receive ticket
#   2. Search RAG (knowledge base)
#   3. Call LLM with ticket + context
#   4. Parse structured response
#   5. Format checklist message
#   6. Return EnrichmentResult
# ============================================================

import logging
import time
from datetime import datetime, timezone
from agents.prompt_templates import PromptTemplates # type: ignore
from models.ticket import (
    Ticket,
    EnrichmentResult,
    MissingInfoItem,
    TicketPriority
)
from rag.knowledge_base import KnowledgeBase
from services.llm_factory import get_llm_client

logger = logging.getLogger(__name__)


class EnrichmentAgent:
    """
    AI-powered ticket enrichment agent.

    Responsibilities:
      → Analyze incoming tickets
      → Search knowledge base for context
      → Identify missing information
      → Generate user-friendly checklists
      → Return structured EnrichmentResult

    Security:
      → No data stored to disk
      → Uses ephemeral in-memory KB
      → LLM selected by APP_MODE
        Dev  = Bedrock (Claude 3.5)
        Prod = Ollama (gemma3:1b)
    """

    def __init__(self, knowledge_base: KnowledgeBase):
        """
        Initialize agent with shared knowledge base.

        Args:
            knowledge_base: Pre-built KnowledgeBase instance
                           (built once at startup, shared)
        """
        self.kb     = knowledge_base
        self.llm    = get_llm_client()
        self.prompts= PromptTemplates()
        logger.info("EnrichmentAgent initialized!")

    # ─────────────────────────────────────────
    # MAIN METHOD
    # ─────────────────────────────────────────

    def enrich_ticket(self, ticket: Ticket) -> EnrichmentResult:
        """
        Main enrichment method.
        Called for each new ticket.

        Args:
            ticket: Ticket object to analyze

        Returns:
            EnrichmentResult with missing fields
            and checklist message

        Performance:
          → KB search    : ~100ms
          → LLM call     : 1-3 seconds
          → Total        : ~2-4 seconds per ticket
        """
        logger.info(f"Enriching ticket: {ticket.snow_number}")
        start_time = time.time()

        print(f"\n🤖 Enriching ticket: {ticket.snow_number}")
        print(f"   Title: {ticket.title[:60]}...")

        try:
            # Step 1 - Search knowledge base
            print("   Step 1: Searching knowledge base...")
            kb_context, similar_tickets = self._search_context(
                ticket
            )
            print(f"   Found {len(kb_context)} KB docs, "
                  f"{len(similar_tickets)} similar tickets")

            # Step 2 - Build prompt
            print("   Step 2: Building prompt...")
            prompt = PromptTemplates.enrichment_prompt(
                ticket          = ticket.dict(),
                kb_context      = kb_context,
                similar_tickets = similar_tickets
            )

            # Step 3 - Call LLM
            print("   Step 3: Calling LLM...")
            raw_result = self.llm.invoke_json(
                prompt        = prompt,
                system_prompt = PromptTemplates.ENRICHMENT_SYSTEM_PROMPT,
                max_tokens    = 1500
            )

            # Step 4 - Parse result
            print("   Step 4: Parsing result...")
            enrichment_result = self._parse_llm_result(
                raw_result, ticket
            )

            # Step 5 - Format checklist message
            # Step 5 - Use LLM generated message directly
            print("   Step 5: Using AI generated message...")
            enrichment_result.checklist_message = (
                raw_result.get("checklist_message", "") or
                PromptTemplates.format_checklist_message(
                    ticket_number  = ticket.snow_number or ticket.id,
                    missing_fields = [
                        f.dict() for f in
                        enrichment_result.missing_fields
                    ],
                    agent_notes    = enrichment_result.enrichment_notes
                )
            )

            elapsed = round(time.time() - start_time, 2)
            print(f"   ✅ Enriched in {elapsed}s!")
            print(f"   Missing fields : "
                  f"{len(enrichment_result.missing_fields)}")
            print(f"   Confidence     : "
                  f"{enrichment_result.confidence_score}")

            return enrichment_result

        except Exception as e:
            logger.error(f"Enrichment failed: {e}")
            print(f"   ❌ Enrichment failed: {e}")

            # Return safe fallback result
            return self._fallback_result(ticket, str(e))
        
    def analyze_comment(self, comment_text, ticket_title) -> bool:
        """
        Analyze user comment to detect if ticket
        should be resolved/closed.

        Uses same LLM as enrichment (dev=Bedrock, prod=Ollama)
        Simple YES/NO decision based on comment intent.

        Args:
            comment_text : User comment from ServiceNow
            ticket_title : Original ticket title for context

        Returns:
            True  → resolve the ticket
            False → keep ticket open
        """
        try:
            prompt = PromptTemplates.comment_analysis_prompt(
                comment_text = comment_text,
                ticket_title = ticket_title
            )

            result = self.llm.invoke_json(
                prompt     = prompt,
                max_tokens = 200  # Simple YES/NO — small response
            )

            should_resolve = result.get("should_resolve", False)
            reason         = result.get("reason", "")
            confidence     = result.get("confidence", 0.0)

            logger.info(
                f"Comment analysis: resolve={should_resolve} "
                f"confidence={confidence} reason={reason}"
            )

            # Only resolve if confidence is high enough
            if should_resolve and confidence >= 0.7:
                print(f"   🤖 AI decision: RESOLVE (confidence={confidence})")
                print(f"   📝 Reason: {reason}")
                return True
            elif should_resolve and confidence < 0.7:
                print(f"   🤖 AI decision: UNCERTAIN (confidence={confidence}) — keeping open")
                return False
            else:
                print(f"   🤖 AI decision: KEEP OPEN")
                print(f"   📝 Reason: {reason}")
                return False

        except Exception as e:
            logger.error(f"Comment analysis failed: {e}")
            # Default to NOT resolving on error (safe)
            return False

    # ─────────────────────────────────────────
    # STEP 1 - Search Knowledge Base
    # ─────────────────────────────────────────

    def _search_context(self, ticket: Ticket):
        """
        Search knowledge base for relevant context.

        Searches using ticket title + description
        Returns KB articles and similar tickets separately.

        Args:
            ticket: Ticket to search for

        Returns:
            kb_context      : list of KB article texts
            similar_tickets : list of similar ticket texts
        """
        # Build search query from ticket
        search_query = f"{ticket.title} {ticket.description}"

        # Search knowledge base — get more results
        all_results = self.kb.search_with_metadata(
            search_query,
            top_k=10  # Get more, filter later
        )

        # Separate KB articles from resolved tickets
        kb_context      = []
        similar_tickets = []

        for result in all_results:
            doc_type = result["metadata"].get("type", "")
            text     = result["text"]
            score    = result["score"]

            # Lower threshold — include more relevant docs
            # IndexFlatIP scores: higher = more similar
            if score < 0.1:
                continue

            if doc_type == "kb_article":
                kb_context.append(text)
            elif doc_type == "resolved_ticket":
                similar_tickets.append(text)

        logger.info(
            f"RAG results: {len(kb_context)} KB articles, "
            f"{len(similar_tickets)} similar tickets "
            f"(threshold=0.1)"
        )

        return kb_context[:5], similar_tickets[:3]

    # ─────────────────────────────────────────
    # STEP 4 - Parse LLM Result
    # ─────────────────────────────────────────

    def _parse_llm_result(
        self,
        raw_result: dict,
        ticket: Ticket
    ) -> EnrichmentResult:
        """
        Parse LLM JSON response into EnrichmentResult model.

        Args:
            raw_result: Raw JSON dict from LLM
            ticket    : Original ticket

        Returns:
            EnrichmentResult model
        """
        # Parse missing fields
        missing_fields = []
        for field_data in raw_result.get("missing_fields", []):
            try:
                missing_fields.append(MissingInfoItem(
                    field        = field_data.get("field", ""),
                    description  = field_data.get("description", ""),
                    instructions = field_data.get("instructions", ""),
                    required     = field_data.get("required", True),
                    example      = field_data.get("example")
                ))
            except Exception as e:
                logger.warning(f"Skipping invalid field: {e}")
                continue

        # Parse priority
        priority_value = raw_result.get("suggested_priority", "3")
        try:
            suggested_priority = TicketPriority(str(priority_value))
        except Exception:
            suggested_priority = TicketPriority.MODERATE

        # Parse confidence score
        confidence = float(
            raw_result.get("confidence_score", 0.7)
        )
        # Clamp between 0 and 1
        confidence = max(0.0, min(1.0, confidence))

        return EnrichmentResult(
            ticket_id          = ticket.id,
            missing_fields     = missing_fields,
            checklist_message  = "",  # filled in Step 5
            confidence_score   = confidence,
            suggested_priority = suggested_priority,
            enrichment_notes   = raw_result.get(
                "enrichment_notes", ""
            ),
            created_at         = datetime.now(timezone.utc)
        )

    # ─────────────────────────────────────────
    # FALLBACK - When enrichment fails
    # ─────────────────────────────────────────

    def _fallback_result(
        self,
        ticket: Ticket,
        error: str
    ) -> EnrichmentResult:
        """
        Returns a safe fallback result when
        enrichment fails for any reason.

        Why fallback?
          → LLM might timeout
          → JSON might be unparseable
          → Network issues
          → Never fail silently!
        """
        fallback_fields = [
            MissingInfoItem(
                field        = "application_name",
                description  = "Which application or system is affected?",
                instructions = "Please specify the application name",
                required     = True,
                example      = "HR Portal, SAP, Salesforce"
            ),
            MissingInfoItem(
                field        = "error_message",
                description  = "What error are you seeing?",
                instructions = "Copy the exact error message or take a screenshot",
                required     = True,
                example      = "Error 500: Internal Server Error"
            ),
            MissingInfoItem(
                field        = "steps_to_reproduce",
                description  = "What steps led to this issue?",
                instructions = "List the steps you took before the issue occurred",
                required     = True,
                example      = "1. Login 2. Click reports 3. Error appears"
            )
        ]

        checklist = PromptTemplates.format_fallback_message(
            ticket_number = ticket.snow_number or ticket.id,
            ticket_title  = ticket.title
        )

        return EnrichmentResult(
            ticket_id         = ticket.id,
            missing_fields    = fallback_fields,
            checklist_message = checklist,
            confidence_score  = 0.5,
            enrichment_notes  = f"Fallback used due to: {error}",
            created_at        = datetime.now(timezone.utc)
        )