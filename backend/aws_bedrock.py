# backend/test_bedrock.py
# ============================================================
# Day 1 - Test AWS Bedrock Connection
# This file tests if we can successfully call Claude 3.5 Sonnet
# via AWS Bedrock using boto3
# ============================================================

import boto3
import json
import os
from dotenv import load_dotenv

# Load credentials from .env file
load_dotenv()


def create_bedrock_client():
    """
    Creates and returns a boto3 Bedrock Runtime client.
    Think of this like creating an OpenAI client object.
    """
    client = boto3.client(
        service_name="bedrock-runtime",
        region_name=os.getenv("AWS_REGION", "us-east-1"),
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
        aws_session_token=os.getenv("AWS_SESSION_TOKEN")  # ← ADD THIS LINE
    )
    return client


def test_simple_message(client):
    """
    Test 1 - Simple hello message to Claude.
    Just checks if the connection works.
    """
    print("\n" + "="*50)
    print("TEST 1: Simple Connection Test")
    print("="*50)

    request_body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 200,
        "messages": [
            {
                "role": "user",
                "content": "Say hello and confirm you are Claude running on AWS Bedrock!"
            }
        ]
    }

    try:
        print("📡 Sending request to AWS Bedrock...")
        response = client.invoke_model(
            modelId=os.getenv("BEDROCK_MODEL_ID"),
            body=json.dumps(request_body)
        )

        # Parse response
        response_body = json.loads(response["body"].read())
        message = response_body["content"][0]["text"]

        print("✅ Connection Successful!")
        print(f"Claude says: {message}")
        return True

    except Exception as e:
        print(f"❌ Connection Failed: {str(e)}")
        return False


def test_ticket_analysis(client):
    """
    Test 2 - Send a sample support ticket to Claude.
    This simulates what our enrichment agent will do.
    """
    print("\n" + "="*50)
    print("TEST 2: Sample Ticket Analysis")
    print("="*50)

    # This is a poorly written support ticket
    # Missing: error code, app name, steps to reproduce
    sample_ticket = """
    Title: Application not working
    Description: Hi, my application stopped working since morning.
    I tried restarting but it still doesn't work.
    Please help me fix this urgently.
    User: john.doe@company.com
    """

    prompt = f"""
    You are a support ticket enrichment agent.
    
    Analyze this support ticket and identify what critical 
    information is missing:
    
    TICKET:
    {sample_ticket}
    
    List the top 3 missing pieces of information that would 
    help resolve this ticket faster. Be specific and friendly.
    """

    request_body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 500,
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ]
    }

    try:
        print("📡 Sending sample ticket to Claude for analysis...")
        response = client.invoke_model(
            modelId=os.getenv("BEDROCK_MODEL_ID"),
            body=json.dumps(request_body)
        )

        response_body = json.loads(response["body"].read())
        analysis = response_body["content"][0]["text"]

        print("✅ Ticket Analysis Successful!")
        print("\n📋 Claude's Analysis:")
        print("-" * 40)
        print(analysis)
        print("-" * 40)
        return True

    except Exception as e:
        print(f"❌ Analysis Failed: {str(e)}")
        return False


def test_structured_response(client):
    """
    Test 3 - Ask Claude to respond in JSON format.
    This is exactly how our real agent will work!
    """
    print("\n" + "="*50)
    print("TEST 3: Structured JSON Response")
    print("="*50)

    sample_ticket = """
    Title: Login page error
    Description: Getting error when trying to login.
    Happened since yesterday afternoon.
    """

    prompt = f"""
    You are a support ticket enrichment agent.
    
    Analyze this ticket and respond ONLY in this JSON format,
    nothing else:
    
    {{
        "missing_fields": [
            {{
                "field": "field name",
                "description": "why this is needed",
                "instructions": "how user can provide this"
            }}
        ],
        "suggested_priority": "low/medium/high/critical",
        "confidence_score": 0.0 to 1.0,
        "checklist_message": "friendly message to user"
    }}
    
    TICKET:
    {sample_ticket}
    """

    request_body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 800,
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ]
    }

    try:
        print("📡 Requesting structured JSON response from Claude...")
        response = client.invoke_model(
            modelId=os.getenv("BEDROCK_MODEL_ID"),
            body=json.dumps(request_body)
        )

        response_body = json.loads(response["body"].read())
        raw_text = response_body["content"][0]["text"]

        # Try to parse as JSON
        structured_data = json.loads(raw_text)

        print("✅ Structured Response Successful!")
        print("\n📊 Parsed JSON Response:")
        print("-" * 40)
        print(f"Missing Fields Count : {len(structured_data['missing_fields'])}")
        print(f"Suggested Priority   : {structured_data['suggested_priority']}")
        print(f"Confidence Score     : {structured_data['confidence_score']}")
        print(f"\nChecklist Message:")
        print(structured_data['checklist_message'])
        print("\nMissing Fields:")
        for i, field in enumerate(structured_data['missing_fields'], 1):
            print(f"  {i}. {field['field']}")
            print(f"     Why: {field['description']}")
            print(f"     How: {field['instructions']}")
        print("-" * 40)
        return True

    except json.JSONDecodeError:
        print("⚠️  Response received but not valid JSON")
        print("Raw response:", raw_text)
        return False
    except Exception as e:
        print(f"❌ Structured Response Failed: {str(e)}")
        return False


def check_environment():
    """
    Check all required environment variables are set.
    """
    print("\n" + "="*50)
    print("ENVIRONMENT CHECK")
    print("="*50)

    required_vars = [
        "AWS_REGION",
        "AWS_ACCESS_KEY_ID",
        "AWS_SECRET_ACCESS_KEY",
        "BEDROCK_MODEL_ID"
    ]

    all_good = True
    for var in required_vars:
        value = os.getenv(var)
        if value:
            # Mask sensitive values
            if "KEY" in var or "SECRET" in var:
                masked = value[:4] + "*" * (len(value) - 8) + value[-4:]
                print(f"✅  {var} = {masked}")
            else:
                print(f"✅  {var} = {value}")
        else:
            print(f"❌  {var} = NOT SET")
            all_good = False

    return all_good


# ============================================================
# MAIN - Run all tests
# ============================================================
if __name__ == "__main__":
    print("\n🚀 Starting AWS Bedrock Connection Tests")
    print("=" * 50)

    # Step 1: Check environment variables
    env_ok = check_environment()
    if not env_ok:
        print("\n❌ Please fix missing environment variables in .env file")
        exit(1)

    # Step 2: Create client
    print("\n🔌 Creating Bedrock client...")
    client = create_bedrock_client()
    print("✅ Client created!")

    # Step 3: Run all tests
    results = {
        "Simple Connection" : test_simple_message(client),
        "Ticket Analysis"   : test_ticket_analysis(client),
        "Structured JSON"   : test_structured_response(client),
    }

    # Step 4: Summary
    print("\n" + "="*50)
    print("📊 TEST SUMMARY")
    print("="*50)
    for test_name, passed in results.items():
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"  {status}  →  {test_name}")

    all_passed = all(results.values())
    if all_passed:
        print("\n🎉 All tests passed! You are ready for Day 2!")
    else:
        print("\n⚠️  Some tests failed. Check errors above.")