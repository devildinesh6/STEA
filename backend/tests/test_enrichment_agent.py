# backend/tests/test_enrichment_agent.py
# ============================================================
# Unit Tests — Enrichment Agent
#
# Tests:
#   → analyze_comment() — AI comment detection
#   → _parse_llm_result() — JSON parsing
#   → _fallback_result() — fallback behavior
#   → _search_context() — RAG search
# ============================================================

import pytest
from unittest.mock import MagicMock, patch
from datetime import datetime, timezone


class TestAnalyzeComment:
    """Tests for analyze_comment() method"""

    def setup_method(self):
        """Setup with mocked dependencies"""
        with patch('agents.enrichment_agent.get_llm_client') as mock_llm:
            mock_llm_instance        = MagicMock()
            mock_llm.return_value    = mock_llm_instance
            mock_kb                  = MagicMock()
            mock_kb.is_built         = True
            mock_kb.size             = 7

            from agents.enrichment_agent import EnrichmentAgent
            self.agent     = EnrichmentAgent(knowledge_base=mock_kb)
            self.mock_llm  = mock_llm_instance

    def test_analyze_comment_returns_true_for_resolved(self):
        """Should return True when user confirms resolution"""
        self.mock_llm.invoke_json.return_value = {
            "should_resolve": True,
            "reason"        : "User confirmed issue resolved",
            "confidence"    : 0.99
        }
        result = self.agent.analyze_comment(
            comment_text = "issue resolved please close",
            ticket_title = "VPN not working"
        )
        assert result == True

    def test_analyze_comment_returns_false_for_ongoing(self):
        """Should return False when issue is still ongoing"""
        self.mock_llm.invoke_json.return_value = {
            "should_resolve": False,
            "reason"        : "User reporting ongoing issue",
            "confidence"    : 1.0
        }
        result = self.agent.analyze_comment(
            comment_text = "still not working",
            ticket_title = "VPN not working"
        )
        assert result == False

    def test_analyze_comment_returns_false_on_low_confidence(self):
        """Should return False when confidence is below 0.7"""
        self.mock_llm.invoke_json.return_value = {
            "should_resolve": True,
            "reason"        : "Uncertain",
            "confidence"    : 0.5  # Below threshold
        }
        result = self.agent.analyze_comment(
            comment_text = "maybe fixed?",
            ticket_title = "VPN not working"
        )
        assert result == False

    def test_analyze_comment_returns_false_on_error(self):
        """Should return False safely when LLM fails"""
        self.mock_llm.invoke_json.side_effect = Exception("LLM error")
        result = self.agent.analyze_comment(
            comment_text = "done",
            ticket_title = "VPN not working"
        )
        assert result == False

    def test_analyze_comment_calls_llm(self):
        """analyze_comment should call LLM"""
        self.mock_llm.invoke_json.return_value = {
            "should_resolve": False,
            "reason"        : "Test",
            "confidence"    : 0.9
        }
        self.agent.analyze_comment(
            comment_text = "test comment",
            ticket_title = "test ticket"
        )
        assert self.mock_llm.invoke_json.called


class TestParseLLMResult:
    """Tests for _parse_llm_result() method"""

    def setup_method(self):
        with patch('agents.enrichment_agent.get_llm_client') as mock_llm:
            mock_llm.return_value = MagicMock()
            mock_kb               = MagicMock()
            mock_kb.is_built      = True

            from agents.enrichment_agent import EnrichmentAgent
            from models.ticket import Ticket, TicketStatus
            self.agent  = EnrichmentAgent(knowledge_base=mock_kb)
            self.ticket = Ticket(
                title       = "VPN not working",
                description = "Cannot connect to VPN",
                category    = "network",
                priority    = "2",
                status      = TicketStatus.NEW
            )

    def test_parse_extracts_missing_fields(self):
        """Should extract missing fields from LLM result"""
        raw_result = {
            "missing_fields": [
                {
                    "field"       : "os_version",
                    "description" : "Operating system version",
                    "instructions": "Check System Info",
                    "required"    : True,
                    "example"     : "Windows 11"
                }
            ],
            "checklist_message"  : "Please provide OS version",
            "confidence_score"   : 0.95,
            "suggested_priority" : "2",
            "enrichment_notes"   : "VPN issue detected"
        }
        result = self.agent._parse_llm_result(raw_result, self.ticket)
        assert len(result.missing_fields) == 1
        assert result.missing_fields[0].field == "os_version"

    def test_parse_extracts_confidence_score(self):
        """Should extract confidence score from LLM result"""
        raw_result = {
            "missing_fields"     : [],
            "checklist_message"  : "Test",
            "confidence_score"   : 0.85,
            "suggested_priority" : "3",
            "enrichment_notes"   : ""
        }
        result = self.agent._parse_llm_result(raw_result, self.ticket)
        assert result.confidence_score == 0.85

    def test_parse_clamps_confidence_between_0_and_1(self):
        """Confidence score should be clamped between 0 and 1"""
        raw_result = {
            "missing_fields"     : [],
            "checklist_message"  : "Test",
            "confidence_score"   : 1.5,  # Over 1.0
            "suggested_priority" : "3",
            "enrichment_notes"   : ""
        }
        result = self.agent._parse_llm_result(raw_result, self.ticket)
        assert result.confidence_score <= 1.0

    def test_parse_handles_empty_missing_fields(self):
        """Should handle empty missing fields list"""
        raw_result = {
            "missing_fields"     : [],
            "checklist_message"  : "Ticket looks complete",
            "confidence_score"   : 0.9,
            "suggested_priority" : "3",
            "enrichment_notes"   : ""
        }
        result = self.agent._parse_llm_result(raw_result, self.ticket)
        assert len(result.missing_fields) == 0

    def test_parse_uses_default_priority_on_invalid(self):
        """Should use moderate priority when invalid value given"""
        raw_result = {
            "missing_fields"     : [],
            "checklist_message"  : "Test",
            "confidence_score"   : 0.9,
            "suggested_priority" : "invalid",
            "enrichment_notes"   : ""
        }
        result = self.agent._parse_llm_result(raw_result, self.ticket)
        assert result.suggested_priority is not None

    def test_parse_result_has_ticket_id(self):
        """Result should contain the ticket ID"""
        raw_result = {
            "missing_fields"     : [],
            "checklist_message"  : "Test",
            "confidence_score"   : 0.9,
            "suggested_priority" : "3",
            "enrichment_notes"   : ""
        }
        result = self.agent._parse_llm_result(raw_result, self.ticket)
        assert result.ticket_id == self.ticket.id


