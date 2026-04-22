# backend/tests/test_prompt_templates.py
# ============================================================
# Unit Tests — Prompt Templates
#
# Tests:
#   → System prompt exists and has content
#   → Enrichment prompt includes ticket details
#   → Comment analysis prompt includes comment text
#   → Fallback message includes ticket number
# ============================================================

import pytest
from agents.prompt_templates import PromptTemplates


class TestEnrichmentSystemPrompt:
    """Tests for ENRICHMENT_SYSTEM_PROMPT"""

    def test_system_prompt_exists(self):
        """System prompt should not be empty"""
        assert PromptTemplates.ENRICHMENT_SYSTEM_PROMPT is not None
        assert len(PromptTemplates.ENRICHMENT_SYSTEM_PROMPT) > 0

    def test_system_prompt_mentions_json(self):
        """System prompt must instruct LLM to return JSON"""
        prompt = PromptTemplates.ENRICHMENT_SYSTEM_PROMPT
        assert "JSON" in prompt or "json" in prompt

    def test_system_prompt_mentions_incident(self):
        """System prompt should distinguish incident vs service request"""
        prompt = PromptTemplates.ENRICHMENT_SYSTEM_PROMPT
        assert "INCIDENT" in prompt.upper() or "incident" in prompt.lower()

    def test_system_prompt_mentions_confidence(self):
        """System prompt should explain confidence score"""
        prompt = PromptTemplates.ENRICHMENT_SYSTEM_PROMPT
        assert "confidence" in prompt.lower()


class TestEnrichmentPrompt:
    """Tests for enrichment_prompt() method"""

    def setup_method(self):
        """Setup common test data"""
        self.ticket = {
            "title"      : "Cannot connect to VPN",
            "description": "VPN stops working after laptop update",
            "category"   : "network",
            "priority"   : "2",
            "application": "Cisco AnyConnect",
            "error_code" : "Error 412"
        }

    def test_prompt_includes_ticket_title(self):
        """Prompt must include ticket title"""
        prompt = PromptTemplates.enrichment_prompt(
            ticket          = self.ticket,
            kb_context      = [],
            similar_tickets = []
        )
        assert "Cannot connect to VPN" in prompt

    def test_prompt_includes_description(self):
        """Prompt must include ticket description"""
        prompt = PromptTemplates.enrichment_prompt(
            ticket          = self.ticket,
            kb_context      = [],
            similar_tickets = []
        )
        assert "VPN stops working" in prompt

    def test_prompt_includes_category(self):
        """Prompt must include ticket category"""
        prompt = PromptTemplates.enrichment_prompt(
            ticket          = self.ticket,
            kb_context      = [],
            similar_tickets = []
        )
        assert "network" in prompt

    def test_prompt_includes_kb_context(self):
        """Prompt must include KB articles when provided"""
        kb_context = ["VPN troubleshooting guide: Check client version"]
        prompt = PromptTemplates.enrichment_prompt(
            ticket          = self.ticket,
            kb_context      = kb_context,
            similar_tickets = []
        )
        assert "VPN troubleshooting guide" in prompt

    def test_prompt_includes_similar_tickets(self):
        """Prompt must include similar tickets when provided"""
        similar = ["RESOLVED TICKET: VPN issue fixed by reinstalling client"]
        prompt = PromptTemplates.enrichment_prompt(
            ticket          = self.ticket,
            kb_context      = [],
            similar_tickets = similar
        )
        assert "reinstalling client" in prompt

    def test_prompt_requests_json_output(self):
        """Prompt must ask for JSON output"""
        prompt = PromptTemplates.enrichment_prompt(
            ticket          = self.ticket,
            kb_context      = [],
            similar_tickets = []
        )
        assert "missing_fields" in prompt
        assert "checklist_message" in prompt
        assert "confidence_score" in prompt

    def test_prompt_with_empty_ticket(self):
        """Prompt should handle empty ticket gracefully"""
        prompt = PromptTemplates.enrichment_prompt(
            ticket          = {},
            kb_context      = [],
            similar_tickets = []
        )
        assert "N/A" in prompt
        assert len(prompt) > 0

    def test_prompt_with_no_kb_shows_message(self):
        """Prompt should note when no KB articles found"""
        prompt = PromptTemplates.enrichment_prompt(
            ticket          = self.ticket,
            kb_context      = [],
            similar_tickets = []
        )
        assert "No relevant articles found" in prompt


class TestCommentAnalysisPrompt:
    """Tests for comment_analysis_prompt() method"""

    def test_prompt_includes_comment(self):
        """Prompt must include the user comment"""
        prompt = PromptTemplates.comment_analysis_prompt(
            comment_text = "issue resolved please close",
            ticket_title = "VPN not working"
        )
        assert "issue resolved please close" in prompt

    def test_prompt_includes_ticket_title(self):
        """Prompt must include ticket title for context"""
        prompt = PromptTemplates.comment_analysis_prompt(
            comment_text = "done",
            ticket_title = "VPN not working"
        )
        assert "VPN not working" in prompt

    def test_prompt_requests_json_output(self):
        """Prompt must ask for JSON with should_resolve field"""
        prompt = PromptTemplates.comment_analysis_prompt(
            comment_text = "done",
            ticket_title = "VPN not working"
        )
        assert "should_resolve" in prompt
        assert "confidence" in prompt

    def test_prompt_includes_yes_examples(self):
        """Prompt must include examples of resolution comments"""
        prompt = PromptTemplates.comment_analysis_prompt(
            comment_text = "done",
            ticket_title = "VPN not working"
        )
        assert "YES" in prompt or "resolve" in prompt.lower()

    def test_prompt_includes_no_examples(self):
        """Prompt must include examples of non-resolution comments"""
        prompt = PromptTemplates.comment_analysis_prompt(
            comment_text = "done",
            ticket_title = "VPN not working"
        )
        assert "NO" in prompt or "keep" in prompt.lower()


class TestFallbackMessage:
    """Tests for format_fallback_message() method"""

    def test_fallback_includes_ticket_number(self):
        """Fallback message must include ticket number"""
        msg = PromptTemplates.format_fallback_message(
            ticket_number = "INC0010001",
            ticket_title  = "VPN not working"
        )
        assert "INC0010001" in msg

    def test_fallback_includes_ticket_title(self):
        """Fallback message must include ticket title"""
        msg = PromptTemplates.format_fallback_message(
            ticket_number = "INC0010001",
            ticket_title  = "VPN not working"
        )
        assert "VPN not working" in msg

    def test_fallback_not_empty(self):
        """Fallback message must not be empty"""
        msg = PromptTemplates.format_fallback_message(
            ticket_number = "INC0010001",
            ticket_title  = "Test"
        )
        assert len(msg) > 50

    def test_fallback_is_string(self):
        """Fallback message must return a string"""
        msg = PromptTemplates.format_fallback_message(
            ticket_number = "INC0010001",
            ticket_title  = "Test"
        )
        assert isinstance(msg, str)