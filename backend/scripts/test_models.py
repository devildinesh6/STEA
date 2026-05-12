# backend/test_models.py
# ============================================================
# Day 3 - Test Pydantic Data Models
# ============================================================

from models.ticket import (
    Ticket, TicketCreate, TicketStatus, TicketPriority,
    TicketCategory, MissingInfoItem, EnrichmentResult,
    ServiceNowIncident
)
from datetime import datetime, timezone


def test_ticket_creation():
    """Test 1 - Create a valid ticket"""
    print("\n" + "="*50)
    print("TEST 1: Valid Ticket Creation")
    print("="*50)

    try:
        ticket = TicketCreate(
            title       = "Application crashes on login",
            description = "HR portal crashes every time I try to login since this morning",
            category    = TicketCategory.SOFTWARE,
            priority    = TicketPriority.HIGH,
            caller_email= "john.doe@company.com",
            application = "HR Portal"
        )

        print("✅ Ticket Created Successfully!")
        print(f"   Title    : {ticket.title}")
        print(f"   Category : {ticket.category}")
        print(f"   Priority : {ticket.priority}")
        return True

    except Exception as e:
        print(f"❌ Failed: {e}")
        return False


def test_validation():
    """Test 2 - Pydantic catches invalid data"""
    print("\n" + "="*50)
    print("TEST 2: Validation (Should Catch Bad Data)")
    print("="*50)

    try:
        # This should FAIL - title too short
        ticket = TicketCreate(
            title="Hi",      # ← less than 5 chars!
            description="x"  # ← less than 10 chars!
        )
        print("❌ Should have failed but didn't!")
        return False

    except Exception as e:
        print("✅ Pydantic caught invalid data!")
        print(f"   Error: {e.errors()[0]['msg']}")
        return True


def test_enrichment_result():
    """Test 3 - Create enrichment result model"""
    print("\n" + "="*50)
    print("TEST 3: Enrichment Result Model")
    print("="*50)

    try:
        result = EnrichmentResult(
            ticket_id         = "test-123",
            confidence_score  = 0.92,
            checklist_message = "Please provide the following information...",
            suggested_priority= TicketPriority.HIGH,
            missing_fields    = [
                MissingInfoItem(
                    field        = "error_code",
                    description  = "Helps identify root cause",
                    instructions = "Note the error code on screen",
                    example      = "ERR_500"
                ),
                MissingInfoItem(
                    field        = "application_version",
                    description  = "Version affects troubleshooting steps",
                    instructions = "Go to Help → About in the application",
                    required     = False
                )
            ]
        )

        print("✅ Enrichment Result Created!")
        print(f"   Confidence      : {result.confidence_score}")
        print(f"   Missing Fields  : {len(result.missing_fields)}")
        for field in result.missing_fields:
            print(f"   → {field.field} ({'required' if field.required else 'optional'})")
        return True

    except Exception as e:
        print(f"❌ Failed: {e}")
        return False


def test_servicenow_mapping():
    """Test 4 - Map ServiceNow incident to our Ticket model"""
    print("\n" + "="*50)
    print("TEST 4: ServiceNow → Ticket Mapping")
    print("="*50)

    try:
        # Simulate raw ServiceNow API response
        snow_incident = ServiceNowIncident(
            sys_id            = "8595204893bf7210d02afc8bdd03d6ca",
            number            = "INC0010002",
            short_description = "Application crashing on login",
            description       = "HR portal crashes on login since morning",
            state             = "1",    # New
            priority          = "2",    # High
            category          = "software"
        )

        # Convert to our Ticket model
        ticket = snow_incident.to_ticket()

        print("✅ ServiceNow → Ticket Mapping Successful!")
        print(f"   SNOW Number : {ticket.snow_number}")
        print(f"   SNOW sys_id : {ticket.snow_sys_id}")
        print(f"   Title       : {ticket.title}")
        print(f"   Status      : {ticket.status}")
        print(f"   Priority    : {ticket.priority}")
        return True

    except Exception as e:
        print(f"❌ Failed: {e}")
        return False


def test_ticket_status_flow():
    """Test 5 - Simulate ticket moving through statuses"""
    print("\n" + "="*50)
    print("TEST 5: Ticket Status Flow")
    print("="*50)

    try:
        ticket = Ticket(
            title       = "VPN not connecting after update",
            description = "Cannot connect to VPN since the latest software update",
            caller_email= "jane.doe@company.com"
        )

        print(f"   Initial Status : {ticket.status}")

        # Simulate enrichment flow
        ticket.status = TicketStatus.AWAITING_USER_INPUT
        print(f"   After Agent    : {ticket.status}")

        ticket.status = TicketStatus.ENRICHED
        print(f"   After User     : {ticket.status}")

        ticket.status = TicketStatus.RESOLVED
        ticket.resolved_at = datetime.now(timezone.utc)
        print(f"   After Support  : {ticket.status}")
        print(f"   Resolved At    : {ticket.resolved_at}")

        print("✅ Status Flow Working!")
        return True

    except Exception as e:
        print(f"❌ Failed: {e}")
        return False


# ============================================================
# MAIN
# ============================================================
if __name__ == "__main__":
    print("\n🚀 Starting Data Model Tests")

    results = {
        "Ticket Creation"      : test_ticket_creation(),
        "Validation"           : test_validation(),
        "Enrichment Result"    : test_enrichment_result(),
        "ServiceNow Mapping"   : test_servicenow_mapping(),
        "Status Flow"          : test_ticket_status_flow(),
    }

    print("\n" + "="*50)
    print("📊 TEST SUMMARY")
    print("="*50)
    for test_name, passed in results.items():
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"  {status}  →  {test_name}")

    all_passed = all(results.values())
    if all_passed:
        print("\n🎉 All tests passed! Ready for Day 4!")
    else:
        print("\n⚠️  Some tests failed. Check errors above.")