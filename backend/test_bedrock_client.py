# backend/test_bedrock_client.py
# ============================================================
# Day 4 - Test Bedrock Client Wrapper
# ============================================================

from services.bedrock_client import BedrockClient


def test_health_check(client):
    """Test 1 - Basic connection health check"""
    print("\n" + "="*50)
    print("TEST 1: Health Check")
    print("="*50)

    try:
        is_healthy = client.health_check()
        if is_healthy:
            print("✅ Bedrock is HEALTHY and connected!")
        else:
            print("❌ Bedrock health check failed!")
        return is_healthy

    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_simple_invoke(client):
    """Test 2 - Simple text response"""
    print("\n" + "="*50)
    print("TEST 2: Simple Invoke")
    print("="*50)

    try:
        response = client.invoke(
            prompt        = "In one sentence, what is AWS Bedrock?",
            system_prompt = "You are a helpful cloud computing expert.",
            max_tokens    = 100
        )
        print("✅ Simple Invoke Successful!")
        print(f"   Claude says: {response}")
        return True

    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_json_invoke(client):
    """Test 3 - Structured JSON response"""
    print("\n" + "="*50)
    print("TEST 3: JSON Invoke")
    print("="*50)

    try:
        result = client.invoke_json(
            prompt="""
            Analyze this support ticket and return JSON:
            
            Ticket: "My laptop screen went black suddenly 
            and won't turn on. This happened 10 mins ago."
            
            Return this exact JSON structure:
            {
                "missing_fields": ["field1", "field2"],
                "suggested_priority": "high",
                "confidence_score": 0.85
            }
            """,
            system_prompt="You are a support ticket analyst."
        )

        print("✅ JSON Invoke Successful!")
        print(f"   Missing Fields  : {result.get('missing_fields')}")
        print(f"   Priority        : {result.get('suggested_priority')}")
        print(f"   Confidence      : {result.get('confidence_score')}")
        return True

    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_invoke_with_context(client):
    """Test 4 - Invoke with RAG context documents"""
    print("\n" + "="*50)
    print("TEST 4: Invoke With Context (RAG Simulation)")
    print("="*50)

    try:
        # Simulate what RAG pipeline will provide
        context_docs = [
            """
            Historical Ticket INC001: 
            User reported VPN not connecting after update.
            Resolution required: OS version, VPN client version,
            error message screenshot, network adapter details.
            Resolved in 2 hours after collecting these details.
            """,
            """
            KB Article: VPN Troubleshooting Guide
            Common required info: OS version, VPN version,
            corporate network vs home network, error code.
            Most common fix: reinstall VPN client.
            """
        ]

        response = client.invoke_with_context(
            prompt="""
            New ticket: "VPN stopped working after Windows update"
            
            Based on the context, what are the top 3 pieces 
            of information missing from this ticket?
            """,
            context_docs  = context_docs,
            system_prompt = "You are a support ticket enrichment agent."
        )

        print("✅ Context Invoke Successful!")
        print(f"\n   Claude's Analysis:")
        print("-" * 40)
        print(response)
        print("-" * 40)
        return True

    except Exception as e:
        print(f"❌ Error: {e}")
        return False


# ============================================================
# MAIN
# ============================================================
if __name__ == "__main__":
    print("\n🚀 Starting Bedrock Client Wrapper Tests")

    print("\n🔌 Creating BedrockClient...")
    client = BedrockClient()
    print(f"✅ Client ready! Using model: {client.model_id}")

    results = {
        "Health Check"          : test_health_check(client),
        "Simple Invoke"         : test_simple_invoke(client),
        "JSON Invoke"           : test_json_invoke(client),
        "Invoke With Context"   : test_invoke_with_context(client),
    }

    print("\n" + "="*50)
    print("📊 TEST SUMMARY")
    print("="*50)
    for test_name, passed in results.items():
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"  {status}  →  {test_name}")

    all_passed = all(results.values())
    if all_passed:
        print("\n🎉 All tests passed! Ready for Day 5 - RAG Pipeline!")
    else:
        print("\n⚠️  Some tests failed. Check errors above.")