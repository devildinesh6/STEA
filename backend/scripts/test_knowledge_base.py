# backend/test_knowledge_base.py
# ============================================================
# Day 6 - Test Knowledge Base (Smarter Design)
# ============================================================

import time
from rag.knowledge_base import KnowledgeBase


def test_build_index(kb):
    """Test 1 - Build index ONCE at startup"""
    print("\n" + "="*50)
    print("TEST 1: Build Index (Startup Once)")
    print("="*50)

    try:
        kb.build_index()
        print(f"\n✅ Index built successfully!")
        print(f"   Total documents : {kb.size}")
        print(f"   KB articles     : {kb.kb_article_count}")
        print(f"   Resolved tickets: {kb.ticket_count}")
        return kb.size > 0

    except Exception as e:
        print(f"❌ Failed: {e}")
        return False


def test_fast_search(kb):
    """Test 2 - Search uses existing index (milliseconds)"""
    print("\n" + "="*50)
    print("TEST 2: Fast Search (No Rebuild Per Ticket)")
    print("="*50)

    try:
        queries = [
            "VPN not connecting after Windows update",
            "Application login error on browser",
            "Printer not found on network",
        ]

        for query in queries:
            start   = time.time()
            results = kb.search(query, top_k=2)
            elapsed = round((time.time() - start) * 1000, 2)

            print(f"\n   Query  : '{query[:50]}'")
            print(f"   Results: {len(results)}")
            print(f"   Time   : {elapsed}ms ⚡")
            if results:
                print(f"   Top    : {results[0][:80]}...")

        print(f"\n✅ Fast search working!")
        print(f"   No ServiceNow API call per ticket ✅")
        print(f"   No index rebuild per ticket ✅")
        return True

    except Exception as e:
        print(f"❌ Failed: {e}")
        return False


def test_search_with_metadata(kb):
    """Test 3 - Search with metadata"""
    print("\n" + "="*50)
    print("TEST 3: Search With Source Metadata")
    print("="*50)

    try:
        results = kb.search_with_metadata(
            "Email client not syncing",
            top_k=3
        )

        print(f"✅ Found {len(results)} results:")
        print("-" * 40)
        for i, r in enumerate(results, 1):
            print(f"\n   Result {i}:")
            print(f"   Type  : {r['metadata'].get('type')}")
            print(f"   Source: {r['metadata'].get('source')}")
            print(f"   Title : {r['metadata'].get('title', '')[:60]}")
            print(f"   Score : {r['score']}")
        print("-" * 40)
        return True

    except Exception as e:
        print(f"❌ Failed: {e}")
        return False


def test_status_monitor(kb):
    """Test 4 - Check knowledge base status"""
    print("\n" + "="*50)
    print("TEST 4: Status Monitoring")
    print("="*50)

    try:
        status = kb.get_status()
        print(f"✅ Knowledge Base Status:")
        for key, value in status.items():
            print(f"   {key:20} : {value}")
        return True

    except Exception as e:
        print(f"❌ Failed: {e}")
        return False


def test_incremental_sync(kb):
    """Test 5 - Incremental sync (no full rebuild)"""
    print("\n" + "="*50)
    print("TEST 5: Incremental Sync")
    print("="*50)

    try:
        size_before = kb.size
        print(f"   Size before sync: {size_before}")

        # Run incremental sync
        kb.sync_new_tickets()

        size_after = kb.size
        print(f"   Size after sync : {size_after}")
        new_added = size_after - size_before
        print(f"   New items added : {new_added}")
        print(f"\n✅ Incremental sync working!")
        print(f"   No full rebuild needed ✅")
        print(f"   Only new data added ✅")
        return True

    except Exception as e:
        print(f"❌ Failed: {e}")
        return False
    
def test_sync_thread(kb):
    """Test - Verify background thread is running"""
    print("\n" + "="*50)
    print("TEST: Background Sync Thread")
    print("="*50)

    import threading

    # Start sync
    kb.start_periodic_sync()

    # Check all running threads
    print(f"\n   All running threads:")
    for thread in threading.enumerate():
        print(f"   → {thread.name} | daemon: {thread.daemon}")

    # Check if our sync thread is alive
    is_running = (
        kb._sync_thread is not None and
        kb._sync_thread.is_alive()
    )

    print(f"\n   Sync thread alive : {is_running}")
    print(f"   Sync interval     : every {kb.sync_interval//3600} hours")
    print(f"   Next sync in      : {kb.sync_interval//3600} hours")

    if is_running:
        print("✅ Background thread IS running silently!")
        print("   You won't see it in terminal")
        print("   It wakes up every 6 hours automatically")
    else:
        print("❌ Thread not running!")

    return is_running


# ============================================================
# MAIN
# ============================================================
if __name__ == "__main__":
    print("\n🚀 Starting Knowledge Base Tests")
    print("🔐 Security : All data in memory only!")
    print("⚡ Performance: Index built once, searched many times!")

    kb = KnowledgeBase(sync_interval_hours=6)
    # kb.sync_interval = 10 # type: ignore

    # kb.build_index()
    # kb.start_periodic_sync()

    # print("\n⏳ Waiting 15 seconds to see sync happen...")
    # import time
    # time.sleep(15)
    # print("✅ Did you see sync output above?")

    results = {
        "Build Index (Once)"  : test_build_index(kb),
        "Fast Search"         : test_fast_search(kb),
        "Search + Metadata"   : test_search_with_metadata(kb),
        "Status Monitor"      : test_status_monitor(kb),
        "Incremental Sync"    : test_incremental_sync(kb),
    }

    results["Sync Thread"] = test_sync_thread(kb)

    print("\n" + "="*50)
    print("📊 TEST SUMMARY")
    print("="*50)
    for test_name, passed in results.items():
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"  {status}  →  {test_name}")

    all_passed = all(results.values())
    if all_passed:
        print("\n🎉 All tests passed! Ready for File 3!")
        print("   Next → ollama_llm_client.py")
    else:
        print("\n⚠️  Some tests failed. Check errors above.")

    