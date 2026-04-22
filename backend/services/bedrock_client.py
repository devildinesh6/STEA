# backend/services/bedrock_client.py
# ============================================================
# AWS Bedrock Client Wrapper
# Single place for all Claude API interactions
# ============================================================

import boto3
import json
import os
import time
import logging
from dotenv import load_dotenv

load_dotenv()

# Setup logger
logger = logging.getLogger(__name__)


class BedrockClient:
    """
    Reusable wrapper around AWS Bedrock Runtime.

    Why a class?
      → Keeps client alive between calls (efficient)
      → Single place to change credentials
      → Easy to mock in tests
      → Built-in retry and error handling
    """

    def __init__(self):
        self.model_id   = os.getenv(
            "BEDROCK_MODEL_ID",
            "us.anthropic.claude-3-5-sonnet-20241022-v2:0"
        )
        self.region     = os.getenv("AWS_REGION", "us-east-1")
        self.max_retries= 3
        self.client     = self._create_client()

    def _create_client(self):
        """
        Creates boto3 Bedrock Runtime client.
        Always includes session token for company SSO accounts.
        """
        return boto3.client(
            service_name          = "bedrock-runtime",
            region_name           = self.region,
            aws_access_key_id     = os.getenv("AWS_ACCESS_KEY_ID"),
            aws_secret_access_key = os.getenv("AWS_SECRET_ACCESS_KEY"),
            aws_session_token     = os.getenv("AWS_SESSION_TOKEN")
        )

    def _build_request(self, prompt, system_prompt=None, max_tokens=1000):
        """
        Builds the request body for Claude.
        
        Args:
            prompt        : The user message/question
            system_prompt : Optional system instructions for Claude
            max_tokens    : Maximum response length
        
        Think of system_prompt as:
            "You are a helpful assistant who..."
        Think of prompt as:
            "Analyze this ticket: ..."
        """
        request = {
            "anthropic_version" : "bedrock-2023-05-31",
            "max_tokens"        : max_tokens,
            "messages"          : [
                {
                    "role"    : "user",
                    "content" : prompt
                }
            ]
        }

        # Add system prompt if provided
        if system_prompt:
            request["system"] = system_prompt

        return request

    def invoke(self, prompt, system_prompt=None, max_tokens=1000):
        """
        Main method to call Claude.
        Includes automatic retry on failure.

        Args:
            prompt        : What you want Claude to do
            system_prompt : Role/context for Claude
            max_tokens    : Max response length

        Returns:
            str: Claude's response text

        Example:
            client = BedrockClient()
            response = client.invoke(
                prompt="Analyze this ticket: App is broken",
                system_prompt="You are a support agent"
            )
        """
        request_body = self._build_request(
            prompt, system_prompt, max_tokens
        )

        # Retry loop - tries up to 3 times on failure
        for attempt in range(1, self.max_retries + 1):
            try:
                logger.info(f"Calling Bedrock (attempt {attempt}/{self.max_retries})")

                response = self.client.invoke_model(
                    modelId = self.model_id,
                    body    = json.dumps(request_body)
                )

                # Parse response
                response_body = json.loads(response["body"].read())
                text = response_body["content"][0]["text"]

                logger.info("Bedrock call successful!")
                return text

            except Exception as e:
                error_msg = str(e)
                logger.error(f"Attempt {attempt} failed: {error_msg}")

                # Token expired - needs manual refresh
                if "UnrecognizedClientException" in error_msg:
                    raise Exception(
                        "❌ AWS Session Token expired!\n"
                        "→ Get fresh credentials from AWS Console\n"
                        "→ Update AWS_SESSION_TOKEN in .env file"
                    )

                # Last attempt failed
                if attempt == self.max_retries:
                    raise Exception(f"Bedrock failed after {self.max_retries} attempts: {error_msg}")

                # Wait before retry (gets longer each attempt)
                wait_time = attempt * 2
                logger.info(f"Retrying in {wait_time} seconds...")
                time.sleep(wait_time)

    def invoke_json(self, prompt, system_prompt=None, max_tokens=1000):
        """
        Calls Claude and parses response as JSON.
        Used when we need structured output from Claude.

        Returns:
            dict: Parsed JSON response from Claude

        Example:
            result = client.invoke_json(
                prompt="Return a JSON with missing fields..."
            )
            print(result["missing_fields"])
        """
        # Tell Claude to respond in JSON only
        json_system = """
        You must respond ONLY with valid JSON.
        No explanations, no markdown, no code blocks.
        Just pure JSON that can be parsed directly.
        """

        # Combine with any existing system prompt
        if system_prompt:
            full_system = f"{system_prompt}\n\n{json_system}"
        else:
            full_system = json_system

        raw_response = self.invoke(
            prompt        = prompt,
            system_prompt = full_system,
            max_tokens    = max_tokens
        )

        try:
            # Clean response in case Claude adds backticks
            cleaned = raw_response.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.split("```")[1]
                if cleaned.startswith("json"):
                    cleaned = cleaned[4:]
            return json.loads(cleaned)

        except json.JSONDecodeError as e:
            raise Exception(
                f"Claude returned invalid JSON: {e}\n"
                f"Raw response: {raw_response}"
            )

    def invoke_with_context(self, prompt, context_docs, system_prompt=None):
        """
        Calls Claude with additional context documents.
        Used by RAG pipeline to pass similar tickets as context.

        Args:
            prompt       : Main question/task
            context_docs : List of relevant documents from RAG search
            system_prompt: Role for Claude

        Returns:
            str: Claude's response
        """
        # Build context section
        context_text = "\n\n".join([
            f"CONTEXT DOCUMENT {i+1}:\n{doc}"
            for i, doc in enumerate(context_docs)
        ])

        # Combine context with prompt
        full_prompt = f"""
Use the following context documents to help with your analysis:

{context_text}

---

{prompt}
        """

        return self.invoke(
            prompt        = full_prompt,
            system_prompt = system_prompt
        )

    def health_check(self):
        """
        Quick check if Bedrock connection is working.
        Used by our API health endpoint.

        Returns:
            bool: True if connected, False otherwise
        """
        try:
            response = self.invoke(
                prompt     = "Reply with just the word: HEALTHY",
                max_tokens = 10
            )
            return "HEALTHY" in response.upper()
        except Exception:
            return False