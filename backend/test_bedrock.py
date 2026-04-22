# backend/debug_bedrock_permission.py
import boto3
import os
from dotenv import load_dotenv

load_dotenv()

print("=== TESTING BEDROCK PERMISSION ===")

try:
    # Test 1 - Can we even list Bedrock models?
    bedrock = boto3.client(
        "bedrock",  # NOT bedrock-runtime
        region_name=os.getenv("AWS_REGION"),
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
        aws_session_token=os.getenv("AWS_SESSION_TOKEN")
    )

    print("📡 Checking if you can list Bedrock models...")
    models = bedrock.list_foundation_models()
    print(f"✅ Bedrock ACCESS OK! Found {len(models['modelSummaries'])} models")

except Exception as e:
    print(f"❌ Bedrock Access Denied: {e}")
    print("\n→ Your SSO role doesn't have Bedrock permissions")
    print("→ You need to ask your IT/AWS admin to add BedrockFullAccess policy")

print("\n=== TESTING BEDROCK RUNTIME ===")
try:
    import json
    bedrock_runtime = boto3.client(
        "bedrock-runtime",
        region_name=os.getenv("AWS_REGION"),
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
        aws_session_token=os.getenv("AWS_SESSION_TOKEN")
    )

    response = bedrock_runtime.invoke_model(
        modelId="anthropic.claude-3-5-sonnet-20241022-v2:0",
        body=json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 50,
            "messages": [{"role": "user", "content": "Say hi!"}]
        })
    )
    result = json.loads(response["body"].read())
    print(f"✅ Bedrock RUNTIME OK! Claude says: {result['content'][0]['text']}")

except Exception as e:
    print(f"❌ Bedrock Runtime Error: {e}")