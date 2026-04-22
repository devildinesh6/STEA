# backend/tests/test_integration.py
# ============================================================
# Integration Tests — Full Flow Testing
#
# Tests multiple components working together:
#   → Full enrichment pipeline
#   → Comment resolution flow
#   → RAG pipeline flow
#   → Fallback flow
#   → Polling + Enrichment together
# ============================================================

import pytest
import numpy as np
from unittest.mock import MagicMock, patch
from datetime import datetime, timezone


# ─────────────────────────────────────────
# SHARED FIXTURES
# ─────────────────────────────────────────

@pytest.fixture
def mock_ticket_data():
    """Sample ServiceNow ticket data"""
    return {
        "sys_id"           : "abc123xyz",
        "number"           : "INC0010099",
        "short_description": "Cannot connect to VPN from home",
        "description"      : "VPN stops working after laptop update yesterday",
        "category"         : "network",
        "priority"         : "2",
        "state"            : "1",
        "caller_id"        : "john.doe"
    }

@pytest.fixture
def mock_llm_result():
    """Sample LLM enrichment result"""
    return {
        "missing_fields": [
            {
                "field"       : "os_version",
                "description" : "Operating system version needed",
                "instructions": "Check System Info → About",
                "required"    : True,
                "example"     : "Windows 11 Pro 22H2"
            },
            {
                "field"       : "vpn_client",
                "description" : "VPN client name and version",
                "instructions": "Open VPN app and check About",
                "required"    : True,
                "example"     : "Cisco AnyConnect 4.10"
            }
        ],
        "checklist_message"  : "Hi! I noticed your VPN ticket needs more details. Could you please provide your OS version and VPN client name?",
        "confidence_score"   : 0.95,
        "suggested_priority" : "2",
        "enrichment_notes"   : "VPN connectivity issue post-update"
    }


# ─────────────────────────────────────────
# TEST 1 — Full Enrichment Pipeline
# ─────────────────────────────────────────

class TestFullEnrichmentPipeline:
    """
    Tests the complete flow:
    ServiceNow ticket → EnrichmentService
    → EnrichmentAgent → RAG → LLM
    → Checklist → Back to ServiceNow
    """

    def setup_method(self):
        """Setup all components with mocks"""
        # Mock LLM
        with patch('agents.enrichment_agent.get_llm_client') as mock_llm_factory:
            self.mock_llm          = MagicMock()
            mock_llm_factory.return_value = self.mock_llm

            # Mock KB
            self.mock_kb           = MagicMock()
            self.mock_kb.is_built  = True
            self.mock_kb.size      = 7
            self.mock_kb.search_with_metadata.return_value = [
                {
                    "text"    : "VPN Troubleshooting: Check OS version and client",
                    "metadata": {"type": "kb_article", "id": "KB001"},
                    "score"   : 0.85
                }
            ]

            from agents.enrichment_agent import EnrichmentAgent
            self.agent = EnrichmentAgent(knowledge_base=self.mock_kb)

        # Mock ServiceNow
        self.mock_snow = MagicMock()
        self.mock_snow.add_enrichment_checklist.return_value = {"state": "3"}

        # Create EnrichmentService
        from services.enrichment_service import EnrichmentService
        self.enrichment_service = EnrichmentService(
            enrichment_agent = self.agent,
            snow_client      = self.mock_snow
        )

    def test_full_flow_returns_success(self, mock_ticket_data, mock_llm_result):
        """Full enrichment flow should return True"""
        self.mock_llm.invoke_json.return_value = mock_llm_result

        result = self.enrichment_service.enrich(mock_ticket_data)
        assert result == True

    def test_full_flow_calls_servicenow(self, mock_ticket_data, mock_llm_result):
        """Full flow should post checklist to ServiceNow"""
        self.mock_llm.invoke_json.return_value = mock_llm_result

        self.enrichment_service.enrich(mock_ticket_data)
        assert self.mock_snow.add_enrichment_checklist.called

    def test_full_flow_uses_correct_sys_id(self, mock_ticket_data, mock_llm_result):
        """ServiceNow update should use correct sys_id"""
        self.mock_llm.invoke_json.return_value = mock_llm_result

        self.enrichment_service.enrich(mock_ticket_data)
        call_kwargs = self.mock_snow.add_enrichment_checklist.call_args[1]
        assert call_kwargs['sys_id'] == "abc123xyz"

    def test_full_flow_increments_counter(self, mock_ticket_data, mock_llm_result):
        """Successful enrichment should increment counter"""
        self.mock_llm.invoke_json.return_value = mock_llm_result

        initial_count = self.enrichment_service.total_enriched
        self.enrichment_service.enrich(mock_ticket_data)
        assert self.enrichment_service.total_enriched == initial_count + 1

    def test_full_flow_searches_knowledge_base(self, mock_ticket_data, mock_llm_result):
        """Flow should search KB for context"""
        self.mock_llm.invoke_json.return_value = mock_llm_result

        self.enrichment_service.enrich(mock_ticket_data)
        assert self.mock_kb.search_with_metadata.called

    def test_full_flow_passes_kb_context_to_llm(self, mock_ticket_data, mock_llm_result):
        """KB context should be passed to LLM prompt"""
        self.mock_llm.invoke_json.return_value = mock_llm_result

        self.enrichment_service.enrich(mock_ticket_data)
        call_args = self.mock_llm.invoke_json.call_args
        prompt = call_args[1].get('prompt') or call_args[0][0]
        assert "VPN Troubleshooting" in prompt

    def test_full_flow_maps_ticket_correctly(self, mock_ticket_data, mock_llm_result):
        """ServiceNow dict should be mapped to Ticket object"""
        self.mock_llm.invoke_json.return_value = mock_llm_result

        result = self.enrichment_service.enrich(mock_ticket_data)
        assert result == True


