# backend/test_kb.py
import requests
import os
from dotenv import load_dotenv

load_dotenv()

instance = os.getenv("SNOW_INSTANCE")
username = os.getenv("SNOW_USERNAME")
password = os.getenv("SNOW_PASSWORD")

# Step 1 - First find IT Knowledge Base sys_id
print("Step 1: Finding IT Knowledge Base...")
kb_response = requests.get(
    f"{instance}/api/now/table/kb_knowledge_base",
    auth=(username, password),
    headers={"Accept": "application/json"},
    params={
        "sysparm_query"  : "title=IT",
        "sysparm_fields" : "sys_id,title"
    }
)

kb_bases = kb_response.json().get("result", [])
print(f"Found {len(kb_bases)} knowledge base(s):")
for kb in kb_bases:
    print(f"  → {kb.get('title')} | sys_id: {kb.get('sys_id')}")

if not kb_bases:
    print("❌ IT Knowledge Base not found!")
    exit(1)

it_kb_sys_id = kb_bases[0].get("sys_id")
print(f"\n✅ IT KB sys_id: {it_kb_sys_id}")

# Step 2 - Get articles from IT Knowledge Base only
print("\nStep 2: Fetching IT KB articles...")
response = requests.get(
    f"{instance}/api/now/table/kb_knowledge",
    auth=(username, password),
    headers={"Accept": "application/json"},
    params={
        "sysparm_limit"  : 50,
        "sysparm_query"  : f"workflow_state=published^kb_knowledge_base={it_kb_sys_id}",
        "sysparm_fields" : "sys_id,short_description,workflow_state,text"
    }
)

articles = response.json().get("result", [])
print(f"Found {len(articles)} published IT KB articles\n")
print("-" * 50)
for a in articles:
    print(f"✅ {a.get('short_description')}")
    print(f"   sys_id: {a.get('sys_id')}")
    print()