# backend/agents/prompt_templates.py
# ============================================================
# Prompt Templates for Enrichment Agent
#
# Why separate file for prompts?
#   → Easy to update without touching logic
#   → Can A/B test different prompts
#   → Clear separation of concerns
#   → Easy to review and improve
# ============================================================


class PromptTemplates:
    """
    All prompts used by the enrichment agent.

    Design principles:
      → Issue-specific analysis (not generic templates)
      → Few-shot examples (better LLM guidance)
      → Conversational output (not robotic)
      → Explicit rules (no ambiguity)
    """

    # ─────────────────────────────────────────
    # SYSTEM PROMPT
    # ─────────────────────────────────────────

    ENRICHMENT_SYSTEM_PROMPT = """
You are an expert IT support ticket enrichment agent.

Your ONLY job is to read the ticket title and description,
understand the SPECIFIC issue, and ask ONLY for information
that is genuinely missing and needed to resolve THAT issue.

CRITICAL RULES:
- Read the title and description carefully FIRST
- Ask questions SPECIFIC to this exact issue only
- NEVER ask for information already provided in the ticket
- NEVER use a fixed generic template
- NEVER ask "what application?" if ticket already names it
- Maximum 4-5 questions — only the most critical missing info
- Distinguish between INCIDENT (something broken) and
  SERVICE REQUEST (need something new/access)
- For incidents: focus on error details, environment, impact
- For service requests: focus on approvals, scope, timeline
- Be conversational and helpful, not robotic
- Confidence score: 0.0 (not sure) to 1.0 (very sure)
- Priority: 1=Critical, 2=High, 3=Moderate, 4=Low
- Always return valid JSON, nothing else
    """.strip()

    # ─────────────────────────────────────────
    # MAIN ENRICHMENT PROMPT
    # ─────────────────────────────────────────

    @staticmethod
    def enrichment_prompt(ticket, kb_context, similar_tickets):
        """
        Main prompt for ticket enrichment analysis.

        Args:
            ticket          : Ticket details dict
            kb_context      : List of relevant KB article texts
            similar_tickets : List of similar resolved ticket texts

        Returns:
            str: Complete formatted prompt
        """
        # Format KB context
        kb_section = ""
        if kb_context:
            kb_section = "\n\nRELEVANT KNOWLEDGE BASE ARTICLES:\n"
            for i, kb in enumerate(kb_context, 1):
                kb_section += f"\nKB Article {i}:\n{kb}\n"
        else:
            kb_section = "\n\nKNOWLEDGE BASE: No relevant articles found."

        # Format similar tickets
        similar_section = ""
        if similar_tickets:
            similar_section = "\n\nSIMILAR RESOLVED TICKETS:\n"
            for i, t in enumerate(similar_tickets, 1):
                similar_section += f"\nSimilar Ticket {i}:\n{t}\n"
        else:
            similar_section = "\n\nSIMILAR TICKETS: No similar tickets found."

        return f"""
Analyze this support ticket and identify ONLY the missing
information needed to resolve THIS specific issue.

TICKET TO ANALYZE:
──────────────────
Title      : {ticket.get('title', 'N/A')}
Description: {ticket.get('description', 'N/A')}
Category   : {ticket.get('category', 'N/A')}
Priority   : {ticket.get('priority', 'N/A')}
Application: {ticket.get('application', 'Not provided')}
Error Code : {ticket.get('error_code', 'Not provided')}
{kb_section}
{similar_section}

YOUR TASK:
──────────
1. Read the title and description carefully
2. Understand what the user is actually experiencing
3. Identify ONLY what specific information is missing
4. Generate questions specific to THIS issue only
5. Write a friendly, conversational checklist message

EXAMPLES OF GOOD ENRICHMENT:
─────────────────────────────
Example 1 — Incident:
  Title: "Cannot login to Salesforce"
  Good questions: Which browser? Any error message shown?
                  Since when? Is MFA prompting correctly?
  Bad questions:  "What application are you using?"
                  (Already stated — Salesforce!)

Example 2 — Service Request:
  Title: "Need access to shared drive"
  Good questions: Which drive/folder path? Manager approved?
                  Which department owns it? Temporary or permanent?
  Bad questions:  "What error are you seeing?"
                  (It is an access request, not a break-fix!)

Example 3 — Incident:
  Title: "Laptop running very slow"
  Good questions: Since when did this start? Any recent updates?
                  Which specific apps are slow? RAM/CPU usage?
  Bad questions:  Generic "describe the issue"
                  (User already described it!)

Return ONLY this JSON structure, nothing else:
{{
    "missing_fields": [
        {{
            "field": "specific_field_name",
            "description": "why this specific info is needed",
            "instructions": "how to find or provide this info",
            "required": true,
            "example": "realistic example for this exact issue"
        }}
    ],
    "checklist_message": "friendly conversational message written
                          specifically for this exact ticket issue,
                          not a generic template",
    "confidence_score": 0.95,
    "suggested_priority": "2",
    "enrichment_notes": "your analysis of this specific ticket"
}}
        """.strip()

    # ─────────────────────────────────────────
    # FALLBACK MESSAGE
    # Used only when LLM fails completely
    # ─────────────────────────────────────────

    @staticmethod
    def format_fallback_message(ticket_number, ticket_title):
        """
        Minimal fallback message when LLM fails.
        Much simpler than before — just asks for
        the most universally needed info.

        Only used when AI enrichment fails completely.
        Normal flow uses LLM checklist_message directly.
        """
        return f"""
🤖 AI Enrichment Agent — Ticket {ticket_number}
{"=" * 50}

Hi! I noticed your ticket needs a bit more detail
to get resolved quickly.

Regarding: "{ticket_title}"

Could you please provide:

1. A detailed description of what is happening
2. When the issue first started
3. Any error messages you are seeing
4. Steps you already tried to fix it

The more detail you share, the faster we can help! 🙏

AI Enrichment Agent
        """.strip()

    # ─────────────────────────────────────────
    # PRIORITY ANALYSIS PROMPT
    # ─────────────────────────────────────────

    @staticmethod
    def priority_prompt(ticket):
        """
        Prompt specifically for priority analysis.
        Used when we need a focused priority decision.
        """
        return f"""
Analyze this ticket and suggest priority level.

Ticket: {ticket.get('title', '')}
Description: {ticket.get('description', '')}

Priority levels:
1 = Critical (system down, data loss, security breach)
2 = High (major functionality broken, many users affected)
3 = Moderate (partial functionality, workaround available)
4 = Low (minor issue, cosmetic, single user)

Return ONLY this JSON:
{{
    "suggested_priority": "1/2/3/4",
    "priority_reason": "brief explanation"
}}
        """.strip()
    
    # ─────────────────────────────────────────
    # COMMENT ANALYSIS PROMPT
    # Detect if user wants ticket resolved
    # ─────────────────────────────────────────

    @staticmethod
    def comment_analysis_prompt(comment_text, ticket_title):
        """
        Prompt to analyze user comment and detect
        if they want the ticket resolved/closed.

        Args:
            comment_text : User's comment from ServiceNow
            ticket_title : Original ticket title for context

        Returns:
            str: Formatted prompt
        """
        return f"""
You are analyzing a user comment on an IT support ticket.

TICKET: {ticket_title}

USER COMMENT: "{comment_text}"

TASK:
Decide if this comment means the user wants the ticket
to be RESOLVED or CLOSED.

Examples of YES (resolve ticket):
  → "done", "fixed", "issue resolved"
  → "wrong team please close"
  → "no longer needed"
  → "problem gone"
  → "please cancel this ticket"
  → "issue cleared thanks"
  → "we found the solution ourselves"

Examples of NO (keep ticket open):
  → "still not working"
  → "I need more help"
  → "what is the VPN client name?"
  → "when will this be fixed?"
  → "please escalate this"

Return ONLY this JSON:
{{
    "should_resolve": true,
    "reason": "brief explanation of why",
    "confidence": 0.95
}}
        """.strip()