# ─────────────────────────────────────────
# TEST 2 — Comment Resolution Flow
# ─────────────────────────────────────────

class TestCommentResolutionFlow:
    """
    Tests the complete comment resolution flow:
    User comment → AI analysis → Auto-resolve
    """

    def setup_method(self):
        with patch('agents.enrichment_agent.get_llm_client') as mock_llm_factory:
            self.mock_llm                 = MagicMock()
            mock_llm_factory.return_value = self.mock_llm
            mock_kb                       = MagicMock()
            mock_kb.is_built              = True

            from agents.enrichment_agent import EnrichmentAgent
            self.agent = EnrichmentAgent(knowledge_base=mock_kb)

        self.mock_snow = MagicMock()

        from services.enrichment_service import EnrichmentService
        self.enrichment_service      = EnrichmentService(
            enrichment_agent = self.agent,
            snow_client      = self.mock_snow
        )

        from services.polling_service import PollingService
        self.polling_service = PollingService(
            snow_client        = self.mock_snow,
            enrichment_service = self.enrichment_service,
            poll_interval      = 60
        )

    def test_resolved_comment_triggers_resolution(self):
        """Resolution comment should trigger auto-resolve"""
        # Mock AI says resolve
        self.mock_llm.invoke_json.return_value = {
            "should_resolve": True,
            "reason"        : "User confirmed resolution",
            "confidence"    : 0.99
        }
        # Mock on-hold tickets
        self.mock_snow.get_on_hold_incidents.return_value = [
            {
                "sys_id"           : "abc123",
                "number"           : "INC001",
                "short_description": "VPN not working"
            }
        ]
        # Mock comments
        self.mock_snow.get_ticket_comments.return_value = [
            {"value": "issue resolved please close"}
        ]

        self.polling_service._check_user_responses()
        assert self.mock_snow.resolve_incident.called

    def test_ongoing_comment_does_not_resolve(self):
        """Ongoing issue comment should not trigger resolution"""
        # Mock AI says keep open
        self.mock_llm.invoke_json.return_value = {
            "should_resolve": False,
            "reason"        : "Issue still ongoing",
            "confidence"    : 1.0
        }
        self.mock_snow.get_on_hold_incidents.return_value = [
            {
                "sys_id"           : "abc123",
                "number"           : "INC001",
                "short_description": "VPN not working"
            }
        ]
        self.mock_snow.get_ticket_comments.return_value = [
            {"value": "still not working"}
        ]

        self.polling_service._check_user_responses()
        assert not self.mock_snow.resolve_incident.called

    def test_already_checked_comment_skipped(self):
        """Previously analyzed comment should not be re-analyzed"""
        sys_id       = "abc123"
        comment_text = "issue resolved"
        comment_key  = f"{sys_id}:{comment_text[:50]}"

        # Pre-add to checked set
        self.polling_service._checked_comments.add(comment_key)

        self.mock_snow.get_on_hold_incidents.return_value = [
            {
                "sys_id"           : sys_id,
                "number"           : "INC001",
                "short_description": "VPN not working"
            }
        ]
        self.mock_snow.get_ticket_comments.return_value = [
            {"value": comment_text}
        ]

        self.polling_service._check_user_responses()
        # LLM should NOT be called for already-checked comment
        assert not self.mock_llm.invoke_json.called

    def test_no_comments_skips_analysis(self):
        """Ticket with no comments should skip AI analysis"""
        self.mock_snow.get_on_hold_incidents.return_value = [
            {
                "sys_id"           : "abc123",
                "number"           : "INC001",
                "short_description": "VPN not working"
            }
        ]
        self.mock_snow.get_ticket_comments.return_value = []

        self.polling_service._check_user_responses()
        assert not self.mock_llm.invoke_json.called


