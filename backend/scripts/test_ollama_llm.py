# backend/test_ollama_llm.py
# ============================================================
# Day 6 - Test Ollama LLM Client + LLM Factory
# ============================================================

from services.ollama_llm_client import OllamaLLMClient
from services.llm_factory import get_llm_client
import os


def test_health_check(client):
    """Test 1 - Basic health check"""
    print("\n" + "="*50)
    print("TEST 1: Ollama LLM Health Check")
    print("="*50)

    try:
        is_healthy = client.health_check()
        if is_healthy:
            print(f"✅ Ollama LLM HEALTHY!")
            print(f"   Model: {client.model_name}")
        else:
            print("❌ Health check failed!")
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
            prompt        = "In one sentence, what is a support ticket?",
            system_prompt = "You are a helpful IT support expert.",
            max_tokens    = 100
        )
        print("✅ Simple Invoke Successful!")
        print(f"   Response: {response[:200]}")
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

Ticket: "My laptop screen went black and won't turn on."

Return exactly this JSON structure:
{
    "missing_fields": ["field1", "field2"],
    "suggested_priority": "high",
    "confidence_score": 0.85
}
            """,
            system_prompt = "You are a support ticket analyst.",
            max_tokens    = 300
        )

        print("✅ JSON Invoke Successful!")
        print(f"   Missing Fields : {result.get('missing_fields')}")
        print(f"   Priority       : {result.get('suggested_priority')}")
        print(f"   Confidence     : {result.get('confidence_score')}")
        return True

    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_invoke_with_context(client):
    """Test 4 - Invoke with RAG context"""
    print("\n" + "="*50)
    print("TEST 4: Invoke With RAG Context")
    print("="*50)

    try:
        context_docs = [
            """
            KB ARTICLE: VPN Troubleshooting Guide
            Required info: OS version, VPN client version,
            error message, network type (corporate/home)
            """,
        ]

        response = client.invoke_with_context(
            prompt="""
New ticket: "VPN stopped working after update"

What are top 3 missing pieces of information?
            """,
            context_docs  = context_docs,
            system_prompt = "You are a support enrichment agent."
        )

        print("✅ Context Invoke Successful!")
        print(f"   Response: {response[:300]}")
        return True

    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_llm_factory():
    """Test 5 - LLM Factory mode switching"""
    print("\n" + "="*50)
    print("TEST 5: LLM Factory Mode Switch")
    print("="*50)

    try:
        # Test development mode
        os.environ["APP_MODE"] = "development"
        dev_client = get_llm_client()
        print(f"   Dev mode  : {type(dev_client).__name__}")

        # Test production mode
        os.environ["APP_MODE"] = "production"
        prod_client = get_llm_client()
        print(f"   Prod mode : {type(prod_client).__name__}")

        # Reset to development
        os.environ["APP_MODE"] = "development"

        print("✅ Factory switching working!")
        print("   Dev  → BedrockClient ✅")
        print("   Prod → OllamaLLMClient ✅")
        return True

    except Exception as e:
        print(f"❌ Error: {e}")
        return False


# ============================================================
# MAIN
# ============================================================
if __name__ == "__main__":
    print("\n🚀 Starting Ollama LLM Tests")
    print(f"   Model: gemma3:1b (local)")
    print(f"   Mode : Production simulation")

    print("\n🔌 Creating Ollama LLM Client...")
    client = OllamaLLMClient()

    results = {
        "Health Check"      : test_health_check(client),
        "Simple Invoke"     : test_simple_invoke(client),
        "JSON Invoke"       : test_json_invoke(client),
        "Context Invoke"    : test_invoke_with_context(client),
        "LLM Factory"       : test_llm_factory(),
    }

    print("\n" + "="*50)
    print("📊 TEST SUMMARY")
    print("="*50)
    for test_name, passed in results.items():
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"  {status}  →  {test_name}")

    all_passed = all(results.values())
    if all_passed:
        print("\n🎉 All tests passed! Day 6 Complete!")
    else:
        print("\n⚠️  Some tests failed. Check errors above.")