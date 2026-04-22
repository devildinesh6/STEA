# backend/services/ollama_llm_client.py
# ============================================================
# Ollama LLM Client — Production Local Mode
#
# SECURITY DESIGN:
#   → Runs 100% locally using Ollama
#   → No data sent to cloud
#   → Air-gap capable
#   → Used in production mode
#
# DEV vs PROD:
#   Development  → bedrock_client.py  (Claude 3.5 Sonnet)
#   Production   → ollama_llm_client.py (gemma3:1b local)
# ============================================================

import json
import os
import re
import logging
import requests
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)


class OllamaLLMClient:
    """
    Local LLM client using Ollama.

    Why Ollama for production?
      → 100% local processing
      → No data leaves the machine
      → No API costs
      → Air-gap capable
      → Works without internet

    Model: gemma3:1b
      → Fast and lightweight
      → Good for structured tasks
      → Low RAM usage (815MB)
      → Sufficient for ticket analysis
    """

    def __init__(
        self,
        model_name = "gemma3:1b",
        ollama_url = "http://localhost:11434"
    ):
        self.model_name  = os.getenv("OLLAMA_LLM_MODEL", model_name)
        self.ollama_url  = os.getenv("OLLAMA_URL", ollama_url)
        self.max_retries = 3
        self._verify_ollama()

    def _verify_ollama(self):
        """
        Check Ollama is running and model is available.
        """
        try:
            response = requests.get(
                f"{self.ollama_url}/api/tags",
                timeout=5
            )
            response.raise_for_status()

            models         = response.json().get("models", [])
            model_names    = [m["name"] for m in models]
            model_available= any(
                self.model_name in m for m in model_names
            )

            if model_available:
                print(f"✅ Ollama LLM ready! Model: '{self.model_name}'")
            else:
                print(f"⚠️  Model '{self.model_name}' not found!")
                print(f"   Run: ollama pull {self.model_name}")
                print(f"   Available: {model_names}")

        except requests.exceptions.ConnectionError:
            raise Exception(
                "❌ Ollama not running!\n"
                "→ Run: ollama serve\n"
                "→ Then retry"
            )

    def invoke(self, prompt, system_prompt=None, max_tokens=1000):
        """
        Call local Ollama LLM.

        Args:
            prompt       : User message/task
            system_prompt: Role/context for model
            max_tokens   : Max response length

        Returns:
            str: Model response text

        Example:
            client = OllamaLLMClient()
            response = client.invoke(
                prompt="Analyze this ticket...",
                system_prompt="You are a support agent"
            )
        """
        # Build request payload
        payload = {
            "model"  : self.model_name,
            "prompt" : prompt,
            "stream" : False,   # Wait for full response
            "options": {
                "num_predict": max_tokens,
                "temperature": 0.1  # Low = more consistent output
                                    # Important for JSON generation!
            }
        }

        # Add system prompt if provided
        if system_prompt:
            payload["system"] = system_prompt

        # Retry loop
        for attempt in range(1, self.max_retries + 1):
            try:
                logger.info(
                    f"Calling Ollama {self.model_name} "
                    f"(attempt {attempt}/{self.max_retries})"
                )

                response = requests.post(
                    f"{self.ollama_url}/api/generate",
                    json    = payload,
                    timeout = 120  # Local models can be slow
                )
                response.raise_for_status()

                result = response.json()
                text   = result.get("response", "")

                logger.info("Ollama call successful!")
                return text

            except requests.exceptions.Timeout:
                logger.warning(f"Attempt {attempt} timed out")
                if attempt == self.max_retries:
                    raise Exception(
                        f"❌ Ollama timed out after "
                        f"{self.max_retries} attempts.\n"
                        f"→ Model may be too slow\n"
                        f"→ Try smaller model or increase timeout"
                    )

            except Exception as e:
                logger.error(f"Attempt {attempt} failed: {e}")
                if attempt == self.max_retries:
                    raise Exception(
                        f"Ollama failed after "
                        f"{self.max_retries} attempts: {e}"
                    )

    def invoke_json(self, prompt, system_prompt=None, max_tokens=10000):
        """
        Call Ollama and parse response as JSON.
        Used for structured enrichment output.

        Returns:
            dict: Parsed JSON response

        Note:
            Small models like gemma3:1b sometimes
            add extra text around JSON.
            We handle this with robust parsing.
        """
        # Force JSON output in system prompt
        json_instruction = """
You must respond ONLY with valid JSON.
No explanations before or after.
No markdown code blocks.
No backticks.
Just pure JSON object starting with { and ending with }.
        """.strip()

        full_system = (
            f"{system_prompt}\n\n{json_instruction}"
            if system_prompt
            else json_instruction
        )

        raw_response = self.invoke(
            prompt        = prompt,
            system_prompt = full_system,
            max_tokens    = max_tokens
        )

        return self._parse_json_response(raw_response)

    def _parse_json_response(self, raw_response):
        """
        Robustly parse JSON from model response.
        Handles all edge cases from small models.
        """
        if not raw_response:
            raise Exception("Empty response from Ollama")

        # Method 1 - Direct parse (ideal case)
        try:
            return json.loads(raw_response.strip())
        except json.JSONDecodeError:
            pass

        # Method 2 - Remove ALL variations of backtick blocks
        # Handles: ```json...``` or ```...``` or `...`
        cleaned = raw_response.strip()
        cleaned = re.sub(
            r'^```(?:json)?\s*', '', cleaned
        )
        cleaned = re.sub(
            r'\s*```$', '', cleaned
        )
        cleaned = cleaned.strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            pass

        # Method 3 - Find outermost { } block
        # Handles: "Here is JSON: {...}"
        start = raw_response.find('{')
        end   = raw_response.rfind('}')  # rfind = last occurrence
        if start != -1 and end != -1 and end > start:
            try:
                json_str = raw_response[start:end+1]
                return json.loads(json_str)
            except json.JSONDecodeError:
                pass

        # Method 4 - Find [ ] array
        start = raw_response.find('[')
        end   = raw_response.rfind(']')
        if start != -1 and end != -1 and end > start:
            try:
                json_str = raw_response[start:end+1]
                return json.loads(json_str)
            except json.JSONDecodeError:
                pass

        # Method 5 - Fix truncated JSON by closing open brackets
        try:
            text = raw_response.strip()
            start = text.find('{')
            if start != -1:
                text = text[start:]
                # Count unclosed brackets and strings
                open_braces   = text.count('{') - text.count('}')
                open_brackets = text.count('[') - text.count(']')
                # Remove trailing incomplete line
                lines = text.rsplit('\n', 1)
                if len(lines) > 1:
                    try:
                        json.loads(lines[0] + '}' * open_braces)
                        text = lines[0]
                    except Exception:
                        pass
                # Close any open arrays first then objects
                text = text.rstrip(',').rstrip()
                text += ']' * open_brackets
                text += '}' * open_braces
                return json.loads(text)
        except Exception:
            pass

        # All methods failed
        raise Exception(
            f"Could not parse JSON from response:\n"
            f"{raw_response[:200]}..."
        )


    def invoke_with_context(
        self, prompt, context_docs, system_prompt=None
    ):
        """
        Call Ollama with RAG context documents.

        Args:
            prompt       : Main task
            context_docs : Similar docs from RAG search
            system_prompt: Role for model

        Returns:
            str: Model response
        """
        # Build context section
        context_text = "\n\n".join([
            f"CONTEXT {i+1}:\n{doc}"
            for i, doc in enumerate(context_docs)
        ])

        full_prompt = f"""
Use these context documents for your analysis:

{context_text}

---

{prompt}
        """.strip()

        return self.invoke(
            prompt        = full_prompt,
            system_prompt = system_prompt
        )

    def health_check(self):
        """
        Quick check if Ollama LLM is working.

        Returns:
            bool: True if healthy
        """
        try:
            response = self.invoke(
                prompt     = "Reply with one word: HEALTHY",
                max_tokens = 10
            )
            return "HEALTHY" in response.upper()
        except Exception:
            return False