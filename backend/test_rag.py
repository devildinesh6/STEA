# backend/test_rag.py
# ============================================================
# Day 5 - Test RAG Pipeline (Embeddings + Vector Store)
# ============================================================

from rag.embeddings import EmbeddingsModel
from rag.vector_store import VectorStore


def test_embeddings(model):
    """Test 1 - Convert text to vectors"""
    print("\n" + "="*50)
    print("TEST 1: Text to Vector Conversion")
    print("="*50)

    try:
        vector = model.embed_text("VPN not working after update")

        print(f"✅ Embedding Successful!")
        print(f"   Input text  : 'VPN not working after update'")
        print(f"   Vector size : {vector.shape}")
        print(f"   First 5 nums: {vector[:5].tolist()}")
        return True

    except Exception as e:
        print(f"❌ Failed: {e}")
        return False


def test_similarity(model):
    """Test 2 - Check if similar texts have high scores"""
    print("\n" + "="*50)
    print("TEST 2: Semantic Similarity")
    print("="*50)

    try:
        # Similar texts - should have HIGH score
        score1 = model.similarity(
            "VPN not connecting after Windows update",
            "Cannot access VPN since latest update"
        )

        # Different texts - should have LOW score
        score2 = model.similarity(
            "VPN not connecting after Windows update",
            "Printer paper tray is jammed"
        )

        print(f"✅ Similarity Test!")
        print(f"\n   Similar texts:")
        print(f"   'VPN not connecting after Windows update'")
        print(f"   'Cannot access VPN since latest update'")
        print(f"   Score: {score1} {'✅ HIGH (similar!)' if score1 > 0.7 else '❌ LOW'}")

        print(f"\n   Different texts:")
        print(f"   'VPN not connecting after Windows update'")
        print(f"   'Printer paper tray is jammed'")
        print(f"   Score: {score2} {'✅ LOW (different!)' if score2 < 0.5 else '❌ HIGH'}")

        return score1 > 0.7 and score2 < 0.5

    except Exception as e:
        print(f"❌ Failed: {e}")
        return False


def test_add_documents(store):
    """Test 3 - Add documents to vector store"""
    print("\n" + "="*50)
    print("TEST 3: Add Documents to Vector Store")
    print("="*50)

    try:
        # Sample KB articles and historical tickets
        documents = [
            "VPN connectivity issues after Windows update. "
            "Required information: OS version, VPN client version, "
            "error message, network type (corporate/home).",

            "Application login failure. "
            "Required information: application name, browser version, "
            "error code, screenshot of error, steps to reproduce.",

            "Printer not found on network. "
            "Required information: printer model, OS version, "
            "network connection type, driver version.",

            "Email client not syncing. "
            "Required information: email client version, "
            "mail server settings, last sync time, error message.",

            "Laptop screen flickering issue. "
            "Required information: laptop model, OS version, "
            "display driver version, when issue started, "
            "external monitor test result."
        ]

        metadatas = [
            {"type": "kb_article", "id": "KB001", "category": "network"},
            {"type": "kb_article", "id": "KB002", "category": "software"},
            {"type": "kb_article", "id": "KB003", "category": "hardware"},
            {"type": "kb_article", "id": "KB004", "category": "software"},
            {"type": "kb_article", "id": "KB005", "category": "hardware"},
        ]

        store.add_documents(documents, metadatas)

        print(f"✅ Documents Added!")
        print(f"   Total in store: {store.size}")
        return True

    except Exception as e:
        print(f"❌ Failed: {e}")
        return False


def test_search(store):
    """Test 4 - Search for similar documents"""
    print("\n" + "="*50)
    print("TEST 4: Similarity Search")
    print("="*50)

    try:
        query = "My VPN stopped working after I installed Windows updates"

        print(f"   Query: '{query}'")
        print(f"\n   Searching for top 3 similar documents...")

        results = store.search(query, top_k=3)

        print(f"\n✅ Search Results:")
        print("-" * 40)
        for i, result in enumerate(results, 1):
            print(f"\n   Result {i}:")
            print(f"   Score    : {result['score']} {'🎯 Very relevant!' if result['score'] > 0.7 else '📌 Somewhat relevant'}")
            print(f"   Category : {result['metadata'].get('category', 'N/A')}")
            print(f"   KB ID    : {result['metadata'].get('id', 'N/A')}")
            print(f"   Text     : {result['text'][:80]}...")

        print("-" * 40)
        return True

    except Exception as e:
        print(f"❌ Failed: {e}")
        return False


def test_save_load(store):
    """Test 5 - Save and reload vector store"""
    print("\n" + "="*50)
    print("TEST 5: Save and Load Vector Store")
    print("="*50)

    try:
        # Save
        store.save("data/vector_store")
        print(f"   Saved {store.size} documents")

        # Load into new store
        new_store = VectorStore()
        new_store.load("data/vector_store")
        print(f"   Loaded {new_store.size} documents")

        # Verify search still works after loading
        results = new_store.search("VPN issue", top_k=1)
        print(f"   Search after load: {results[0]['metadata']['id']}")

        print(f"\n✅ Save/Load Successful!")
        return True

    except Exception as e:
        print(f"❌ Failed: {e}")
        return False


# ============================================================
# MAIN
# ============================================================
if __name__ == "__main__":
    print("\n🚀 Starting RAG Pipeline Tests - Part 1")

    # Initialize models
    print("\n📥 Initializing Embedding Model...")
    model = EmbeddingsModel()
    store = VectorStore()

    results = {
        "Text to Vector"    : test_embeddings(model),
        "Similarity Check"  : test_similarity(model),
        "Add Documents"     : test_add_documents(store),
        "Similarity Search" : test_search(store),
        "Save and Load"     : test_save_load(store),
    }

    print("\n" + "="*50)
    print("📊 TEST SUMMARY")
    print("="*50)
    for test_name, passed in results.items():
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"  {status}  →  {test_name}")

    all_passed = all(results.values())
    if all_passed:
        print("\n🎉 All RAG tests passed! Ready for Day 6!")
    else:
        print("\n⚠️  Some tests failed. Check errors above.")