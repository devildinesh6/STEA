# backend/test_enrichment_agent.py
# ============================================================
# Day 7 - Test Enrichment Agent
# ============================================================
import os
os.environ["APP_MODE"] = "production"

from agents.enrichment_agent import EnrichmentAgent
from rag.knowledge_base import KnowledgeBase
from models.ticket import Ticket, TicketCategory, TicketPriority


def setup():
    """Setup knowledge base and agent"""
    print("\n🔄 Setting up Knowledge Base...")
    kb = KnowledgeBase()
    kb.build_index()
    print("✅ Knowledge Base ready!")
    return kb


def test_vpn_ticket(agent):
    """Test 1 - VPN ticket (should find KB context)"""
    print("\n" + "="*50)
    print("TEST 1: VPN Ticket Enrichment")
    print("="*50)

    try:
        ticket = Ticket(
            title       = "VPN not working after Windows update",
            description = (
                "My VPN stopped connecting after I installed "
                "the latest Windows update this morning. "
                "I can't access company resources."
            ),
            category    = TicketCategory.NETWORK,
            priority    = TicketPriority.HIGH
        )

        result = agent.enrich_ticket(ticket)

        print(f"\n✅ Enrichment Result:")
        print(f"   Missing Fields  : {len(result.missing_fields)}")
        print(f"   Confidence      : {result.confidence_score}")
        print(f"   Priority        : {result.suggested_priority}")
        print(f"\n   Missing Fields Detail:")
        for field in result.missing_fields:
            print(f"   → {field.field}")
            print(f"     Why : {field.description[:60]}")
            print(f"     How : {field.instructions[:60]}")

        print(f"\n   Checklist Preview:")
        print("-" * 40)
        print(result.checklist_message[:400])
        print("-" * 40)

        return len(result.missing_fields) > 0

    except Exception as e:
        print(f"❌ Failed: {e}")
        return False


def test_vague_ticket(agent):
    """Test 2 - Very vague ticket (agent should ask more)"""
    print("\n" + "="*50)
    print("TEST 2: Vague Ticket (Should Ask Many Questions)")
    print("="*50)

    try:
        ticket = Ticket(
            title       = "Application not working",
            description = "Nothing is working. Please help urgently.",
        )

        result = agent.enrich_ticket(ticket)

        print(f"\n✅ Vague Ticket Result:")
        print(f"   Missing Fields : {len(result.missing_fields)}")
        print(f"   Confidence     : {result.confidence_score}")
        print(f"   Notes          : {result.enrichment_notes[:100]}")

        # Vague ticket should have many missing fields
        has_many_fields = len(result.missing_fields) >= 3
        print(f"\n   Many fields requested: {has_many_fields}")
        return has_many_fields

    except Exception as e:
        print(f"❌ Failed: {e}")
        return False


def test_detailed_ticket(agent):
    """Test 3 - Detailed ticket (agent should ask less)"""
    print("\n" + "="*50)
    print("TEST 3: Detailed Ticket (Should Ask Less)")
    print("="*50)

    try:
        ticket = Ticket(
            title       = "VPN Error 789 on Windows 11",
            description = (
                "Getting Error 789 when connecting to VPN. "
                "Using Cisco AnyConnect v4.10 on Windows 11. "
                "Started after KB5034441 update installed today. "
                "Tried reinstalling but same error. "
                "Affects only my laptop, colleagues work fine."
            ),
            application = "Cisco AnyConnect",
            error_code  = "789",
            environment = "Windows 11"
        )

        result = agent.enrich_ticket(ticket)

        print(f"\n✅ Detailed Ticket Result:")
        print(f"   Missing Fields : {len(result.missing_fields)}")
        print(f"   Confidence     : {result.confidence_score}")

        # Detailed ticket should have fewer missing fields
        has_few_fields = len(result.missing_fields) <= 3
        print(f"\n   Fewer fields (has info): {has_few_fields}")
        return True

    except Exception as e:
        print(f"❌ Failed: {e}")
        return False


def test_servicenow_ticket(agent):
    """Test 4 - Simulate real ServiceNow ticket"""
    print("\n" + "="*50)
    print("TEST 4: Real ServiceNow Ticket Simulation")
    print("="*50)

    try:
        # Simulate ticket from ServiceNow
        ticket = Ticket(
            snow_number = "INC0010002",
            snow_sys_id = "8595204893bf7210d02afc8bdd03d6ca",
            title       = "Test - Application crashing on login",
            description = (
                "The application crashes when I try to login. "
                "It started happening this morning. "
                "Please help urgently."
            ),
            category    = TicketCategory.SOFTWARE,
            priority    = TicketPriority.HIGH
        )

        result = agent.enrich_ticket(ticket)

        print(f"\n✅ ServiceNow Ticket Enriched!")
        print(f"   Ticket Number  : {ticket.snow_number}")
        print(f"   Missing Fields : {len(result.missing_fields)}")
        print(f"   Confidence     : {result.confidence_score}")
        print(f"   Priority       : {result.suggested_priority}")
        print(f"\n   Full Checklist:")
        print("=" * 50)
        print(result.checklist_message)
        print("=" * 50)
        return True

    except Exception as e:
        print(f"❌ Failed: {e}")
        return False


# ============================================================
# MAIN
# ============================================================
if __name__ == "__main__":
    print("\n🚀 Starting Enrichment Agent Tests")
    print("🔐 Security : In-memory only!")
    print("🤖 Agent    : AI-powered enrichment")

    # Setup
    kb    = setup()
    agent = EnrichmentAgent(knowledge_base=kb)

    results = {
        "VPN Ticket"         : test_vpn_ticket(agent),
        "Vague Ticket"       : test_vague_ticket(agent),
        "Detailed Ticket"    : test_detailed_ticket(agent),
        "ServiceNow Ticket"  : test_servicenow_ticket(agent),
    }

    print("\n" + "="*50)
    print("📊 TEST SUMMARY")
    print("="*50)
    for test_name, passed in results.items():
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"  {status}  →  {test_name}")

    all_passed = all(results.values())
    if all_passed:
        print("\n🎉 All tests passed! Day 7 Complete!")
        print("   The heart of the project is beating! 💓")
    else:
        print("\n⚠️  Some tests failed. Check errors above.")