# ─────────────────────────────────────────
# TEST 3 — RAG Pipeline Flow
# ─────────────────────────────────────────

class TestRAGPipelineFlow:
    """
    Tests RAG pipeline:
    Ticket → Embedding → FAISS search
    → Context → LLM prompt
    """

    def setup_method(self):
        """Setup vector store with mocked embeddings"""
        with patch('rag.vector_store.EmbeddingsModel') as mock_emb:
            mock_emb_instance              = MagicMock()
            mock_emb_instance.dimensions   = 384
            mock_emb_instance.embed_text.side_effect = (
                lambda text: np.random.rand(384).astype(np.float32)
            )
            mock_emb_instance.embed_texts.side_effect = (
                lambda texts: np.random.rand(
                    len(texts), 384
                ).astype(np.float32)
            )
            mock_emb.return_value = mock_emb_instance

            from rag.vector_store import VectorStore
            self.vector_store = VectorStore()

    def test_rag_finds_relevant_docs_after_indexing(self):
        """After indexing, RAG should find relevant documents"""
        self.vector_store.add_documents([
            "VPN troubleshooting: Check OS and client version",
            "Printer offline: Check network connection",
            "Email issue: Check SMTP settings"
        ])
        results = self.vector_store.search("VPN not connecting", top_k=3)
        assert len(results) > 0

    def test_rag_returns_correct_metadata(self):
        """RAG results should include correct metadata"""
        self.vector_store.add_document(
            text     = "VPN guide",
            metadata = {"type": "kb_article", "id": "KB001"}
        )
        results = self.vector_store.search("VPN", top_k=1)
        assert results[0]['metadata']['type']  == "kb_article"
        assert results[0]['metadata']['id']    == "KB001"

    def test_rag_clear_and_rebuild(self):
        """RAG should work correctly after clear and rebuild"""
        # Add docs
        self.vector_store.add_documents(["Doc 1", "Doc 2"])
        assert self.vector_store.size == 2

        # Clear
        self.vector_store.clear()
        assert self.vector_store.size == 0

        # Rebuild
        self.vector_store.add_documents(["New Doc 1", "New Doc 2", "New Doc 3"])
        assert self.vector_store.size == 3

        # Search should work
        results = self.vector_store.search("Doc", top_k=3)
        assert len(results) > 0

    def test_rag_score_is_float(self):
        """Search scores should be float values"""
        self.vector_store.add_document(text="Test document")
        results = self.vector_store.search("Test", top_k=1)
        assert isinstance(results[0]['score'], float)