class TestFallbackResult:
    """Tests for _fallback_result() method"""

    def setup_method(self):
        with patch('agents.enrichment_agent.get_llm_client') as mock_llm:
            mock_llm.return_value = MagicMock()
            mock_kb               = MagicMock()
            mock_kb.is_built      = True

            from agents.enrichment_agent import EnrichmentAgent
            from models.ticket import Ticket, TicketStatus
            self.agent  = EnrichmentAgent(knowledge_base=mock_kb)
            self.ticket = Ticket(
                title       = "VPN not working",
                description = "Cannot connect to VPN",
                category    = "network",
                priority    = "2",
                status      = TicketStatus.NEW
            )

    def test_fallback_returns_enrichment_result(self):
        """Fallback should return EnrichmentResult object"""
        from models.ticket import EnrichmentResult
        result = self.agent._fallback_result(self.ticket, "LLM timeout")
        assert isinstance(result, EnrichmentResult)

    def test_fallback_has_checklist_message(self):
        """Fallback should always have a checklist message"""
        result = self.agent._fallback_result(self.ticket, "error")
        assert result.checklist_message is not None
        assert len(result.checklist_message) > 0

    def test_fallback_confidence_is_low(self):
        """Fallback confidence should be 0.5 (uncertain)"""
        result = self.agent._fallback_result(self.ticket, "error")
        assert result.confidence_score == 0.5

    def test_fallback_notes_include_error(self):
        """Fallback notes should mention the error reason"""
        result = self.agent._fallback_result(
            self.ticket, "JSON parse failed"
        )
        assert "JSON parse failed" in result.enrichment_notes

    def test_fallback_has_missing_fields(self):
        """Fallback should include generic missing fields"""
        result = self.agent._fallback_result(self.ticket, "error")
        assert len(result.missing_fields) > 0

    def test_fallback_ticket_id_matches(self):
        """Fallback result should reference correct ticket"""
        result = self.agent._fallback_result(self.ticket, "error")
        assert result.ticket_id == self.ticket.id


class TestSearchContext:
    """Tests for _search_context() method"""

    def setup_method(self):
        with patch('agents.enrichment_agent.get_llm_client') as mock_llm:
            mock_llm.return_value = MagicMock()
            self.mock_kb          = MagicMock()
            self.mock_kb.is_built = True

            from agents.enrichment_agent import EnrichmentAgent
            from models.ticket import Ticket, TicketStatus
            self.agent  = EnrichmentAgent(knowledge_base=self.mock_kb)
            self.ticket = Ticket(
                title       = "VPN not working",
                description = "Cannot connect to VPN",
                category    = "network",
                priority    = "2",
                status      = TicketStatus.NEW
            )

    def test_search_returns_tuple(self):
        """_search_context should return tuple of (kb, tickets)"""
        self.mock_kb.search_with_metadata.return_value = []
        kb, tickets = self.agent._search_context(self.ticket)
        assert isinstance(kb, list)
        assert isinstance(tickets, list)

    def test_search_filters_low_score(self):
        """Results with score below threshold should be filtered"""
        self.mock_kb.search_with_metadata.return_value = [
            {
                "text"    : "Low relevance doc",
                "metadata": {"type": "kb_article"},
                "score"   : 0.05  # Below 0.1 threshold
            }
        ]
        kb, tickets = self.agent._search_context(self.ticket)
        assert len(kb) == 0

    def test_search_separates_kb_from_tickets(self):
        """KB articles and resolved tickets should be separated"""
        self.mock_kb.search_with_metadata.return_value = [
            {
                "text"    : "KB article about VPN",
                "metadata": {"type": "kb_article"},
                "score"   : 0.8
            },
            {
                "text"    : "Resolved VPN ticket",
                "metadata": {"type": "resolved_ticket"},
                "score"   : 0.7
            }
        ]
        kb, tickets = self.agent._search_context(self.ticket)
        assert len(kb)      == 1
        assert len(tickets) == 1

    def test_search_limits_kb_results(self):
        """Should return max 5 KB articles"""
        self.mock_kb.search_with_metadata.return_value = [
            {
                "text"    : f"KB article {i}",
                "metadata": {"type": "kb_article"},
                "score"   : 0.8
            }
            for i in range(10)
        ]
        kb, _ = self.agent._search_context(self.ticket)
        assert len(kb) <= 5

    def test_search_limits_ticket_results(self):
        """Should return max 3 similar tickets"""
        self.mock_kb.search_with_metadata.return_value = [
            {
                "text"    : f"Resolved ticket {i}",
                "metadata": {"type": "resolved_ticket"},
                "score"   : 0.8
            }
            for i in range(10)
        ]
        _, tickets = self.agent._search_context(self.ticket)
        assert len(tickets) <= 3