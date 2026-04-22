# backend/services/llm_factory.py
# ============================================================
# LLM Factory — Automatically picks right LLM client
#
# Development mode → AWS Bedrock (Claude 3.5 Sonnet)
# Production mode  → Ollama (gemma3:1b local)
#
# Usage:
#   from services.llm_factory import get_llm_client
#   client = get_llm_client()
#   response = client.invoke("Analyze this ticket...")
# ============================================================

import os
from dotenv import load_dotenv

load_dotenv()


def get_llm_client():
    """
    Returns the appropriate LLM client based on APP_MODE.

    Development → BedrockClient  (Claude 3.5 Sonnet)
    Production  → OllamaLLMClient (gemma3:1b)

    Why factory pattern?
      → Single place to switch modes
      → Rest of code doesn't need to know
        which client is being used
      → Easy to test with either client
      → Clean separation of concerns

    Example:
      # In enrichment_agent.py:
      from services.llm_factory import get_llm_client

      client = get_llm_client()
      # Automatically uses Bedrock in dev
      # Automatically uses Ollama in prod
      response = client.invoke("Analyze ticket...")
    """
    mode = os.getenv("APP_MODE", "development").lower()

    if mode == "production":
        from services.ollama_llm_client import OllamaLLMClient
        print("🏭 Mode: PRODUCTION → Using Ollama (local) 🔐")
        return OllamaLLMClient()
    else:
        from services.bedrock_client import BedrockClient
        print("🔧 Mode: DEVELOPMENT → Using AWS Bedrock ☁️")
        return BedrockClient()