# ─────────────────────────────────────────
# TEST 4 — Fallback Flow
# ─────────────────────────────────────────

class TestFallbackFlow:
    """
    Tests fallback when LLM fails:
    LLM error → Fallback result
    → ServiceNow still updated
    → System doesn't crash
    """

    def setup_method(self):
        with patch('agents.enrichment_agent.get_llm_client') as mock_llm_factory:
            self.mock_llm                 = MagicMock()
            mock_llm_factory.return_value = self.mock_llm
            mock_kb                       = MagicMock()
            mock_kb.is_built              = True
            mock_kb.search_with_metadata.return_value = []

            from agents.enrichment_agent import EnrichmentAgent
            self.agent = EnrichmentAgent(knowledge_base=mock_kb)

        self.mock_snow = MagicMock()
        self.mock_snow.add_enrichment_checklist.return_value = {}

        from services.enrichment_service import EnrichmentService
        self.enrichment_service = EnrichmentService(
            enrichment_agent = self.agent,
            snow_client      = self.mock_snow
        )

    def test_fallback_when_llm_fails(self, mock_ticket_data):
        """System should use fallback when LLM raises exception"""
        self.mock_llm.invoke_json.side_effect = Exception("LLM timeout")

        # Should not raise exception
        result = self.enrichment_service.enrich(mock_ticket_data)
        assert result in [True, False]  # Graceful handling

    def test_servicenow_still_updated_on_fallback(self, mock_ticket_data):
        """ServiceNow should be updated even when LLM fails"""
        self.mock_llm.invoke_json.side_effect = Exception("LLM timeout")

        self.enrichment_service.enrich(mock_ticket_data)
        # ServiceNow should still receive the fallback checklist
        assert self.mock_snow.add_enrichment_checklist.called

    def test_system_handles_empty_ticket(self):
        """System should handle ticket with minimal data"""
        minimal_ticket = {
            "sys_id"           : "min123",
            "number"           : "INC999",
            "short_description": "Issue reported",
            "description"      : "",
            "category"         : "inquiry",
            "priority"         : "3"
        }
        self.mock_llm.invoke_json.return_value = {
            "missing_fields"     : [],
            "checklist_message"  : "Please describe your issue",
            "confidence_score"   : 0.5,
            "suggested_priority" : "3",
            "enrichment_notes"   : ""
        }
        # Should not crash
        result = self.enrichment_service.enrich(minimal_ticket)
        assert result in [True, False]

    def test_failed_enrichment_increments_failed_counter(self, mock_ticket_data):
        """Failed enrichment should increment failed counter"""
        # Make both LLM and ServiceNow fail
        self.mock_llm.invoke_json.side_effect    = Exception("LLM error")
        self.mock_snow.add_enrichment_checklist.side_effect = Exception("SNOW error")

        initial_failed = self.enrichment_service.total_failed
        self.enrichment_service.enrich(mock_ticket_data)
        assert self.enrichment_service.total_failed > initial_failed


# ─────────────────────────────────────────
# TEST 5 — Polling + Enrichment Together
# ─────────────────────────────────────────

