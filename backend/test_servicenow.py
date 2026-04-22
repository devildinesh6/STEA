# backend/test_servicenow.py
# ============================================================
# Day 2 - Test ServiceNow Connection
# ============================================================

import json
from connectors.servicenow_client import ServiceNowClient


def test_connection():
    """Test 1 - Basic connection to ServiceNow"""
    print("\n" + "="*50)
    print("TEST 1: ServiceNow Connection")
    print("="*50)

    try:
        client = ServiceNowClient()
        print(f"📡 Connecting to: {client.instance}")

        # Fetch 1 incident to verify connection
        incidents = client.get_incidents(limit=1)
        print(f"✅ Connection Successful!")
        print(f"   Found {len(incidents)} incident(s)")
        return True, client

    except Exception as e:
        print(f"❌ Connection Failed: {e}")
        return False, None


def test_fetch_incidents(client):
    """Test 2 - Fetch multiple incidents"""
    print("\n" + "="*50)
    print("TEST 2: Fetch Incidents")
    print("="*50)

    try:
        incidents = client.get_incidents(limit=5)
        print(f"✅ Fetched {len(incidents)} incidents")
        print("\n📋 Incidents:")
        print("-" * 40)
        for inc in incidents:
            print(f"  Number   : {inc.get('number')}")
            print(f"  Title    : {inc.get('short_description')}")
            print(f"  Priority : {inc.get('priority')}")
            print(f"  State    : {inc.get('state')}")
            print()
        return True

    except Exception as e:
        print(f"❌ Fetch Failed: {e}")
        return False


def test_create_incident(client):
    """Test 3 - Create a new test incident"""
    print("\n" + "="*50)
    print("TEST 3: Create Incident")
    print("="*50)

    try:
        new_incident = client.create_incident(
            title="Test - Application crashing on login",
            description=(
                "The application crashes when I try to login. "
                "It started happening this morning. "
                "Please help urgently."
            ),
            category="software",
            priority=2
        )

        print(f"✅ Incident Created!")
        print(f"   Number : {new_incident.get('number')}")
        print(f"   sys_id : {new_incident.get('sys_id')}")
        print(f"   Title  : {new_incident.get('short_description')}")

        return True, new_incident.get("sys_id")

    except Exception as e:
        print(f"❌ Create Failed: {e}")
        return False, None


def test_update_incident(client, sys_id):
    """Test 4 - Update incident with enrichment checklist"""
    print("\n" + "="*50)
    print("TEST 4: Update Incident (Simulate Enrichment)")
    print("="*50)

    checklist = """
🤖 AI Enrichment Agent - Missing Information Checklist

Hi! To resolve your ticket faster, please provide:

☐ 1. APPLICATION NAME
      Which application were you using?
      (e.g. HR Portal, SAP, Salesforce)

☐ 2. ERROR MESSAGE
      Copy the exact error message you see
      (Take a screenshot if possible)

☐ 3. STEPS TO REPRODUCE
      What exactly did you do before the crash?
      Step 1: ...
      Step 2: ...

☐ 4. ENVIRONMENT
      Your OS: (Windows/Mac/Linux)
      Browser: (Chrome/Firefox/Edge + version)

Please reply with this information to proceed.
Thank you! 🙏
    """

    try:
        updated = client.add_enrichment_checklist(sys_id, checklist)
        print(f"✅ Incident Updated!")
        print(f"   sys_id  : {updated.get('sys_id')}")
        print(f"   State   : {updated.get('state')}")
        print(f"\n📋 Checklist added to work notes!")
        return True

    except Exception as e:
        print(f"❌ Update Failed: {e}")
        return False


# ============================================================
# MAIN
# ============================================================
if __name__ == "__main__":
    print("\n🚀 Starting ServiceNow Connection Tests")

    # Test 1 - Connection
    success, client = test_connection()
    if not success:
        print("\n❌ Fix connection before proceeding")
        exit(1)

    # Test 2 - Fetch
    test_fetch_incidents(client)

    # Test 3 - Create
    created, sys_id = test_create_incident(client)

    # Test 4 - Update (only if create succeeded)
    if created and sys_id:
        test_update_incident(client, sys_id)

    print("\n" + "="*50)
    print("🎉 Day 2 Tests Complete!")
    print("Check your ServiceNow instance to see the")
    print("created and updated incident!")
    print("="*50)