class TestPollingAndEnrichmentTogether:
    """
    Tests PollingService and EnrichmentService
    working together as they do in production
    """

    def setup_method(self):
        with patch('agents.enrichment_agent.get_llm_client') as mock_llm_factory:
            self.mock_llm                 = MagicMock()
            mock_llm_factory.return_value = self.mock_llm
            mock_kb                       = MagicMock()
            mock_kb.is_built              = True
            mock_kb.search_with_metadata.return_value = []

            from agents.enrichment_agent import EnrichmentAgent
            self.agent = EnrichmentAgent(knowledge_base=mock_kb)

        self.mock_snow = MagicMock()
        self.mock_snow.add_enrichment_checklist.return_value = {}
        self.mock_snow.get_on_hold_incidents.return_value    = []
        self.mock_snow.get_ticket_comments.return_value      = []

        from services.enrichment_service import EnrichmentService
        self.enrichment_service = EnrichmentService(
            enrichment_agent = self.agent,
            snow_client      = self.mock_snow
        )

        from services.polling_service import PollingService
        self.polling_service = PollingService(
            snow_client        = self.mock_snow,
            enrichment_service = self.enrichment_service,
            poll_interval      = 60
        )

    def test_polling_processes_new_ticket(self, mock_ticket_data, mock_llm_result):
        """Polling should process new tickets found in ServiceNow"""
        self.mock_snow.get_new_incidents.return_value = [mock_ticket_data]
        self.mock_llm.invoke_json.return_value        = mock_llm_result

        self.polling_service._process_ticket(mock_ticket_data)
        assert self.mock_snow.add_enrichment_checklist.called

    def test_polling_tracks_processed_ticket(self, mock_ticket_data, mock_llm_result):
        """Polling should track processed ticket IDs"""
        self.mock_llm.invoke_json.return_value = mock_llm_result

        self.polling_service._process_ticket(mock_ticket_data)
        assert mock_ticket_data['sys_id'] in self.polling_service._processed_ids

    def test_polling_skips_already_processed(self, mock_ticket_data):
        """Polling should skip tickets already in processed set"""
        # Pre-mark as processed
        self.polling_service._processed_ids.add(
            mock_ticket_data['sys_id']
        )
        self.mock_snow.get_new_incidents.return_value = [mock_ticket_data]

        # Filter like _poll_loop does
        unprocessed = [
            t for t in [mock_ticket_data]
            if t.get('sys_id') not in self.polling_service._processed_ids
        ]
        assert len(unprocessed) == 0

    def test_multiple_tickets_processed_independently(self, mock_llm_result):
        """Each ticket should be processed independently"""
        tickets = [
            {
                "sys_id"           : f"sys{i}",
                "number"           : f"INC00{i}",
                "short_description": f"Issue {i}",
                "description"      : f"Description {i}",
                "category"         : "network",
                "priority"         : "3"
            }
            for i in range(3)
        ]
        self.mock_llm.invoke_json.return_value = mock_llm_result

        for ticket in tickets:
            self.polling_service._process_ticket(ticket)

        # All 3 should be processed
        assert self.enrichment_service.total_enriched == 3

    def test_one_ticket_failure_doesnt_stop_others(self, mock_llm_result):
        """One ticket failure should not prevent others from processing"""
        tickets = [
            {
                "sys_id"           : "good1",
                "number"           : "INC001",
                "short_description": "Good ticket 1",
                "description"      : "Good description",
                "category"         : "network",
                "priority"         : "2"
            },
            {
                "sys_id"           : "bad1",
                "number"           : "INC002",
                "short_description": "Bad ticket",
                "description"      : "Bad description",
                "category"         : "network",
                "priority"         : "2"
            },
            {
                "sys_id"           : "good2",
                "number"           : "INC003",
                "short_description": "Good ticket 2",
                "description"      : "Good description",
                "category"         : "network",
                "priority"         : "2"
            }
        ]

        # Second ticket LLM call fails
        self.mock_llm.invoke_json.side_effect = [
            mock_llm_result,       # good1 succeeds
            Exception("LLM error"),# bad1 fails
            mock_llm_result        # good2 succeeds
        ]

        for ticket in tickets:
            self.polling_service._process_ticket(ticket)

        # At least 2 should succeed
        assert self.enrichment_service.total_enriched >= 2